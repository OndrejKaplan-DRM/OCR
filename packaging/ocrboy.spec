# Sestavení přenosné složky: python build.py   (volá PyInstaller s tímto souborem)
# Výsledek: dist/OCRboy/OCRboy.exe (okno) + OCRboy-cli.exe (příkazová řádka a proces pro okno) + models/.
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
EXCLUDES = ["tkinter", "pandas", "scipy", "matplotlib", "IPython", "pytest", "setuptools", "pkg_resources", "ssl", "_ssl",
            "requests", "urllib3", "unittest", "pydoc", "doctest", "lib2to3", "test", "sqlite3", "rapidfuzz",
            "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtSql", "PySide6.QtTest",
            "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets", "PySide6.QtDBus", "PySide6.QtDesigner", "PySide6.QtHelp",
            "PySide6.QtUiTools", "PySide6.QtXml", "PySide6.QtConcurrent", "PySide6.QtNetwork"]
a = Analysis([os.path.join(ROOT, "spustit.py")], pathex=[os.path.join(ROOT, "src")], binaries=[],
             datas=[(os.path.join(ROOT, "LICENSE"), "."), (os.path.join(ROOT, "src", "ocrboy", "data"), "ocrboy/data")],
             hiddenimports=["ocrboy.cli", "ocrboy.selftest", "ocrboy.app", "ocrboy.core.pipeline", "ocrboy.export.docx_out",
                            "ocrboy.export.xlsx_out", "ocrboy.export.text_out", "cv2", "numpy", "tesserocr", "onnxruntime", "yaml"],
             excludes=EXCLUDES, noarchive=False)
# Co aplikace nepotřebuje: softwarové OpenGL, překladač shaderů, TLS (aplikace nesmí na síť), video v OpenCV.
DROP = ("opengl32sw.dll", "d3dcompiler_47.dll", "libcrypto-3-x64.dll", "libssl-3-x64.dll", "qopensslbackend",
        "qschannelbackend", "qcertonlybackend", "Qt6Pdf", "Qt6Quick", "Qt6Qml", "Qt6VirtualKeyboard", "opencv_videoio_ffmpeg")
a.binaries = [b for b in a.binaries if not any(d.lower() in os.path.basename(b[0]).lower() for d in DROP)]
a.datas = [d for d in a.datas if "translations" not in d[0].replace("\\", "/") or
           os.path.basename(d[0]).startswith(("qtbase_cs", "qtbase_en", "qt_cs", "qt_en"))]
pyz = PYZ(a.pure)
kw = dict(exclude_binaries=True, bootloader_ignore_signals=False, strip=False, upx=False)
gui = EXE(pyz, a.scripts, [], name="OCRboy", console=False, **kw)
cli = EXE(pyz, a.scripts, [], name="OCRboy-cli", console=True, **kw)
COLLECT(gui, cli, a.binaries, a.datas, strip=False, upx=False, name="OCRboy")
