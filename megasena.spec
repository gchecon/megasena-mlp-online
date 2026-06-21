# -*- mode: python ; coding: utf-8 -*-
#
# Arquivo de build do PyInstaller para o app Mega-Sena.
#
# Como usar:
#   uv sync --group dev
#   uv run pyinstaller megasena.spec
#
# O resultado fica em dist/megasena/ (pasta com o .exe + dependências).
# Distribua a pasta inteira; a subpasta results/ é criada automaticamente
# ao lado do .exe na primeira execução.

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[],
    hiddenimports=[
        # openpyxl usa importações dinâmicas internas
        "openpyxl.cell._writer",
        "openpyxl.styles.stylesheet",
        "openpyxl.drawing.spreadsheet_drawing",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "pygments", "colorama"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="megasena",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,   # sem janela de console — app Tkinter puro
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="megasena",
)