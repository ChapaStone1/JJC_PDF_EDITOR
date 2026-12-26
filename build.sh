#!/bin/bash
# Genera los dos instaladores desde Linux (Debian/Ubuntu x86_64).
# Requiere: apt install nsis gcc-mingw-w64-x86-64 ; pip install zstandard
set -e
cd "$(dirname "$0")"
rm -rf build && mkdir -p build/win/app dist
python3 packaging/preparar_runtime.py linux build/linux
bash packaging/linux/build_deb.sh build/linux dist/jjc-pdf-editor_0.1.0_amd64.deb
python3 packaging/preparar_runtime.py win build/win/python
cp -r main.py jjcpdf LICENSE build/win/app/
find build/win/app -name __pycache__ -prune -exec rm -rf {} +
(cd packaging/windows && x86_64-w64-mingw32-windres launcher.rc -O coff -o /tmp/launcher.res &&
 x86_64-w64-mingw32-gcc -municode -mwindows -O2 -s launcher.c /tmp/launcher.res -o ../../build/win/JJCPDFEditor.exe)
makensis -V2 -DFUENTE="$PWD/build/win" -DSALIDA="$PWD/dist/JJC_PDF_Editor_0.1.0_Setup.exe" packaging/windows/installer.nsi
