"""Operaciones sobre PDF, sin interfaz gráfica."""
import html
import os
import tempfile

import pymupdf


def abrir(ruta, pedir_clave=None):
    with open(ruta, "rb") as f:          # en memoria: no bloquea el archivo en Windows
        datos = f.read()
    doc = pymupdf.open(stream=datos, filetype="pdf")
    if doc.needs_pass:
        clave = pedir_clave(ruta) if pedir_clave else None
        if not clave or not doc.authenticate(clave):
            raise ValueError("Contraseña incorrecta o no ingresada.")
    return doc


def guardar_optimizado(doc, destino, comprimir_imagenes=False):
    """Escribe una copia optimizada sin modificar el documento abierto."""
    copia = pymupdf.open(stream=doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE), filetype="pdf")
    if comprimir_imagenes:
        copia.rewrite_images(dpi_threshold=160, dpi_target=150, quality=75)
    try:
        copia.subset_fonts()
    except Exception:
        pass                             # algunas fuentes no admiten recorte
    carpeta = os.path.dirname(os.path.abspath(destino))
    fd, tmp = tempfile.mkstemp(suffix=".pdf", dir=carpeta)
    os.close(fd)
    try:
        copia.save(tmp, garbage=4, deflate=True, deflate_images=True,
                   deflate_fonts=True, use_objstms=1)
        os.replace(tmp, destino)         # reemplazo atómico: no corrompe el original
    finally:
        copia.close()
        if os.path.exists(tmp):
            os.remove(tmp)


def combinar(rutas, pedir_clave=None):
    salida = pymupdf.open()
    indice = []
    for ruta in rutas:
        origen = abrir(ruta, pedir_clave)
        indice.append([1, os.path.splitext(os.path.basename(ruta))[0], salida.page_count + 1])
        salida.insert_pdf(origen)
        origen.close()
    salida.set_toc(indice)
    return salida


def bloques_de_texto(pagina):
    """Párrafos editables: rectángulo, texto y estilo dominante."""
    bloques = []
    banderas = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    for b in pagina.get_text("dict", flags=banderas)["blocks"]:
        lineas, spans = [], []
        for linea in b.get("lines", []):
            if abs(linea["dir"][0] - 1) > 0.01:
                continue                 # texto girado: no se edita
            lineas.append("".join(s["text"] for s in linea["spans"]))
            spans += linea["spans"]
        texto = "\n".join(lineas).strip()
        if not texto:
            continue
        s = max(spans, key=lambda x: len(x["text"]))
        nombre = s["font"].lower()
        familia = "monospace" if ("mono" in nombre or "courier" in nombre) else (
            "serif" if ("times" in nombre or (s["flags"] & 4 and "arial" not in nombre
                        and "calibri" not in nombre and "helv" not in nombre)) else "sans-serif")
        bloques.append({
            "rect": pymupdf.Rect(b["bbox"]),
            "texto": texto,
            "tam": round(s["size"], 1),
            "color": "#%06x" % s["color"],
            "negrita": bool(s["flags"] & 16) or "bold" in nombre,
            "cursiva": bool(s["flags"] & 2) or "italic" in nombre,
            "familia": familia,
            "lineas": len(lineas),
        })
    return bloques


def escribir_texto(pagina, rect, texto, estilo):
    css = (f"* {{font-family:{estilo['familia']}; font-size:{estilo['tam']}px; color:{estilo['color']};"
           f" font-weight:{'bold' if estilo['negrita'] else 'normal'};"
           f" font-style:{'italic' if estilo['cursiva'] else 'normal'};"
           " line-height:1.2; margin:0; padding:0;}")
    cuerpo = "<div>" + html.escape(texto).replace("\n", "<br>") + "</div>"
    pagina.insert_htmlbox(rect, cuerpo, css=css, scale_low=0)


def reemplazar_bloque(pagina, bloque, texto, estilo):
    """Borra solo el texto del bloque (conserva imágenes y dibujos) y lo reescribe."""
    r = pymupdf.Rect(bloque["rect"])
    margen = min(1.5, r.height / 8)   # no rozar renglones vecinos
    pagina.add_redact_annot(r + (0, margen, 0, -margen), fill=False)
    pagina.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    if not texto.strip():
        return
    nuevo = pymupdf.Rect(r.x0, r.y0, r.x1, r.y1)
    limite = pagina.rect.width if not pagina.rotation else pagina.cropbox.width
    if bloque["lineas"] == 1:            # una línea: puede crecer hacia la derecha
        nuevo.x1 = max(r.x1 + 2, limite - 20)
    else:
        nuevo.x1 = r.x1 + 3
    alto = pagina.cropbox.height
    nuevo.y1 = min(alto, r.y1 + max(estilo["tam"] * 1.5, r.height * 0.15))
    escribir_texto(pagina, nuevo, texto, estilo)


def exportar_word(doc, destino):
    from pdf2docx import Converter
    with tempfile.TemporaryDirectory() as d:
        origen = os.path.join(d, "origen.pdf")
        doc.save(origen, encryption=pymupdf.PDF_ENCRYPT_NONE)
        conv = Converter(origen)
        try:
            conv.convert(destino)
        finally:
            conv.close()


def exportar_imagenes(doc, carpeta, base, formato="png", dpi=150):
    rutas = []
    for i, pagina in enumerate(doc, 1):
        ruta = os.path.join(carpeta, f"{base}_pagina_{i:03d}.{formato}")
        n = 1
        while os.path.exists(ruta):      # no pisar archivos existentes
            n += 1
            ruta = os.path.join(carpeta, f"{base}_pagina_{i:03d}_{n}.{formato}")
        pix = pagina.get_pixmap(dpi=dpi, alpha=False)
        if formato == "jpg":
            pix.save(ruta, jpg_quality=90)
        else:
            pix.save(ruta)
        rutas.append(ruta)
    return rutas
