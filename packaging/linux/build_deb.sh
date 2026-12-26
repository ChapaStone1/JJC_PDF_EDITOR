#!/bin/bash
# Uso: build_deb.sh carpeta_runtime_linux salida.deb
set -e
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
P="$(mktemp -d)"; N=jjc-pdf-editor
mkdir -p $P/DEBIAN $P/opt/$N/app $P/usr/bin $P/usr/share/applications \
  $P/usr/share/icons/hicolor/256x256/apps $P/usr/share/nemo/actions \
  $P/usr/share/kio/servicemenus $P/usr/share/nautilus-python/extensions
cp -a "$1" $P/opt/$N/python
cp -r "$RAIZ/main.py" "$RAIZ/jjcpdf" "$RAIZ/LICENSE" $P/opt/$N/app/
find $P/opt -name __pycache__ -prune -exec rm -rf {} +
cp "$RAIZ/jjcpdf/icon.png" $P/usr/share/icons/hicolor/256x256/apps/$N.png

cat > $P/usr/bin/$N <<'X'
#!/bin/sh
exec /opt/jjc-pdf-editor/python/bin/python3.12 -I -B /opt/jjc-pdf-editor/app/main.py "$@"
X
cat > $P/usr/share/applications/$N.desktop <<'X'
[Desktop Entry]
Type=Application
Name=JJC PDF EDITOR
Comment=Lector y editor de PDF
Exec=jjc-pdf-editor %F
Icon=jjc-pdf-editor
Terminal=false
Categories=Office;Viewer;
MimeType=application/pdf;
X
cat > $P/usr/share/applications/$N-combinar.desktop <<'X'
[Desktop Entry]
Type=Application
Name=Combinar con JJC PDF EDITOR
Exec=jjc-pdf-editor --combine %F
Icon=jjc-pdf-editor
Terminal=false
NoDisplay=true
MimeType=application/pdf;
X
cat > $P/usr/share/nemo/actions/$N.nemo_action <<'X'
[Nemo Action]
Name=Combinar con JJC PDF EDITOR
Exec=jjc-pdf-editor --combine %F
Icon-Name=jjc-pdf-editor
Selection=notnone
Mimetypes=application/pdf;
X
cat > $P/usr/share/kio/servicemenus/$N.desktop <<'X'
[Desktop Entry]
Type=Service
MimeType=application/pdf;
Actions=combinar;

[Desktop Action combinar]
Name=Combinar con JJC PDF EDITOR
Icon=jjc-pdf-editor
Exec=jjc-pdf-editor --combine %F
X
cat > $P/usr/share/nautilus-python/extensions/jjc_pdf_editor.py <<'X'
import subprocess
from gi.repository import GObject, Nautilus


class JJCCombinar(GObject.GObject, Nautilus.MenuProvider):
    def get_file_items(self, *args):
        archivos = args[-1]
        rutas = [f.get_location().get_path() for f in archivos
                 if f.get_mime_type() == "application/pdf"]
        if not rutas or len(rutas) != len(archivos) or None in rutas:
            return []
        item = Nautilus.MenuItem(name="JJC::combinar", label="Combinar con JJC PDF EDITOR")
        item.connect("activate", lambda _: subprocess.Popen(["jjc-pdf-editor", "--combine", *rutas]))
        return [item]
X
cat > $P/DEBIAN/control <<X
Package: $N
Version: 0.1.0
Section: text
Priority: optional
Architecture: amd64
Installed-Size: $(du -sk $P/opt | cut -f1)
Depends: libc6 (>= 2.28), libgl1, libegl1, libfontconfig1, libdbus-1-3, libglib2.0-0 | libglib2.0-0t64, libcups2 | libcups2t64, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, libx11-xcb1, xdg-utils
Recommends: python3-nautilus
Maintainer: Juan Jose Chaparro <https://github.com/ChapaStone1>
Description: JJC PDF EDITOR
 Lector y editor de PDF: editar texto, combinar, imprimir y exportar
 a Word, imagenes y PDF optimizado.
X
cat > $P/DEBIAN/postinst <<'X'
#!/bin/sh
command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
X
cp $P/DEBIAN/postinst $P/DEBIAN/postrm
chmod -R u=rwX,go=rX $P
chmod 755 $P/usr/bin/$N $P/DEBIAN/postinst $P/DEBIAN/postrm $P/usr/share/kio/servicemenus/$N.desktop
dpkg-deb --root-owner-group -Zxz --build $P "$2"
rm -rf $P
