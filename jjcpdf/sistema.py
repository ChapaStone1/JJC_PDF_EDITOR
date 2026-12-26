"""Integración con el sistema operativo (lector predeterminado)."""
import os
import subprocess
import sys
from urllib.parse import quote

from .branding import NOMBRE_APP


def definir_predeterminado():
    """Devuelve el mensaje a mostrar al usuario."""
    if sys.platform == "win32":
        # Windows 10/11 no permite que un programa se imponga: se abre la pantalla oficial.
        os.startfile("ms-settings:defaultapps?registeredAppMachine=" + quote(NOMBRE_APP))
        return ("Se abrió Configuración de Windows. Elegí .pdf y seleccioná "
                f"«{NOMBRE_APP}» como aplicación predeterminada.")
    r = subprocess.run(["xdg-mime", "default", "jjc-pdf-editor.desktop", "application/pdf"],
                       capture_output=True, text=True)
    if r.returncode:
        return "No se pudo configurar: " + r.stderr.strip()
    return f"{NOMBRE_APP} quedó como lector de PDF predeterminado."
