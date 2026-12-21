# -*- mode: python ; coding: utf-8 -*-
# Uso: pyinstaller --noconfirm NexusControl.spec          (pasta com NexusControl.exe — inicia mais rápido)
#      set NEXUS_ONEFILE=1 && pyinstaller ...             (um único NexusControl.exe portátil)
import os
from PyInstaller.utils.hooks import collect_data_files

onefile = os.environ.get("NEXUS_ONEFILE") == "1"

a = Analysis(
    ["src/main.py"],
    pathex=["src"],
    datas=[("assets", "assets")] + collect_data_files("qtawesome"),
    hiddenimports=[],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia", "PySide6.QtSql", "PySide6.QtCharts"],
    noarchive=False,
)
pyz = PYZ(a.pure)

if onefile:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="NexusControl", console=False,
              icon="assets/icons/nexus.ico", upx=False)
else:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="NexusControl", console=False,
              icon="assets/icons/nexus.ico", upx=False)
    coll = COLLECT(exe, a.binaries, a.datas, name="NexusControl", upx=False)
