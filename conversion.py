"""Run FFmpeg jobs and publish complete MP4 files beside the sources."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from typing import List, Optional, Tuple

from PySide6.QtCore import QObject, QThread, Signal

NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def find_media_tool(name: str, folder: Path) -> Optional[str]:
    suffix = '.exe' if os.name == 'nt' else ''
    candidate = folder / (name + suffix)
    return str(candidate) if candidate.is_file() else shutil.which(name)


class ConversionCancelled(Exception):
    pass


class ConversionFailed(Exception):
    pass


class WorkerSignals(QObject):
    files_found = Signal(list)
    progress = Signal(float, list)
    log = Signal(str, object)


class ParallelConvertThread(QThread):
    """Scan the folder and coordinate concurrent FFmpeg processes."""

    def __init__(self, root_folder: str, delete_source: bool, parallel: int, ffmpeg: str,
                 signals: WorkerSignals, *, recursive: bool = True, parent=None):
        super().__init__(parent)
        self.root_folder = root_folder
        self.delete_source = delete_source
        self.parallel = max(1, parallel)
        self.signals = signals
        self.ffmpeg = ffmpeg
        self.ffprobe = find_media_tool('ffprobe', Path(ffmpeg).parent)
        self.recursive = recursive

        self._cancelled = threading.Event()
        self._queue_lock = threading.Lock()
        self._stat_lock = threading.Lock()
        self._proc_lock = threading.Lock()
        self._progress_lock = threading.Lock()
        self._active_procs: set = set()
        self._files: List[Tuple[str, str]] = []
        self._next_index = 0
        self._progress_map: dict[str, float] = {}
        self._total = 0
        self._success = 0
        self._skip = 0
        self._fail = 0

    @property
    def result(self) -> Tuple[int, int, int, bool]:
        return self._success, self._skip, self._fail, self._cancelled.is_set()

    def cancel(self):
        self._cancelled.set()
        with self._proc_lock:
            procs = list(self._active_procs)
        for p in procs:
            try:
                p.kill()
            except OSError:
                pass

    @contextmanager
    def _start_process(self, cmd, *, stderr):
        with self._proc_lock:
            if self._cancelled.is_set():
                raise ConversionCancelled
            proc = subprocess.Popen(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=stderr,
                text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW,
            )
            self._active_procs.add(proc)

        try:
            with proc:
                try:
                    yield proc
                finally:
                    if proc.poll() is None:
                        proc.kill()
        finally:
            with self._proc_lock:
                self._active_procs.discard(proc)

    def _get_media_duration(self, input_path: Path) -> Optional[float]:
        if not self.ffprobe:
            return None
        cmd = [
            self.ffprobe, '-v', 'error', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(input_path),
        ]
        try:
            with self._start_process(cmd, stderr=subprocess.DEVNULL) as proc:
                stdout, _ = proc.communicate(timeout=8)
                duration = float(stdout.strip()) if proc.returncode == 0 else 0
            return duration if duration > 0 else None
        except (subprocess.TimeoutExpired, ValueError, OSError):
            return None

    def _take_next(self) -> Optional[Tuple[str, str]]:
        with self._queue_lock:
            if self._next_index >= len(self._files):
                return None
            item = self._files[self._next_index]
            self._next_index += 1
            return item

    def _bump(self, kind: str):
        with self._stat_lock:
            if kind == 'ok':
                self._success += 1
            elif kind == 'skip':
                self._skip += 1
            else:
                self._fail += 1

    def _set_progress(self, rel: str, value: float):
        with self._progress_lock:
            self._progress_map[rel] = value

    def _log(self, message: str, **values):
        self.signals.log.emit(message, values)

    def run(self):
        for r, _, files in os.walk(self.root_folder, onerror=self._on_scan_error):
            if self._cancelled.is_set():
                return
            for filename in files:
                if filename.lower().endswith('.ts'):
                    self._files.append((r, filename))
            if not self.recursive:
                break
        self._files.sort(key=lambda item: os.path.join(*item).lower())
        total = len(self._files)
        self._total = total

        if total == 0:
            self._log('no_files')
            return

        self.signals.files_found.emit([
            os.path.relpath(os.path.join(folder, filename), self.root_folder)
            for folder, filename in self._files
        ])
        self._log('batch_found', total=total, parallel=self.parallel)

        workers = [
            threading.Thread(target=self._worker_loop, daemon=True)
            for _ in range(min(self.parallel, total))
        ]
        for t in workers:
            t.start()

        monitor = threading.Thread(target=self._monitor_loop, args=(workers,), daemon=True)
        monitor.start()

        for t in workers:
            t.join()
        monitor.join(timeout=3)

        cancelled = self._cancelled.is_set()
        if not cancelled:
            with self._progress_lock:
                for key in self._progress_map:
                    self._progress_map[key] = 1.0
            self.signals.progress.emit(1.0, [])

    def _on_scan_error(self, error: OSError):
        self._log('scan_error', error=str(error))

    def _monitor_loop(self, workers: List[threading.Thread]):
        while any(t.is_alive() for t in workers):
            with self._progress_lock:
                done = sum(self._progress_map.values())
                active = [
                    os.path.basename(k)
                    for k, v in self._progress_map.items() if v < 1.0
                ]
            total = max(self._total, 1)
            self.signals.progress.emit(min(done / total, 1.0), active)
            time.sleep(0.25)

    def _worker_loop(self):
        while not self._cancelled.is_set():
            item = self._take_next()
            if item is None:
                return
            self._process_one(item)

    def _process_one(self, item: Tuple[str, str]):
        r, filename = item
        source = Path(r) / filename
        target = source.with_suffix('.mp4')
        rel = os.path.relpath(source, self.root_folder)
        self._set_progress(rel, 0.0)

        try:
            if os.path.lexists(target):
                raise FileExistsError
            label, can_delete_source = self._convert(source, target, rel)
        except ConversionCancelled:
            return
        except FileExistsError:
            self._bump('skip')
            self._log('file_skipped', file=rel)
        except ConversionFailed:
            self._bump('fail')
            self._log('file_exhausted', file=rel)
        except OSError as error:
            self._bump('fail')
            self._log('file_error', file=rel, error=str(error))
        else:
            if self.delete_source and can_delete_source and not self._cancelled.is_set():
                try:
                    source.unlink()
                except OSError as error:
                    self._log('delete_error', file=rel, error=str(error))
                else:
                    self._log('source_deleted', file=rel)
            self._bump('ok')
            self._log('file_done', file=rel, method=label)

        self._set_progress(rel, 1.0)

    def _convert(self, source: Path, target: Path, rel: str) -> Tuple[str, bool]:
        duration = self._get_media_duration(source)
        base = [
            self.ffmpeg, '-hide_banner', '-nostdin', '-loglevel', 'warning',
            '-progress', 'pipe:1', '-nostats', '-y',
        ]
        mapping = ['-map', '0:v:0', '-map', '0:a:0?']
        repair = ['-fflags', '+genpts+discardcorrupt']
        timestamps = ['-avoid_negative_ts', 'make_zero']
        audio = ['-c:a', 'aac', '-b:a', '192k']
        h264 = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p']
        attempts = [
            ('stream_copy', [], ['-c', 'copy']),
            ('repair_copy', repair, ['-c', 'copy'] + timestamps),
            ('encode_audio', repair, ['-c:v', 'copy'] + audio + timestamps),
            ('encode_all', repair, h264 + audio + timestamps),
        ]
        with tempfile.TemporaryDirectory(prefix='.tsconvert-', dir=target.parent) as staging:
            temporary = Path(staging) / 'output.mp4'
            for index, (label, input_options, output_options) in enumerate(attempts):
                self._set_progress(rel, 0.0)
                self._log('attempt', index=index + 1, total=len(attempts), file=rel, method=label)
                cmd = (
                    base + input_options + ['-i', str(source)] + mapping + output_options
                    + ['-movflags', '+faststart', '-f', 'mp4', str(temporary)]
                )
                returncode, frames, details = self._run_conversion(cmd, rel, duration)
                if self._cancelled.is_set():
                    raise ConversionCancelled
                details = details.replace(str(source), rel).replace(str(temporary), target.name)
                if returncode == 0 and frames > 0 and temporary.is_file() and temporary.stat().st_size:
                    # Windows rename and hard-link creation both fail if the destination exists.
                    if os.name == 'nt':
                        temporary.rename(target)
                    else:
                        os.link(temporary, target)
                    if details:
                        self._log('ffmpeg_warning', file=rel, details=details)
                    return label, index == 0 and not details

                key = 'attempt_error' if returncode else 'attempt_empty'
                self._log(key, file=rel, method=label, code=returncode, details=details)
                temporary.unlink(missing_ok=True)
        raise ConversionFailed

    def _run_conversion(self, cmd, rel: str, duration: Optional[float]) -> Tuple[int, int, str]:
        frames = 0
        last_emit = 0.0
        # Damaged TS can produce enough stderr to block a piped FFmpeg process.
        with tempfile.TemporaryFile() as stderr:
            with self._start_process(cmd, stderr=stderr) as proc:
                assert proc.stdout is not None
                for line in proc.stdout:
                    key, _, value = line.strip().partition('=')
                    if key == 'frame' and value.strip().isdigit():
                        frames = int(value)
                    if key == 'out_time_us' and duration:
                        now = time.monotonic()
                        if now - last_emit >= 0.1:
                            try:
                                progress = int(value) / 1_000_000 / duration
                            except ValueError:
                                continue
                            last_emit = now
                            self._set_progress(rel, min(max(progress, 0.0), 0.99))
                returncode = proc.wait()
            size = stderr.seek(0, os.SEEK_END)
            stderr.seek(max(0, size - 4096))
            details = stderr.read().decode('utf-8', errors='replace').strip()
        return returncode, frames, details
