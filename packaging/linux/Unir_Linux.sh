#!/bin/sh
cd "$(dirname "$0")"
cat Linux.parte1 Linux.parte2 Linux.parte3 Linux.parte4 > jjc-pdf-editor_0.1.1_amd64.deb && echo "Listo: sudo apt install ./jjc-pdf-editor_0.1.1_amd64.deb"
