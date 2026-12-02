# Third-party notices for the Windows portable build

TS to MP4 is licensed under MIT. This Windows build also uses the third-party components listed below. The distribution ZIP includes their license texts in `licenses/`.

| Component | Bundled version and source | License |
| --- | --- | --- |
| Qt Base (Qt Core, Gui, Widgets and Windows plugins) | [6.12.1 source](https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/qtbase-everywhere-src-6.12.1.tar.xz) | LGPL v3 |
| Qt for Python (PySide6 Essentials and Shiboken6) | [6.12.1 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) | LGPL v3 |
| CPython | [3.13.9 source](https://www.python.org/downloads/release/python-3139/) | PSF License |
| PyInstaller bootloader | [6.22.3 source](https://github.com/pyinstaller/pyinstaller/tree/v6.22.3) | GPL v2 or later with bootloader exception |
| bzip2 | [1.0.8 source](https://sourceware.org/bzip2/downloads.html) | bzip2-1.0.8 |
| liblzma | [XZ Utils 5.6.4 source](https://github.com/tukaani-project/xz/releases/tag/v5.6.4) | 0BSD |
| libmpdec | [4.0.0 source](https://www.bytereef.org/mpdecimal/download.html) | BSD-2-Clause |
| zlib | [1.3.1 source](https://zlib.net/fossils/zlib-1.3.1.tar.gz) | Zlib |

Qt's bundled components and attributions are listed in the [Qt licensing documentation](https://doc.qt.io/qt-6/licenses-used-in-qt.html) and in the corresponding Qt source archive. The distribution also includes the upstream notice files for Qt Base and Qt for Python.

The Qt DLLs, Python bindings and plugins are separate files in `runtime/`. To use a compatible modified build, replace the corresponding DLLs, PYDs and plugins in that folder. You can also rebuild the application from the repository with compatible replacements installed in the build environment. The LGPL terms permit modification of those libraries and reverse engineering for debugging those modifications.

FFmpeg and the Microsoft C++ redistributable are obtained separately from their respective distributors.
