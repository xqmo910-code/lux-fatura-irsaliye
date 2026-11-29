# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build dosyası (Windows .exe için). build.spec ile üretirsen gömülü
# fontlar (assets/fonts) da pakete girer; workflow komut satırı Arial kullanır.
datas = [('assets/fonts', 'assets/fonts')]
hiddenimports = []  # Not: PyQt6'da QtPdf modülü YOKTUR; Windows yazdırma ShellExecute ile yapılır
block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='LuxFaturaIrsaliye',
    icon='assets/icon.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
