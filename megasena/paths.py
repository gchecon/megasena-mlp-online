"""Caminhos centrais do projeto.

Mantido em um único lugar para que o restante da aplicação nunca precise
recalcular onde fica a pasta `results/` (banco de dados + config.json),
independentemente do diretório de trabalho a partir do qual o app é executado.

Quando empacotado com PyInstaller, `__file__` aponta para sys._MEIPASS,
um diretório temporário somente-leitura. Nesse caso usamos o diretório do
executável (sys.executable) como raiz, para que results/ fique ao lado do
.exe e seja gravável.
"""
import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = PACKAGE_DIR.parent

RESULTS_DIR = PROJECT_ROOT / "results"
DB_PATH = RESULTS_DIR / "megasena.db"
CONFIG_PATH = RESULTS_DIR / "config.json"


def ensure_results_dir() -> None:
    """Garante que a pasta results/ exista (requisito 4)."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
