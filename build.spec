# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 6+ uyumlu (workflow bu dosyayı değil komut satırını kullanır;
# yerel derleme için: pyinstaller build.spec)
a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[("assets/fonts", "assets/fonts"), ("assets/icon.ico", "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="LuxFaturaIrsaliye",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/icon.ico",
)
