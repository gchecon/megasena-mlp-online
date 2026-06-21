"""Geração de apostas sugeridas, combinando o vetor estatístico com um
componente aleatório de alta qualidade, conforme a posição do "dial"
(requisitos 8, 9 e 10).

Dial:
    0.0  -> 100% estatístico, 0% aleatório
    1.0  -> 0% estatístico, 100% aleatório
    0.5  -> 50% / 50%
"""
from __future__ import annotations

import numpy as np

from .statistics_engine import N_NUMEROS, NUMEROS

DEZENAS_POR_JOGO = 6  # aposta mínima da Mega-Sena


def make_rng() -> np.random.Generator:
    """PCG64 semeado por entropia do SO: gerador pseudo-aleatório de alta
    qualidade estatística, com period e independência muito superiores ao
    Mersenne Twister legado (requisito 8 - "mais próximo da independência
    dos dados")."""
    return np.random.default_rng()


def uniform_weights() -> np.ndarray:
    return np.full(N_NUMEROS, 1.0 / N_NUMEROS)


def blend_weights(stat_weights: np.ndarray, dial: float) -> np.ndarray:
    """Combina pesos estatísticos com pesos uniformes (puro acaso) conforme
    a posição do dial (requisito 9). dial em [0, 1]."""
    dial = float(np.clip(dial, 0.0, 1.0))
    blended = (1.0 - dial) * stat_weights + dial * uniform_weights()
    soma = blended.sum()
    return blended / soma if soma > 0 else uniform_weights()


def generate_single_bet(weights: np.ndarray, rng: np.random.Generator) -> list[int]:
    escolhidos = rng.choice(
        np.array(NUMEROS), size=DEZENAS_POR_JOGO, replace=False, p=weights
    )
    return sorted(int(n) for n in escolhidos)


def generate_bets(
    quantidade: int, stat_weights: np.ndarray, dial: float, rng: np.random.Generator | None = None
) -> list[list[int]]:
    """Gera `quantidade` apostas (jogos de 6 dezenas), evitando jogos
    duplicados sempre que possível."""
    rng = rng or make_rng()
    final_weights = blend_weights(stat_weights, dial)

    apostas: list[list[int]] = []
    vistos: set[tuple[int, ...]] = set()
    tentativas_max = quantidade * 50

    tentativas = 0
    while len(apostas) < quantidade and tentativas < tentativas_max:
        jogo = generate_single_bet(final_weights, rng)
        chave = tuple(jogo)
        if chave not in vistos:
            vistos.add(chave)
            apostas.append(jogo)
        tentativas += 1

    while len(apostas) < quantidade:  # fallback se espaço de jogos esgotar
        apostas.append(generate_single_bet(final_weights, rng))

    return apostas


def format_bets_as_text(apostas: list[list[int]]) -> str:
    linhas = ["Apostas sugeridas - Mega-Sena", "=" * 32, ""]
    for i, jogo in enumerate(apostas, start=1):
        numeros = " - ".join(f"{n:02d}" for n in jogo)
        linhas.append(f"Jogo {i:02d}: {numeros}")
    return "\n".join(linhas) + "\n"


def format_bets_with_stats(
    apostas: list[list[int]],
    freq: np.ndarray,
    atraso: np.ndarray,
    n_concursos: int,
) -> str:
    """Formata os jogos com estatísticas de frequência e atraso por dezena."""
    linhas = [
        f"Apostas sugeridas – Mega-Sena  ({n_concursos} concursos históricos)",
        "=" * 58,
        "",
    ]
    col_dez  = "Dez"
    col_freq = "Freq"
    col_atr  = "Atraso"
    for i, jogo in enumerate(apostas, start=1):
        numeros_str = " - ".join(f"{n:02d}" for n in jogo)
        linhas.append(f"Jogo {i:02d}: {numeros_str}")
        linhas.append(f"  {col_dez:>4}  {col_freq:>5}  {col_atr:>6}")
        for n in jogo:
            f = int(freq[n - 1])
            a = int(atraso[n - 1])
            linhas.append(f"  {n:>4}  {f:>5}  {a:>6} conc.")
        linhas.append("")
    return "\n".join(linhas)
