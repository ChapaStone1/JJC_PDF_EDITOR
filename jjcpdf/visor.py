"""Visor de un documento: miniaturas, páginas y edición."""
import os

import pymupdf
from PySide6.QtCore import Qt, QRectF, QSize, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QColorDialog, QComboBox, QDialog,
                               QDialogButtonBox, QDoubleSpinBox, QFileDialog, QHBoxLayout,
                               QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
                               QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget)

from . import core


def a_imagen(pix):
    return QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()


class DialogoTexto(QDialog):
    def __init__(self, padre, texto="", estilo=None):
        super().__init__(padre)
        self.setWindowTitle("Editar texto")
        self.resize(560, 340)
        e = estilo or {"tam": 12, "color": "#000000", "negrita": False,
                       "cursiva": False, "familia": "sans-serif"}
        self.color = e["color"]
        v = QVBoxLayout(self)
        barra = QHBoxLayout()
        self.familia = QComboBox()
        for nombre, valor in (("Sans (Arial)", "sans-serif"), ("Serif (Times)", "serif"),
                              ("Monoespaciada", "monospace")):
            self.familia.addItem(nombre, valor)
        self.familia.setCurrentIndex(self.familia.findData(e["familia"]))
        self.tam = QDoubleSpinBox()
        self.tam.setRange(4, 200)
        self.tam.setValue(e["tam"])
        self.negrita = QCheckBox("Negrita")
        self.negrita.setChecked(e["negrita"])
        self.cursiva = QCheckBox("Cursiva")
        self.cursiva.setChecked(e["cursiva"])
        boton = QPushButton("Color…")
        boton.clicked.connect(self._elegir_color)
        for w in (self.familia, self.tam, self.negrita, self.cursiva, boton):
            barra.addWidget(w)
        v.addLayout(barra)
        self.texto = QPlainTextEdit(texto)
        v.addWidget(self.texto)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Cancel).setText("Cancelar")
        bb.button(QDialogButtonBox.Ok).setText("Aplicar")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.texto.setFocus()

    def _elegir_color(self):
        c = QColorDialog.getColor(QColor(self.color), self)
        if c.isValid():
            self.color = c.name()

    def estilo(self):
        return {"tam": self.tam.value(), "color": self.color, "negrita": self.negrita.isChecked(),
                "cursiva": self.cursiva.isChecked(), "familia": self.familia.currentData()}


class Pagina(QWidget):
    def __init__(self, visor, numero):
        super().__init__()
        self.visor, self.numero = visor, numero
        self.pix = None
        self.bloques = None
        self.inicio = self.fin = None
        self.sobre = None
        self.setMouseTracking(True)
        r = visor.doc[numero].rect
        self.setFixedSize(int(r.width * visor.escala), int(r.height * visor.escala))

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.white)
        if self.pix is None:              # se dibuja solo lo visible (ahorra memoria)
            pm = self.visor.doc[self.numero].get_pixmap(
                matrix=pymupdf.Matrix(self.visor.escala, self.visor.escala)
                * pymupdf.Matrix(self.devicePixelRatioF(), self.devicePixelRatioF()), alpha=False)
            self.pix = QPixmap.fromImage(a_imagen(pm))
        p.drawPixmap(self.rect(), self.pix)
        if self.visor.modo == "editar" and self.sobre is not None:
            p.setPen(QPen(QColor("#1565c0"), 1.5, Qt.DashLine))
            p.drawRect(self._a_pantalla(self.sobre["rect"]))
        if self.inicio and self.fin:
            p.setPen(QPen(QColor("#1565c0"), 1))
            p.fillRect(QRectF(self.inicio, self.fin).normalized(), QColor(255, 220, 0, 70))
            p.drawRect(QRectF(self.inicio, self.fin).normalized())

    def _a_pantalla(self, rect):
        r = rect * self.visor.doc[self.numero].rotation_matrix
        e = self.visor.escala
        return QRectF(r.x0 * e, r.y0 * e, r.width * e, r.height * e)

    def _a_pdf(self, rect_pantalla):
        e = self.visor.escala
        r = rect_pantalla.normalized()
        return pymupdf.Rect(r.left() / e, r.top() / e, r.right() / e, r.bottom() / e) \
            * self.visor.doc[self.numero].derotation_matrix

    def _bloque_en(self, pos):
        if self.bloques is None:
            self.bloques = core.bloques_de_texto(self.visor.doc[self.numero])
        return next((b for b in self.bloques if self._a_pantalla(b["rect"]).contains(pos)), None)

    def mouseMoveEvent(self, ev):
        if self.inicio:
            self.fin = ev.position()
            self.update()
        elif self.visor.modo == "editar":
            b = self._bloque_en(ev.position())
            if b is not self.sobre:
                self.sobre = b
                self.setCursor(Qt.IBeamCursor if b else Qt.ArrowCursor)
                self.update()

    def mousePressEvent(self, ev):
        self.visor.actual = self.numero
        if ev.button() != Qt.LeftButton:
            return
        if self.visor.modo == "editar":
            b = self._bloque_en(ev.position())
            if b:
                QTimer.singleShot(0, lambda: self.visor.editar_bloque(self.numero, b))
        elif self.visor.modo:
            self.inicio = self.fin = ev.position()

    def mouseReleaseEvent(self, _):
        if not self.inicio:
            return
        r = QRectF(self.inicio, self.fin).normalized()
        self.inicio = self.fin = None
        self.update()
        if r.width() > 5 and r.height() > 5:
            rect = self._a_pdf(r)
            QTimer.singleShot(0, lambda: self.visor.usar_area(self.numero, rect))


class Visor(QSplitter):
    cambiado = Signal()

    def __init__(self, doc, ruta=None):
        super().__init__(Qt.Horizontal)
        self.doc, self.ruta = doc, ruta
        self.escala, self.modo, self.actual = 1.25, None, 0
        self.modificado = ruta is None
        self.deshacer_pila, self.rehacer_pila = [], []

        self.minis = QListWidget()
        self.minis.setIconSize(QSize(110, 150))
        self.minis.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.minis.setDragDropMode(QAbstractItemView.InternalMove)
        self.minis.model().rowsMoved.connect(lambda *_: QTimer.singleShot(0, self._reordenar))
        self.minis.itemClicked.connect(lambda it: self.ir_a(self.minis.row(it)))
        self.addWidget(self.minis)

        self.area = QScrollArea()
        self.area.setAlignment(Qt.AlignHCenter)
        self.area.setWidgetResizable(True)
        self.addWidget(self.area)
        self.setSizes([160, 900])
        self.setStretchFactor(1, 1)
        self.cola = []
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self._miniatura)
        self.recargar()

    def recargar(self):
        pos = self.area.verticalScrollBar().value()
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setSpacing(12)
        self.paginas = [Pagina(self, i) for i in range(self.doc.page_count)]
        for p in self.paginas:
            lay.addWidget(p, 0, Qt.AlignHCenter)
        lay.addStretch()
        self.area.setWidget(cont)
        QTimer.singleShot(0, lambda: self.area.verticalScrollBar().setValue(pos))
        self.minis.clear()
        for i in range(self.doc.page_count):
            it = QListWidgetItem(str(i + 1))
            it.setData(Qt.UserRole, i)
            self.minis.addItem(it)
        self.cola = list(range(self.doc.page_count))
        self.actual = min(self.actual, self.doc.page_count - 1)
        self.reloj.start(10)

    def _miniatura(self):                 # de a una, para que la ventana no se trabe
        if not self.cola:
            self.reloj.stop()
            return
        i = self.cola.pop(0)
        pagina = self.doc[i]
        z = 140 / max(pagina.rect.width, pagina.rect.height)
        pm = pagina.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        self.minis.item(i).setIcon(QIcon(QPixmap.fromImage(a_imagen(pm))))

    def zoom(self, factor):
        self.escala = max(0.25, min(5.0, self.escala * factor))
        self.recargar()

    def ir_a(self, i):
        self.actual = i
        self.area.verticalScrollBar().setValue(self.paginas[i].y())

    # ---------- cambios con deshacer ----------
    def modificar(self, accion):
        antes = self.doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE)
        try:
            accion()
        except Exception as ex:
            self.doc = pymupdf.open(stream=antes, filetype="pdf")
            QMessageBox.warning(self, "No se pudo aplicar", str(ex))
            self.recargar()
            return
        self.deshacer_pila = (self.deshacer_pila + [antes])[-15:]
        self.rehacer_pila.clear()
        self.modificado = True
        self.recargar()
        self.cambiado.emit()

    def _restaurar(self, origen, destino):
        if not origen:
            return
        destino.append(self.doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE))
        self.doc = pymupdf.open(stream=origen.pop(), filetype="pdf")
        self.modificado = True
        self.recargar()
        self.cambiado.emit()

    def deshacer(self):
        self._restaurar(self.deshacer_pila, self.rehacer_pila)

    def rehacer(self):
        self._restaurar(self.rehacer_pila, self.deshacer_pila)

    def editar_bloque(self, n, bloque):
        d = DialogoTexto(self, bloque["texto"], bloque)
        if d.exec() == QDialog.Accepted:
            texto, estilo = d.texto.toPlainText(), d.estilo()
            self.modificar(lambda: core.reemplazar_bloque(self.doc[n], bloque, texto, estilo))

    def usar_area(self, n, rect):
        if self.modo == "texto":
            d = DialogoTexto(self)
            if d.exec() == QDialog.Accepted and d.texto.toPlainText().strip():
                self.modificar(lambda: core.escribir_texto(
                    self.doc[n], rect, d.texto.toPlainText(), d.estilo()))
        elif self.modo == "imagen":
            ruta, _ = QFileDialog.getOpenFileName(self, "Insertar imagen", "",
                                                  "Imágenes (*.png *.jpg *.jpeg *.bmp)")
            if ruta:
                self.modificar(lambda: self.doc[n].insert_image(
                    rect, filename=ruta, rotate=self.doc[n].rotation))
        elif self.modo == "resaltar":
            self.modificar(lambda: self.doc[n].add_highlight_annot(rect))
        elif self.modo == "borrar":       # borrado definitivo de texto, imagen y dibujos
            def borrar():
                self.doc[n].add_redact_annot(rect, fill=(1, 1, 1))
                self.doc[n].apply_redactions()
            self.modificar(borrar)

    # ---------- páginas ----------
    def seleccion(self):
        return sorted(self.minis.row(i) for i in self.minis.selectedItems()) or [self.actual]

    def girar(self):
        sel = self.seleccion()
        self.modificar(lambda: [self.doc[i].set_rotation((self.doc[i].rotation + 90) % 360)
                                for i in sel])

    def eliminar_paginas(self):
        sel = self.seleccion()
        if len(sel) >= self.doc.page_count:
            QMessageBox.information(self, "Eliminar", "El documento necesita al menos una página.")
            return
        if QMessageBox.question(self, "Eliminar", f"¿Eliminar {len(sel)} página(s)?") == QMessageBox.Yes:
            self.modificar(lambda: self.doc.delete_pages(sel))

    def extraer_paginas(self):
        sel = self.seleccion()
        ruta, _ = QFileDialog.getSaveFileName(self, "Extraer páginas", "extracto.pdf", "PDF (*.pdf)")
        if ruta:
            nuevo = pymupdf.open()
            for i in sel:
                nuevo.insert_pdf(self.doc, from_page=i, to_page=i)
            core.guardar_optimizado(nuevo, ruta)

    def _reordenar(self):
        orden = [self.minis.item(i).data(Qt.UserRole) for i in range(self.minis.count())]
        if orden != list(range(self.doc.page_count)):
            self.modificar(lambda: self.doc.select(orden))

    def nombre(self):
        return os.path.basename(self.ruta) if self.ruta else "Sin título.pdf"
