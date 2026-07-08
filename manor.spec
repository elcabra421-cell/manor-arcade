# -*- mode: python ; coding: utf-8 -*-
"""
manor.spec — Configuración de PyInstaller para Manor Arcade.
Genera una carpeta distribuible: dist\ManorArcade\ManorArcade.exe

Uso: pyinstaller manor.spec --clean
"""

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        # Recursos estáticos que van dentro del paquete
        ('assets/logos',         'assets/logos'),
        ('assets/system_logos', 'assets/system_logos'),
        ('assets/intro',        'assets/intro'),
        ('assets/music',        'assets/music'),
        ('sounds',              'sounds'),
        # Manual de usuario — se copia a la raíz del distribuible
        ('Manual_Manor_Arcade.pdf', '.'),
        # Imágenes y vídeos de portadas/previews se copian en post-build
        # para no inflar el ejecutable con los del usuario
    ],
    hiddenimports=[
        'pygame',
        'PIL',
        'PIL.Image',
        'PIL.ImageFilter',
        'PyQt6.QtMultimedia',
        'PyQt6.QtMultimediaWidgets',
        'PyQt6.sip',
        'ssl',
        'hashlib',
        'urllib.request',
        'urllib.parse',
        'requests',
        'requests.adapters',
        'requests.auth',
        'certifi',
        'charset_normalizer',
        'idna',
        'urllib3',
        'license_manager',
        'license_dialog',
        'version',
        'updater',
        'stats_tracker',
        'cheat_manager',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'scipy'],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ManorArcade',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/logos/icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='ManorArcade',
)

# Post-build: mover el PDF desde _internal/ a la raíz del distribuible
import shutil as _shutil, os as _os
_pdf_src  = _os.path.join('dist', 'ManorArcade', '_internal', 'Manual_Manor_Arcade.pdf')
_pdf_dst  = _os.path.join('dist', 'ManorArcade', 'Manual_Manor_Arcade.pdf')
if _os.path.exists(_pdf_src):
    _shutil.copy2(_pdf_src, _pdf_dst)
    _os.remove(_pdf_src)
    print(f'[SPEC] PDF copiado a la raíz: {_pdf_dst}')
