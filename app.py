"""Qt Widgets interface for converting folders of TS video files."""
from collections import deque
from pathlib import Path
import sys

from PySide6.QtCore import QLocale, QSettings, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QSizePolicy,
    QSpinBox, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from conversion import ParallelConvertThread, WorkerSignals, find_media_tool
from i18n import LANGUAGES, translate


ASSETS = Path(__file__).resolve().parent / 'assets'
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else ASSETS.parent
FFMPEG_DOWNLOAD = QUrl('https://ffmpeg.org/download.html')
OUTCOMES = {
    'file_done': 'converted',
    'file_skipped': 'skipped',
    'file_exhausted': 'failed',
    'file_error': 'failed',
}


class MainWindow(QWidget):
    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.settings = QSettings('TS-to-MP4', 'TS-to-MP4') if settings is None else settings
        default_language = 'zh_CN' if QLocale.system().name().startswith('zh_') else 'en'
        self.language = self.settings.value('language', default_language, type=str)
        if self.language not in LANGUAGES:
            self.language = default_language
        self.worker: ParallelConvertThread | None = None
        self.ffmpeg = find_media_tool('ffmpeg', APP_DIR)
        self.closing = False
        self.phase = 'idle'
        self.active_files = []
        self.events = deque(maxlen=300)
        self.counts = {'converted': 0, 'skipped': 0, 'failed': 0}
        self.scan_failed = False
        self.rows: dict[str, QTreeWidgetItem] = {}

        self.setWindowIcon(QIcon(str(ASSETS / 'app.ico')))
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(9)
        self._build_source(layout)
        self._build_files(layout)
        self._build_progress(layout)
        self._build_actions(layout)
        self.resize(740, 455)
        self.setMinimumSize(620, 350)
        self._retranslate()
        self._sync_actions()

    def _build_source(self, layout):
        row = QHBoxLayout()
        self.source_title = QLabel()
        self.source = QLineEdit()
        self.source.setClearButtonEnabled(True)
        self.source.textChanged.connect(self._sync_actions)
        self.source_title.setBuddy(self.source)
        self.browse = QPushButton()
        self.browse.clicked.connect(self._choose_folder)
        self.languages = QComboBox()
        for code, name in LANGUAGES.items():
            self.languages.addItem(name, code)
        self.languages.setCurrentIndex(self.languages.findData(self.language))
        self.languages.currentIndexChanged.connect(self._switch_language)
        row.addWidget(self.source_title)
        row.addWidget(self.source, 1)
        row.addWidget(self.browse)
        row.addWidget(self.languages)
        layout.addLayout(row)

        options = QHBoxLayout()
        options.setSpacing(15)
        self.recursive = QCheckBox()
        self.recursive.setChecked(True)
        self.delete_source = QCheckBox()
        self.jobs_title = QLabel()
        self.jobs = QSpinBox()
        self.jobs.setRange(1, 8)
        self.jobs.setValue(4)
        self.jobs_title.setBuddy(self.jobs)
        options.addWidget(self.recursive)
        options.addWidget(self.delete_source)
        options.addStretch()
        options.addWidget(self.jobs_title)
        options.addWidget(self.jobs)
        layout.addLayout(options)

    def _build_files(self, layout):
        self.files = QTreeWidget()
        self.files.setColumnCount(3)
        self.files.setRootIsDecorated(False)
        self.files.setUniformRowHeights(True)
        self.files.setAlternatingRowColors(True)
        header = self.files.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setMinimumSectionSize(85)
        header.setStretchLastSection(False)
        header.resizeSection(2, 185)
        layout.addWidget(self.files, 3)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setUndoRedoEnabled(False)
        self.log.setMaximumBlockCount(1400)
        self.log.setVisible(False)
        layout.addWidget(self.log, 2)

    def _build_progress(self, layout):
        row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.percent = QLabel('0%')
        row.addWidget(self.progress, 1)
        row.addWidget(self.percent)
        layout.addLayout(row)

        row = QHBoxLayout()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        row.addWidget(self.status, 1)
        row.setSpacing(14)
        self.outcome = {}
        for key in self.counts:
            self.outcome[key] = QLabel()
            row.addWidget(self.outcome[key])
        layout.addLayout(row)

    def _build_actions(self, layout):
        row = QHBoxLayout()
        self.log_toggle = QPushButton()
        self.log_toggle.setCheckable(True)
        self.log_toggle.toggled.connect(self._toggle_log)
        self.copy_button = QPushButton()
        self.copy_button.setEnabled(False)
        self.copy_button.clicked.connect(self._copy_log)
        self.copy_button.setVisible(False)
        self.ffmpeg_status = QPushButton()
        self.ffmpeg_status.clicked.connect(self._ffmpeg_help)
        self.cancel_button = QPushButton()
        self.cancel_button.clicked.connect(self.cancel)
        self.start_button = QPushButton()
        self.start_button.clicked.connect(self.start)
        self.start_button.setDefault(True)
        row.addWidget(self.log_toggle)
        row.addWidget(self.copy_button)
        row.addWidget(self.ffmpeg_status)
        row.addStretch()
        row.addWidget(self.cancel_button)
        row.addWidget(self.start_button)
        layout.addLayout(row)

    def _toggle_log(self, visible):
        self.log.setVisible(visible)
        self.copy_button.setVisible(visible)
        self.log_toggle.setText(self.tr_text('hide_log' if visible else 'show_log'))

    def tr_text(self, message, **values):
        return translate(self.language, message, **values)

    def _retranslate(self):
        self.setWindowTitle(self.tr_text('title'))
        for widget, key in (
            (self.source_title, 'source'),
            (self.browse, 'browse'), (self.recursive, 'subfolders'), (self.delete_source, 'delete'),
            (self.jobs_title, 'workers'), (self.cancel_button, 'cancel'),
            (self.start_button, 'start'), (self.copy_button, 'copy_log'),
        ):
            widget.setText(self.tr_text(key))
        self.languages.setAccessibleName(self.tr_text('language'))
        self.source.setAccessibleName(self.tr_text('source'))
        self.source.setPlaceholderText(self.tr_text('placeholder'))
        self.source.setToolTip(self.tr_text('output_location'))
        self.delete_source.setToolTip(self.tr_text('delete_tip'))
        self.jobs.setAccessibleName(self.tr_text('workers'))
        self.log.setAccessibleName(self.tr_text('activity'))
        self.log.setPlaceholderText(self.tr_text('empty_log'))
        self.progress.setAccessibleName(self.tr_text('progress'))
        self.files.setHeaderLabels([self.tr_text(key) for key in ('file', 'state', 'method')])
        self._toggle_log(self.log_toggle.isChecked())
        for item in self.rows.values():
            self._translate_row(item)
        self._show_ffmpeg_status()
        self._refresh_outcomes()
        self._refresh_status()
        self.log.setPlainText('\n'.join(self.tr_text(key, **data) for key, data in self.events))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def _switch_language(self):
        self.language = self.languages.currentData()
        self.settings.setValue('language', self.language)
        self._retranslate()

    def _show_ffmpeg_status(self):
        self.ffmpeg_status.setText(self.tr_text('ffmpeg_missing'))
        self.ffmpeg_status.setToolTip(self.tr_text('ffmpeg_help'))
        self.ffmpeg_status.setVisible(not self.ffmpeg)

    def _ffmpeg_help(self):
        if not self.ffmpeg:
            QDesktopServices.openUrl(FFMPEG_DOWNLOAD)

    def _choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, self.tr_text('select_folder'), self.source.text())
        if folder:
            self.source.setText(folder)

    def dragEnterEvent(self, event):
        if self.worker is None and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if self.worker is not None:
            return
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                self.source.setText(str(path if path.is_dir() else path.parent))
                event.acceptProposedAction()
                return

    def _sync_actions(self):
        idle = self.worker is None
        self.start_button.setEnabled(idle and bool(self.source.text().strip()))
        self.cancel_button.setEnabled(not idle and self.phase != 'stopping')
        for control in (self.source, self.browse, self.recursive, self.delete_source, self.jobs):
            control.setEnabled(idle)

    def _message(self, title, body, *, confirm=False):
        dialog = QMessageBox(self)
        dialog.setWindowTitle(self.tr_text(title))
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(self.tr_text(body))
        dialog.setIcon(QMessageBox.Icon.Warning)
        if not confirm:
            dialog.addButton(self.tr_text('dismiss'), QMessageBox.ButtonRole.AcceptRole)
            dialog.exec()
            return True
        proceed = dialog.addButton(self.tr_text('confirm'), QMessageBox.ButtonRole.DestructiveRole)
        cancel = dialog.addButton(self.tr_text('cancel'), QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(cancel)
        dialog.setEscapeButton(cancel)
        dialog.exec()
        return dialog.clickedButton() is proceed

    def start(self):
        if self.worker is not None:
            return
        selected = self.source.text().strip().strip('"')
        if not selected or not Path(selected).is_dir():
            self._message('source', 'invalid_folder')
            return
        self.ffmpeg = find_media_tool('ffmpeg', APP_DIR)
        self._show_ffmpeg_status()
        if not self.ffmpeg:
            self._message('ffmpeg_missing', 'ffmpeg_help')
            return
        if self.delete_source.isChecked() and not self._message('confirm_title', 'confirm_delete', confirm=True):
            return

        self.log.clear()
        self.events.clear()
        self.files.clear()
        self.rows.clear()
        self.copy_button.setEnabled(False)
        self.counts = dict.fromkeys(self.counts, 0)
        self.scan_failed = False
        self.phase = 'scanning'
        self._refresh_outcomes()
        self._set_progress(0, [])
        signals = WorkerSignals()
        signals.files_found.connect(self._add_files)
        signals.progress.connect(self._set_progress)
        signals.log.connect(self._record_log)
        self.worker = ParallelConvertThread(
            str(Path(selected).absolute()), self.delete_source.isChecked(), self.jobs.value(),
            self.ffmpeg, signals, recursive=self.recursive.isChecked(), parent=self,
        )
        self.worker.finished.connect(self._finish)
        self._sync_actions()
        self.worker.start()

    def cancel(self):
        if self.worker is not None:
            self.worker.cancel()
            self.phase = 'stopping'
            self._refresh_status()
            self._sync_actions()

    def _set_progress(self, fraction, files):
        self.progress.setValue(round(fraction * 1000))
        self.percent.setText(f'{round(fraction * 100)}%')
        self.active_files = files
        self._refresh_status()

    def _refresh_status(self):
        text = self.tr_text(self.phase)
        if self.phase == 'working' and self.active_files:
            files = ', '.join(self.active_files[:2])
            remaining = len(self.active_files) - 2
            text = self.tr_text('active_more', files=files, count=remaining) if remaining > 0 else files
        self.status.setText(self.status.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, self.status.width()))
        self.status.setToolTip(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refresh_status()

    def _refresh_outcomes(self):
        for key, count in self.counts.items():
            self.outcome[key].setText(self.tr_text(key, count=count))

    def _add_files(self, paths):
        for path in paths:
            item = QTreeWidgetItem([path])
            item.setToolTip(0, path)
            self.rows[path] = item
            self._set_row(item, 'row_queued')
        self.files.addTopLevelItems(list(self.rows.values()))

    def _set_row(self, item, state, method=None):
        item.setData(1, Qt.ItemDataRole.UserRole, state)
        item.setData(2, Qt.ItemDataRole.UserRole, method)
        self._translate_row(item)

    def _translate_row(self, item):
        state = item.data(1, Qt.ItemDataRole.UserRole)
        method = item.data(2, Qt.ItemDataRole.UserRole)
        item.setText(1, self.tr_text(state))
        item.setText(2, self.tr_text(method) if method else '')

    def _record_log(self, key, data):
        self.events.append((key, data))
        self.log.appendPlainText(self.tr_text(key, **data))
        self.copy_button.setEnabled(True)
        if key == 'batch_found' and self.phase == 'scanning':
            self.phase = 'working'
            self._refresh_status()
        elif key == 'scan_error':
            self.scan_failed = True
        if key in OUTCOMES:
            outcome = OUTCOMES[key]
            self.counts[outcome] += 1
            self._set_row(self.rows[data['file']], f'row_{outcome}', data.get('method'))
            self._refresh_outcomes()
        elif key == 'attempt':
            self._set_row(self.rows[data['file']], 'row_working', data['method'])

    def _copy_log(self):
        QApplication.clipboard().setText(self.log.toPlainText())

    def _finish(self):
        assert self.worker is not None
        converted, skipped, failed, cancelled = self.worker.result
        self.worker.deleteLater()
        self.worker = None
        if self.closing:
            self.close()
            return
        self.counts = {'converted': converted, 'skipped': skipped, 'failed': failed}
        self._refresh_outcomes()
        if cancelled:
            self.phase = 'cancelled'
            for item in self.rows.values():
                state = item.data(1, Qt.ItemDataRole.UserRole)
                if state in {'row_queued', 'row_working'}:
                    self._set_row(item, 'row_cancelled' if state == 'row_working' else 'row_not_run')
        elif self.scan_failed or failed:
            self.phase = 'finished_errors'
        elif converted + skipped == 0:
            self.phase = 'no_files'
        else:
            self.phase = 'finished'
        self._refresh_status()
        self._sync_actions()

    def closeEvent(self, event):
        if self.worker is None:
            super().closeEvent(event)
        else:
            self.closing = True
            self.cancel()
            event.ignore()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('TS to MP4')
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
