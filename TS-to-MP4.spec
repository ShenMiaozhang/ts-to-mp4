# -*- mode: python ; coding: utf-8 -*-

from pathlib import PurePosixPath
import sys


portable = '--portable' in sys.argv[1:]


analysis = Analysis(
    ['app.py'],
    datas=[('assets/app.ico', 'assets')],
    excludes=['PySide6.QtNetwork', '_hashlib', 'ssl', '_ssl'],
)

# The Windows build uses raster Qt Widgets, an ICO icon and the native
# folder picker. Filter plug-ins after analysis so auto-discovery still
# collects the runtime dependencies of the plug-ins that remain.
used_plugins = {'qwindows.dll', 'qoffscreen.dll', 'qico.dll', 'qmodernwindowsstyle.dll'}
unused_binaries = {'opengl32sw.dll', 'qt6network.dll', 'qt6pdf.dll', 'qt6svg.dll'}


def keep_binary(entry):
    destination = PurePosixPath(entry[0].replace('\\', '/').lower())
    if 'plugins' in destination.parts:
        return destination.name in used_plugins
    if portable and destination.name.startswith(('api-ms-win-', 'ucrtbase.', 'msvcp140', 'vcruntime140')):
        # Use the Windows system runtime and the Microsoft VC++ redistributable.
        return False
    return destination.name not in unused_binaries


analysis.binaries = [entry for entry in analysis.binaries if keep_binary(entry)]
analysis.datas = [
    entry for entry in analysis.datas
    if not entry[0].replace('\\', '/').startswith('PySide6/translations/')
]

archive = PYZ(analysis.pure)
exe_options = dict(
    name='TS-to-MP4',
    console=False,
    upx=False,
    icon=['assets/app.ico'],
)

if portable:
    exe = EXE(
        archive, analysis.scripts, [], exclude_binaries=True,
        contents_directory='runtime', **exe_options,
    )
    bundle = COLLECT(exe, analysis.binaries, analysis.datas, name='TS-to-MP4', upx=False)
else:
    exe = EXE(archive, analysis.scripts, analysis.binaries, analysis.datas, **exe_options)
