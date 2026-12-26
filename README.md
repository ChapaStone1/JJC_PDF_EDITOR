# JJC PDF EDITOR

**Versión Beta 0.1.1** · Lector y editor de PDF para Windows 10/11 y Linux basado en Debian.

Powered by Juan Jose Chaparro Dev & Claude AI.
Sección Ce.P.A.I.D. E.P.S.D. Bahía Blanca. Policía de la Provincia de Buenos Aires, 2026.

## Descarga:

- **Windows 10/11:** [JJC_PDF_Editor_0.1.1_Setup.exe](../../releases/download/v0.1.1-beta/JJC_PDF_Editor_0.1.1_Setup.exe)
- **Linux (Debian):** [jjc-pdf-editor_0.1.1_amd64.deb](../../releases/download/v0.1.1-beta/jjc-pdf-editor_0.1.1_amd64.deb)
- [Ver todas las versiones](../../releases)

## Funciones

- Abrir varios PDF en pestañas, con miniaturas de las páginas y zoom.
- Editar párrafos de texto (fuente, tamaño, color, negrita y cursiva).
- Agregar texto e imágenes, resaltar y borrar zonas definitivamente.
- Combinar PDF, también desde el clic derecho sobre los archivos.
- Organizar páginas: copiar, cortar, pegar, duplicar, eliminar, girar, mover, insertar y extraer.
- Guardar optimizado, con opción de comprimir las imágenes.
- Exportar a Word (.docx), imágenes (PNG o JPG) y PDF.
- Imprimir el documento completo o un rango de páginas.
- Usarlo como lector de PDF predeterminado.
- Deshacer y rehacer.

## Requisitos

| Sistema | Requisito |
|---|---|
| Windows | Windows 10 u 11 de 64 bits |
| Linux | Distribución basada en Debian, 64 bits (amd64) |

## Instalación

Los instaladores se descargan desde la sección **Releases** del repositorio.

### Windows

1. Ejecutar `JJC_PDF_Editor_0.1.1_Setup.exe`.
2. Si aparece SmartScreen (el instalador no está firmado), elegir *Más información* y *Ejecutar de todas formas*.

### Linux

```bash
sudo apt install ./jjc-pdf-editor_0.1.1_amd64.deb
```

Para desinstalar: `sudo apt remove jjc-pdf-editor`

## Uso

### Barra de herramientas

| Botón | Qué hace |
|---|---|
| Leer | Modo de lectura, sin cambios |
| Editar texto | Clic sobre un párrafo para modificarlo |
| Agregar texto | Dibujar un rectángulo donde va el texto |
| Insertar imagen | Dibujar un rectángulo donde va la imagen |
| Resaltar | Dibujar un rectángulo sobre el texto |
| Borrar zona | Elimina el contenido del rectángulo |

### Menú de las miniaturas (clic derecho)

Copiar, cortar, pegar antes o después, duplicar, eliminar, girar, mover, insertar una página en blanco u otro PDF, extraer a un PDF nuevo y copiar la página como imagen. Las páginas copiadas se pueden pegar en otra pestaña. Para elegir varias, usar `Ctrl` o `Shift` al hacer clic. También se pueden reordenar arrastrándolas.

### Atajos de teclado

| Atajo | Acción |
|---|---|
| Ctrl+O | Abrir |
| Ctrl+S | Guardar |
| Ctrl+Shift+S | Guardar como |
| Ctrl+M | Combinar PDF |
| Ctrl+P | Imprimir |
| Ctrl+Z / Ctrl+Y | Deshacer / Rehacer |
| Ctrl+R | Girar 90° |
| Ctrl++ / Ctrl+- | Acercar / Alejar |
| Ctrl+C / Ctrl+X / Ctrl+V | Copiar, cortar y pegar páginas (con las miniaturas activas) |
| Supr | Eliminar páginas (con las miniaturas activas) |
| Ctrl+Q | Salir |

### Combinar desde el clic derecho

Seleccionar varios PDF, hacer clic derecho y elegir **Combinar con JJC PDF EDITOR**.

- **Windows 11:** la opción está en *Mostrar más opciones*. También en *Enviar a*.
- **Linux:** menú propio en Nemo, Dolphin y Nautilus (con `python3-nautilus`). En otros gestores, usar *Abrir con*.

### Lector predeterminado

Menú **Herramientas → Usar como lector de PDF predeterminado**. En Windows hay que confirmar la elección en la pantalla de Configuración.

## Limitaciones

- La edición de texto funciona en PDF con texto real, párrafo por párrafo. La fuente se reemplaza por una equivalente (Sans, Serif o Monoespaciada). No se edita texto girado.
- Los PDF escaneados no tienen texto editable (no incluye OCR).
- La conversión a Word es aproximada en diseños complejos.
- Un PDF protegido con contraseña se guarda sin contraseña.

## Compilar desde el código

Se compila en Ubuntu 24.04 (o similar) y genera ambos instaladores:

```bash
sudo apt install nsis gcc-mingw-w64-x86-64 python3-pip
pip install zstandard
bash build.sh
```

Los archivos quedan en la carpeta `dist/`.

## Estructura del proyecto

| Ruta | Contenido |
|---|---|
| `main.py` | Arranque e instancia única |
| `jjcpdf/core.py` | Operaciones sobre PDF |
| `jjcpdf/visor.py` | Visor, miniaturas y edición |
| `jjcpdf/ventana.py` | Ventana principal, combinar e imprimir |
| `jjcpdf/sistema.py` | Lector predeterminado |
| `jjcpdf/branding.py` | Nombre, versión y créditos |
| `packaging/` | Instaladores de Windows y Linux |

## Tecnologías

Python 3.12, PySide6 (Qt, LGPL), PyMuPDF (AGPL) y pdf2docx.

## Licencia

GNU Affero General Public License v3.0 (AGPL-3.0). Ver el archivo [LICENSE](LICENSE). Cada biblioteca incluida conserva su propia licencia.

Github: https://github.com/ChapaStone1
