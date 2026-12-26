"""Punto de entrada. Uso: main.py [archivo.pdf ...] | --combine a.pdf b.pdf"""
import getpass
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtCore import QLibraryInfo, QLockFile, QTimer, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from jjcpdf.branding import NOMBRE_APP
from jjcpdf.ventana import Ventana

CANAL = f"jjc-pdf-editor-{getpass.getuser()}"


def enviar(mensaje):
    """Pasa los archivos a la ventana ya abierta."""
    for _ in range(100):
        s = QLocalSocket()
        s.connectToServer(CANAL)
        if s.waitForConnected(200):
            s.write(json.dumps(mensaje).encode() + b"\n")
            s.waitForBytesWritten(2000)
            s.disconnectFromServer()
            return True
        time.sleep(0.1)
    return False


def main():
    if sys.stdout is None:               # pythonw en Windows no tiene consola
        sys.stdout = sys.stderr = open(os.devnull, "w")
    app = QApplication(sys.argv)
    app.setApplicationName(NOMBRE_APP)
    app.setDesktopFileName("jjc-pdf-editor")
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "jjcpdf", "icon.png")))
    traductor = QTranslator(app)
    if traductor.load("qtbase_es", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(traductor)

    args = sys.argv[1:]
    combinar = bool(args) and args[0] == "--combine"
    mensaje = {"combinar": combinar,
               "archivos": [os.path.abspath(a) for a in args[1 if combinar else 0:]]}

    # Al seleccionar varios PDF, Windows abre un proceso por archivo: solo uno queda.
    candado = QLockFile(os.path.join(tempfile.gettempdir(), CANAL + ".lock"))
    candado.setStaleLockTime(0)
    if not candado.tryLock(100) and enviar(mensaje):
        return 0

    ventana = Ventana()
    pendientes = []
    espera = QTimer()
    espera.setSingleShot(True)
    espera.setInterval(900)              # junta los archivos antes de mostrar el diálogo

    def lanzar():
        rutas = sorted(set(pendientes), key=lambda r: os.path.basename(r).lower())
        pendientes.clear()
        ventana.combinar(rutas)
    espera.timeout.connect(lanzar)

    def recibir(m):
        if m["combinar"]:
            if ventana.combinador:
                ventana.combinar(m["archivos"])
            else:
                pendientes.extend(m["archivos"])
                espera.start()
        else:
            for a in m["archivos"]:
                ventana.abrir(a)
        ventana.showNormal()
        ventana.raise_()
        ventana.activateWindow()

    servidor = QLocalServer()
    servidor.setSocketOptions(QLocalServer.UserAccessOption)
    QLocalServer.removeServer(CANAL)
    servidor.listen(CANAL)

    def conexion():
        s = servidor.nextPendingConnection()
        buf = bytearray()

        def leer():
            buf.extend(bytes(s.readAll()))
            if buf.endswith(b"\n"):
                datos = bytes(buf)
                buf.clear()
                recibir(json.loads(datos))
        s.readyRead.connect(leer)
        leer()
    servidor.newConnection.connect(conexion)

    ventana.show()
    QTimer.singleShot(0, lambda: recibir(mensaje))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
