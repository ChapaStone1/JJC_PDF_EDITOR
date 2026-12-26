"""Ventana principal, combinación, exportación e impresión."""
import os

import pymupdf
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QPainter, QPageLayout
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QDialogButtonBox,
                               QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QListWidget, QMainWindow, QMessageBox, QPushButton, QTabWidget,
                               QToolBar, QVBoxLayout)

from . import core, sistema
from .branding import CREDITOS_ACERCA_DE_HTML, NOMBRE_APP
from .visor import Visor, a_imagen


class DialogoCombinar(QDialog):
    def __init__(self, padre, rutas=()):
        super().__init__(padre)
        self.setWindowTitle("Combinar PDF")
        self.resize(640, 420)
        self.setAcceptDrops(True)
        v = QVBoxLayout(self)
        v.addWidget(QLabel("Agregá archivos y arrastralos para ordenarlos:"))
        self.lista = QListWidget()
        self.lista.setDragDropMode(QAbstractItemView.InternalMove)
        self.lista.setSelectionMode(QAbstractItemView.ExtendedSelection)
        v.addWidget(self.lista)
        h = QHBoxLayout()
        for texto, fn in (("Agregar…", self._pedir), ("Quitar", self._quitar),
                          ("Ordenar por nombre", self._ordenar)):
            b = QPushButton(texto)
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            h.addWidget(b)
        h.addStretch()
        v.addLayout(h)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Combinar")
        bb.button(QDialogButtonBox.Cancel).setText("Cancelar")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.agregar(rutas)

    def agregar(self, rutas):
        for r in rutas:
            if r.lower().endswith(".pdf"):
                self.lista.addItem(r)

    def rutas(self):
        return [self.lista.item(i).text() for i in range(self.lista.count())]

    def _pedir(self):
        self.agregar(QFileDialog.getOpenFileNames(self, "Agregar PDF", "", "PDF (*.pdf)")[0])

    def _quitar(self):
        for it in self.lista.selectedItems():
            self.lista.takeItem(self.lista.row(it))

    def _ordenar(self):
        rutas = sorted(self.rutas(), key=lambda r: os.path.basename(r).lower())
        self.lista.clear()
        self.agregar(rutas)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.agregar([u.toLocalFile() for u in e.mimeData().urls()])


class Ventana(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(NOMBRE_APP)
        self.resize(1150, 780)
        self.setAcceptDrops(True)
        self.combinador = None
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.cerrar_pestana)
        self.tabs.currentChanged.connect(lambda _: self._titulos())
        self.setCentralWidget(self.tabs)
        self._menus()
        self.statusBar().showMessage("Abrí un PDF o arrastralo a la ventana.")

    # ---------- menús ----------
    def _accion(self, menu, texto, fn, atajo=None, barra=None):
        a = QAction(texto, self)
        if atajo:
            a.setShortcut(QKeySequence(atajo))
        a.triggered.connect(lambda _=False: fn())
        menu.addAction(a)
        if barra is not None:
            barra.addAction(a)
        return a

    def _menus(self):
        barra = QToolBar("Principal")
        barra.setMovable(False)
        self.addToolBar(barra)
        ac = self._accion
        m = self.menuBar().addMenu("Archivo")
        ac(m, "Abrir", self.pedir_abrir, "Ctrl+O", barra)
        ac(m, "Guardar", self.guardar, "Ctrl+S", barra)
        ac(m, "Guardar como…", self.guardar_como, "Ctrl+Shift+S")
        ac(m, "Guardar reducido (comprime imágenes)…", lambda: self.guardar_como(True))
        ac(m, "Combinar PDF", self.combinar, "Ctrl+M", barra)
        ac(m, "Imprimir", self.imprimir, "Ctrl+P", barra)
        x = m.addMenu("Exportar")
        ac(x, "A Word (.docx)…", self.a_word)
        ac(x, "A imágenes (PNG/JPG)…", self.a_imagenes)
        ac(x, "A PDF optimizado…", self.a_pdf)
        ac(m, "Salir", self.close, "Ctrl+Q")

        m = self.menuBar().addMenu("Edición")
        ac(m, "Deshacer", lambda: self._visor_hace("deshacer"), "Ctrl+Z", barra)
        ac(m, "Rehacer", lambda: self._visor_hace("rehacer"), "Ctrl+Y")
        barra.addSeparator()
        grupo = QActionGroup(self)
        self.modos = {}
        for clave, texto in ((None, "Leer"), ("editar", "Editar texto"), ("texto", "Agregar texto"),
                             ("imagen", "Insertar imagen"), ("resaltar", "Resaltar"),
                             ("borrar", "Borrar zona")):
            a = ac(m, texto, lambda c=clave: self.poner_modo(c), barra=barra)
            a.setCheckable(True)
            grupo.addAction(a)
            self.modos[clave] = a
        self.modos[None].setChecked(True)
        self.modo = None

        m = self.menuBar().addMenu("Páginas")
        ac(m, "Girar 90°", lambda: self._visor_hace("girar"), "Ctrl+R")
        ac(m, "Eliminar seleccionadas", lambda: self._visor_hace("eliminar_paginas"))
        ac(m, "Extraer seleccionadas…", lambda: self._visor_hace("extraer_paginas"))

        m = self.menuBar().addMenu("Ver")
        ac(m, "Acercar", lambda: self._visor_hace("zoom", 1.2), "Ctrl++")
        ac(m, "Alejar", lambda: self._visor_hace("zoom", 1 / 1.2), "Ctrl+-")

        m = self.menuBar().addMenu("Herramientas")
        ac(m, "Usar como lector de PDF predeterminado", self.predeterminado)

        ac(self.menuBar(), "Acerca de", self.acerca_de)

    def acerca_de(self):
        QMessageBox.about(self, "Acerca de", CREDITOS_ACERCA_DE_HTML)

    def predeterminado(self):
        QMessageBox.information(self, NOMBRE_APP, sistema.definir_predeterminado())

    def visor(self):
        return self.tabs.currentWidget()

    def _visor_hace(self, metodo, *args):
        if self.visor():
            getattr(self.visor(), metodo)(*args)

    def poner_modo(self, modo):
        self.modo = modo
        self.modos[modo].setChecked(True)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).modo = modo
        ayudas = {"editar": "Hacé clic en un párrafo para modificarlo.",
                  "texto": "Dibujá un rectángulo donde va el texto.",
                  "imagen": "Dibujá un rectángulo donde va la imagen.",
                  "resaltar": "Dibujá un rectángulo sobre lo que querés resaltar.",
                  "borrar": "Dibujá un rectángulo: se borra definitivamente al guardar."}
        self.statusBar().showMessage(ayudas.get(modo, "Modo lectura."))
        v = self.visor()
        if modo == "editar" and v and not any(p.get_text().strip() for p in v.doc):
            QMessageBox.information(self, "Sin texto editable",
                                    "Este PDF parece escaneado (solo imágenes). Podés agregar texto, "
                                    "imágenes o borrar zonas, pero no editar sus palabras.")

    # ---------- abrir / guardar ----------
    def _clave(self, ruta):
        c, ok = QInputDialog.getText(self, "PDF protegido",
                                     f"Contraseña de {os.path.basename(ruta)}:", QLineEdit.Password)
        return c if ok else None

    def agregar_visor(self, v):
        v.modo = self.modo
        v.cambiado.connect(self._titulos)
        self.tabs.setCurrentIndex(self.tabs.addTab(v, v.nombre()))
        self._titulos()

    def abrir(self, ruta):
        ruta = os.path.abspath(ruta)
        for i in range(self.tabs.count()):
            if self.tabs.widget(i).ruta == ruta:
                self.tabs.setCurrentIndex(i)
                return
        try:
            self.agregar_visor(Visor(core.abrir(ruta, self._clave), ruta))
        except Exception as ex:
            QMessageBox.warning(self, "No se pudo abrir", f"{ruta}\n{ex}")

    def pedir_abrir(self):
        for r in QFileDialog.getOpenFileNames(self, "Abrir PDF", "", "PDF (*.pdf)")[0]:
            self.abrir(r)

    def _titulos(self):
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            self.tabs.setTabText(i, v.nombre() + (" *" if v.modificado else ""))
        v = self.visor()
        self.setWindowTitle(f"{v.nombre()} - {NOMBRE_APP}" if v else NOMBRE_APP)

    def guardar(self):
        v = self.visor()
        if not v:
            return False
        if not v.ruta:
            return self.guardar_como()
        return self._escribir(v, v.ruta)

    def guardar_como(self, reducir=False):
        v = self.visor()
        if not v:
            return False
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar PDF", v.ruta or "combinado.pdf",
                                              "PDF (*.pdf)")
        if not ruta:
            return False
        if not ruta.lower().endswith(".pdf"):
            ruta += ".pdf"
        return self._escribir(v, ruta, reducir)

    def _ocupado(self, mensaje, fn):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.statusBar().showMessage(mensaje)
        QApplication.processEvents()
        try:
            fn()
            self.statusBar().showMessage("Listo.", 4000)
            return True
        except Exception as ex:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "Error", str(ex))
            QApplication.setOverrideCursor(Qt.WaitCursor)
            return False
        finally:
            QApplication.restoreOverrideCursor()

    def _escribir(self, v, ruta, reducir=False):
        ok = self._ocupado("Guardando…", lambda: core.guardar_optimizado(v.doc, ruta, reducir))
        if ok:
            v.ruta, v.modificado = ruta, False
            self._titulos()
        return ok

    def cerrar_pestana(self, i):
        v = self.tabs.widget(i)
        if v.modificado:
            self.tabs.setCurrentIndex(i)
            caja = QMessageBox(QMessageBox.Question, "Cambios sin guardar",
                               f"¿Guardar los cambios de {v.nombre()}?", parent=self)
            si = caja.addButton("Guardar", QMessageBox.AcceptRole)
            no = caja.addButton("Descartar", QMessageBox.DestructiveRole)
            caja.addButton("Cancelar", QMessageBox.RejectRole)
            caja.exec()
            if caja.clickedButton() not in (si, no) or (caja.clickedButton() is si and not self.guardar()):
                return False
        self.tabs.removeTab(i)
        v.deleteLater()
        self._titulos()
        return True

    def closeEvent(self, e):
        while self.tabs.count():
            if not self.cerrar_pestana(0):
                e.ignore()
                return
        e.accept()

    # ---------- combinar / exportar / imprimir ----------
    def combinar(self, rutas=None):
        if self.combinador:               # llegan más archivos del clic derecho
            self.combinador.agregar(rutas or [])
            return
        if rutas is None:
            v = self.visor()
            rutas = [v.ruta] if v and v.ruta else []
        self.combinador = d = DialogoCombinar(self, rutas)
        try:
            if d.exec() != QDialog.Accepted or not d.rutas():
                return

            def hacer():
                self.agregar_visor(Visor(core.combinar(d.rutas(), self._clave)))
            if self._ocupado("Combinando…", hacer):
                self.guardar_como()
        finally:
            self.combinador = None

    def a_word(self):
        v = self.visor()
        if not v:
            return
        base = os.path.splitext(v.ruta or "documento.pdf")[0]
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar a Word", base + ".docx", "Word (*.docx)")
        if ruta and self._ocupado("Convirtiendo a Word…", lambda: core.exportar_word(v.doc, ruta)):
            QMessageBox.information(self, "Exportar", "Documento de Word creado.")

    def a_imagenes(self):
        v = self.visor()
        if not v:
            return
        fmt, ok = QInputDialog.getItem(self, "Formato", "Formato de imagen:", ["png", "jpg"], 0, False)
        if not ok:
            return
        dpi, ok = QInputDialog.getInt(self, "Calidad", "Resolución (DPI):", 150, 50, 600)
        if not ok:
            return
        carpeta = QFileDialog.getExistingDirectory(self, "Carpeta de destino")
        base = os.path.splitext(v.nombre())[0]
        if carpeta and self._ocupado("Exportando imágenes…", lambda: core.exportar_imagenes(
                v.doc, carpeta, base, fmt, dpi)):
            QMessageBox.information(self, "Exportar", f"Se exportaron {v.doc.page_count} imagen(es).")

    def a_pdf(self):
        v = self.visor()
        if not v:
            return
        ruta, _ = QFileDialog.getSaveFileName(self, "Exportar PDF", "copia.pdf", "PDF (*.pdf)")
        if ruta:
            self._ocupado("Exportando…", lambda: core.guardar_optimizado(v.doc, ruta))

    def imprimir(self):
        v = self.visor()
        if not v:
            return
        impresora = QPrinter(QPrinter.HighResolution)
        d = QPrintDialog(impresora, self)
        d.setMinMax(1, v.doc.page_count)
        d.setOption(QPrintDialog.PrintPageRange, True)
        if d.exec() == QDialog.Accepted:
            self._ocupado("Imprimiendo…", lambda: pintar(v.doc, impresora))

    # ---------- arrastrar y soltar ----------
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            if u.toLocalFile().lower().endswith(".pdf"):
                self.abrir(u.toLocalFile())


def pintar(doc, impresora):
    desde, hasta = impresora.fromPage() or 1, impresora.toPage() or doc.page_count
    paginas = range(desde - 1, hasta)

    def orientar(n):
        r = doc[n].rect
        impresora.setPageOrientation(QPageLayout.Landscape if r.width > r.height
                                     else QPageLayout.Portrait)
    orientar(paginas[0])
    p = QPainter()
    if not p.begin(impresora):
        raise RuntimeError("No se pudo iniciar la impresión.")
    try:
        for k, n in enumerate(paginas):
            if k:
                orientar(n)
                impresora.newPage()
            dpi = min(impresora.resolution(), 300)
            img = a_imagen(doc[n].get_pixmap(dpi=dpi, alpha=False))
            vista = p.viewport()
            tam = img.size().scaled(vista.size(), Qt.KeepAspectRatio)
            p.drawImage(QRect((vista.width() - tam.width()) // 2,
                              (vista.height() - tam.height()) // 2,
                              tam.width(), tam.height()), img)
    finally:
        p.end()
