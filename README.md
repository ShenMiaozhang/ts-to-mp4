# TS to MP4

[简体中文](#简体中文)

A small Qt desktop app that converts folders of MPEG-TS videos to MP4 with FFmpeg.

**Windows x64:** [Download the latest portable release](https://github.com/ShenMiaozhang/ts-to-mp4/releases/latest). Extract the entire ZIP and open `TS-to-MP4.exe`.

![TS to MP4 on Windows showing the result of each file in a batch](docs/screenshot.png)

- English and Simplified Chinese, with instant switching and a remembered preference.
- Browse or drag in a folder, then convert several files at once. Nested folders are included by default.
- A failed remux automatically retries with timestamp repair, AAC audio, then H.264/AAC encoding as needed.
- MP4s are saved beside the inputs. Existing MP4s are skipped and source files are kept by default.

## Run on Windows

Download [FFmpeg](https://ffmpeg.org/download.html) and add its `bin` directory to `PATH`. You can also place `ffmpeg.exe` next to `TS-to-MP4.exe` or `app.py`. Open the converter, select a folder, and choose **Start conversion**. The app uses `ffprobe` for in-file progress when it is available.

If Windows reports a missing `VCRUNTIME140` or `MSVCP140` DLL, install the [Microsoft Visual C++ x64 Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).

If you enable source deletion, a TS file is eligible only after a successful direct remux with zero FFmpeg warnings. The app keeps inputs that require a retry.

## Build from source

Use Python 3.10+ and the matching 64-bit Python interpreter for a Windows build.

```console
python -m pip install -r requirements.txt
python app.py
```

To build the portable Windows folder used for releases:

```console
python -m pip install -r requirements-build.txt
python -m PyInstaller TS-to-MP4.spec -- --portable
```

The app is written to `dist/TS-to-MP4/`. Keep the `runtime` directory beside the EXE. The portable distribution includes [third-party notices](docs/third-party-notices.md).

## 简体中文

一个用 FFmpeg 将文件夹内的 TS 视频批量转为 MP4 的 Qt 桌面工具。界面支持中英文即时切换，并记住语言选择。

**Windows x64** [下载最新版 ZIP](https://github.com/ShenMiaozhang/ts-to-mp4/releases/latest)，完整解压后双击 `TS-to-MP4.exe`。

1. 从 [FFmpeg 下载页](https://ffmpeg.org/download.html) 安装 FFmpeg。把它的 `bin` 文件夹加入 `PATH`，或把 `ffmpeg.exe` 放到 `app.py` 或编译后的 `TS-to-MP4.exe` 旁边。
2. 打开工具，浏览或拖入源文件夹，选择 **开始转换**。默认包含子文件夹。
3. 成功生成的 MP4 保存在对应 TS 旁边。已有同名 MP4 会被跳过，源 TS 默认保留。

工具优先无损封装，失败后会尝试修复时间戳、只转音频，再尝试重新编码。勾选删除源文件后，只有直接无损封装成功且无警告时才会删除该 TS。日志会显示每次尝试及原因。

从源码运行及构建 Windows EXE 的命令见上方。

## License

The project source is licensed under the [MIT License](LICENSE). FFmpeg and Qt use their own licenses.
