"""Persistência de configurações simples do app (requisito 2).

Guarda, entre outras coisas, o último arquivo/diretório navegado, para que a
próxima navegação (filedialog) comece de onde o usuário parou.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .paths import CONFIG_PATH, ensure_results_dir

_STAT_WEIGHTS_DEFAULTS: dict[str, int] = {
    "atraso": 35,
    "frequencia": 30,
    "dezena": 15,
    "bayesiano": 20,
}

_DEFAULTS: dict[str, Any] = {
    "last_file_path": "",
    "last_dir": str(Path.home()),
    "stat_weights": dict(_STAT_WEIGHTS_DEFAULTS),
}


def load_config() -> dict[str, Any]:
    ensure_results_dir()
    if not CONFIG_PATH.exists():
        return dict(_DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = dict(_DEFAULTS)
        merged.update(data)
        return merged
    except (json.JSONDecodeError, OSError):
        return dict(_DEFAULTS)


def save_config(data: dict[str, Any]) -> None:
    ensure_results_dir()
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def set_last_file(file_path: str) -> None:
    cfg = load_config()
    cfg["last_file_path"] = file_path
    cfg["last_dir"] = str(Path(file_path).resolve().parent)
    save_config(cfg)


def get_initial_dir() -> str:
    cfg = load_config()
    last_dir = cfg.get("last_dir") or str(Path.home())
    return last_dir if Path(last_dir).is_dir() else str(Path.home())


def get_last_file_path() -> str:
    return load_config().get("last_file_path", "")


def get_stat_weights() -> dict[str, int]:
    saved = load_config().get("stat_weights", {})
    return {k: int(saved.get(k, v)) for k, v in _STAT_WEIGHTS_DEFAULTS.items()}


def save_stat_weights(weights: dict[str, int]) -> None:
    cfg = load_config()
    cfg["stat_weights"] = weights
    save_config(cfg)
