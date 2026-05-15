# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['ZZZ自动过剧情.py'],
    pathex=['..'],
    binaries=[],
    datas=[('assets', 'assets'), ('../author_sign.py', '.')],
    hiddenimports=['pynput.keyboard._win32', 'pynput._util.win32', 'cv2', 'numpy', 'pyautogui', 'tkinter', 'pynput'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ZZZSKIP',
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
    uac_admin=True,
    icon=['icon.ico'],
)