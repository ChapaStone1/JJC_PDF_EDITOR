"""Arma un Python portátil (Windows o Linux x86_64) con las dependencias.
Uso: python preparar_runtime.py win|linux destino"""
import io, json, bz2, os, shutil, subprocess, sys, tarfile, urllib.request, zipfile
import zstandard

PLAT, DEST = sys.argv[1], os.path.abspath(sys.argv[2])
SUB = {"win": "win-64", "linux": "linux-64"}[PLAT]
BASE = f"https://conda.anaconda.org/conda-forge/{SUB}/"
PAQUETES = ["python", "bzip2", "libffi", "liblzma", "libsqlite", "libzlib", "openssl", "libexpat"]
PAQUETES += (["vc14_runtime", "vcomp14"] if PLAT == "win" else
             ["ncurses", "readline", "libuuid", "libnsl", "libxcrypt", "libgcc", "libstdcxx", "libgomp"])
RUEDAS = ["PySide6-Essentials==6.8.3", "shiboken6==6.8.3", "PyMuPDF==1.26.3", "pdf2docx==0.5.8",
          "python-docx", "lxml", "fonttools", "numpy<2.3", "opencv-python-headless==4.11.0.86",
          "typing_extensions"]

repo = json.loads(bz2.decompress(urllib.request.urlopen(BASE + "repodata.json.bz2").read()))
todos = {**repo.get("packages", {}), **repo.get("packages.conda", {})}


def clave(item):
    nombre, m = item
    v = tuple(int(x) if x.isdigit() else 0 for x in m["version"].replace("_", ".").split("."))
    return v, m.get("build_number", 0), m.get("timestamp", 0), nombre.endswith(".conda")


os.makedirs(DEST, exist_ok=True)
for paquete in PAQUETES:
    cand = [(f, m) for f, m in todos.items() if m["name"] == paquete]
    if paquete == "python":
        cand = [(f, m) for f, m in cand if m["version"].startswith("3.12.") and m["build"].endswith("cpython")]
    if paquete == "openssl":
        cand = [(f, m) for f, m in cand if m["version"].startswith("3.")]
    archivo, meta = max(cand, key=clave)
    print(archivo)
    datos = urllib.request.urlopen(BASE + archivo).read()
    if archivo.endswith(".conda"):
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            interno = next(n for n in z.namelist() if n.startswith("pkg-"))
            flujo = zstandard.ZstdDecompressor().stream_reader(io.BytesIO(z.read(interno)))
            with tarfile.open(fileobj=flujo, mode="r|") as t:
                t.extractall(DEST, filter="tar")
    else:
        with tarfile.open(fileobj=io.BytesIO(datos), mode="r:bz2") as t:
            t.extractall(DEST, filter="tar")

site = os.path.join(DEST, "Lib", "site-packages") if PLAT == "win" else \
    os.path.join(DEST, "lib", "python3.12", "site-packages")
plataformas = ["win_amd64"] if PLAT == "win" else \
    ["manylinux_2_28_x86_64", "manylinux_2_27_x86_64", "manylinux_2_17_x86_64", "manylinux2014_x86_64"]
cmd = [sys.executable, "-m", "pip", "install", "--no-deps", "--only-binary=:all:", "--upgrade",
       "--python-version", "3.12", "--implementation", "cp", "--target", site]
for p in plataformas:
    cmd += ["--platform", p]
subprocess.run(cmd + RUEDAS, check=True)

if PLAT == "win":   # las DLL van junto a los .pyd para que Windows las encuentre sin conda
    origen = os.path.join(DEST, "Library", "bin")
    if os.path.isdir(origen):
        for n in os.listdir(origen):
            if n.lower().endswith(".dll"):
                shutil.copy2(os.path.join(origen, n), os.path.join(DEST, "DLLs", n))
        shutil.rmtree(os.path.join(DEST, "Library"))

# ---- recorte: fuera todo lo que el programa no usa ----
def borrar(*partes):
    r = os.path.join(*partes)
    if os.path.isdir(r):
        shutil.rmtree(r)
    elif os.path.exists(r):
        os.remove(r)

for sobra in ("conda-meta", "include", "info", "share/man", "share/doc", "share/terminfo",
              "Library/include", "Lib/test", "lib/python3.12/test", "Lib/idlelib",
              "lib/python3.12/idlelib", "Lib/tkinter", "lib/python3.12/tkinter",
              "Lib/ensurepip", "lib/python3.12/ensurepip", "Tools", "tcl"):
    borrar(DEST, sobra)
borrar(site, "pip"); borrar(site, "bin")
import glob
for patron in ("**/*WaylandCompositor*", "**/*WaylandEglCompositor*", "**/*pyside6qml*", "**/wayland-graphics-integration-server"):
    for r in glob.glob(os.path.join(site, "PySide6", patron), recursive=True):
        borrar(r)

pyside = os.path.join(site, "PySide6")
USADOS = ("Core", "Gui", "Widgets", "Network", "PrintSupport", "DBus", "XcbQpa", "Wayland",
          "OpenGL", "Svg", "WlShellIntegration", "EglFS")
for nombre in os.listdir(pyside):
    ruta = os.path.join(pyside, nombre)
    base = nombre.split(".")[0]
    es_modulo = base.startswith("Qt") and nombre.endswith((".pyd", ".abi3.so", ".pyi", ".dll"))
    if es_modulo:
        corto = base[3:] if base.startswith("Qt6") else base[2:]
        if not corto.startswith(USADOS):
            borrar(ruta)
    elif nombre.endswith((".exe", ".pyi")) or nombre in (
            "qml", "include", "typesystems", "glue", "scripts", "support", "doc", "metatypes",
            "resources", "lupdate", "lrelease", "qmlformat", "qmllint", "qmlls", "assistant",
            "designer", "linguist", "balsam", "balsamui"):
        borrar(ruta)
for lib in (os.path.join(pyside, "Qt", "lib"),):
    if os.path.isdir(lib):
        for n in os.listdir(lib):
            if n.startswith("libQt6") and not n[6:].startswith(USADOS):
                borrar(lib, n)
for sobra in ("qml", "libexec", "metatypes", "translations/qtwebengine_locales"):
    borrar(pyside, "Qt", sobra)
for tr in (os.path.join(pyside, "translations"), os.path.join(pyside, "Qt", "translations")):
    if os.path.isdir(tr):
        for n in os.listdir(tr):
            if n != "qtbase_es.qm":
                borrar(tr, n)
for plugins in (os.path.join(pyside, "plugins"), os.path.join(pyside, "Qt", "plugins")):
    if os.path.isdir(plugins):
        for n in os.listdir(plugins):
            if not n.startswith(("platform", "imageformats", "printsupport", "styles",
                                 "xcbglintegrations", "wayland", "iconengines", "egldeviceintegrations")):
                borrar(plugins, n)
        borrar(plugins, "imageformats", "libqpdf.so"); borrar(plugins, "imageformats", "qpdf.dll")
        borrar(plugins, "platformthemes", "libqgtk3.so")
        borrar(plugins, "platforminputcontexts", "qtvirtualkeyboardplugin.dll")
        borrar(plugins, "platforminputcontexts", "libqtvirtualkeyboardplugin.so")
for raiz, dirs, _ in os.walk(DEST):
    for d in list(dirs):
        if d in ("__pycache__", "tests"):
            shutil.rmtree(os.path.join(raiz, d)); dirs.remove(d)
