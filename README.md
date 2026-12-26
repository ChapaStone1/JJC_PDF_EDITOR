# JJC PDF EDITOR (Beta 0.1.0)

Lector y editor de PDF para Windows 10/11 (64 bits) y Linux basado en Debian (amd64).

## Instalar
- **Windows:** ejecutar `JJC_PDF_Editor_0.1.0_Setup.exe`.
- **Linux:** `sudo apt install ./jjc-pdf-editor_0.1.0_amd64.deb`

## Lector predeterminado
Menú *Herramientas → Usar como lector de PDF predeterminado*. En Windows hay que
confirmar la elección en la pantalla de Configuración que se abre.

## Combinar desde el clic derecho
Seleccionar varios PDF → clic derecho → *Combinar con JJC PDF EDITOR*.
En Windows 11 aparece dentro de *Mostrar más opciones* (o en *Enviar a*).
En Linux: menú propio en Nemo, Dolphin y Nautilus (con `python3-nautilus`);
en otros, *Abrir con → Combinar con JJC PDF EDITOR*.

## Límites
- Editar texto funciona en PDF con texto real, por párrafo. La fuente se reemplaza
  por una equivalente (Sans, Serif o Monoespaciada). No se edita texto girado.
- Los PDF escaneados no tienen texto editable (no incluye OCR).
- La conversión a Word es aproximada en diseños complejos.
- Un PDF con contraseña se guarda sin contraseña.

## Compilar
`./build.sh`

## Licencia
GNU AGPL v3, por usar PyMuPDF (AGPL).
