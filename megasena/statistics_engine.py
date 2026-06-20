"""Motor estatístico (requisito 8).

Implementa os critérios pedidos:
  - Atraso: quantos concursos se passaram desde a última vez que o número saiu
    (quanto maior o atraso, maior o peso/score atribuído).
  - Frequência: quantas vezes o número já saiu no histórico
    (quanto menor a frequência, maior o peso/score atribuído).
  - Distribuição por dezena (grupos 1-10, 11-20, ..., 51-60): números de
    dezenas historicamente sub-representadas recebem um bônus.
  - Inferência bayesiana: atualização Beta-Binomial (prior uniforme Beta(1,1))
    sobre a probabilidade de cada número ser sorteado, usada para suavizar
    e regularizar o score puramente heurístico acima.

NOTA ESTATÍSTICA (para o usuário/dev): em um sorteio honesto, cada concurso é
independente dos anteriores - "atraso" e "frequência passada" não alteram a
probabilidade real do próximo sorteio (cada dezena tem sempre probabilidade
6/60 de ser sorteada). Os critérios acima são heurísticas amplamente usadas
por apostadores (e explicitamente solicitadas no requisito 8), não uma
afirmação de que alteram a probabilidade real. A camada bayesiana serve
justamente para regularizar essas heurísticas em direção à uniformidade
quando a amostra é grande.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .database import Concurso

NUMEROS = list(range(1, 61))
N_NUMEROS = 60
DEZENA_SIZE = 10


@dataclass
class StatWeights:
    """Pesos relativos de cada critério estatístico, devem somar 1.0."""
    atraso: float = 0.35
    frequencia: float = 0.30
    dezena: float = 0.15
    bayesiano: float = 0.20

    def normalizado(self) -> "StatWeights":
        total = self.atraso + self.frequencia + self.dezena + self.bayesiano
        if total <= 0:
            return StatWeights(0.25, 0.25, 0.25, 0.25)
        return StatWeights(
            self.atraso / total,
            self.frequencia / total,
            self.dezena / total,
            self.bayesiano / total,
        )


def _dezena_grupo(numero: int) -> int:
    """0..5 -> 1-10, 11-20, ..., 51-60."""
    return min((numero - 1) // DEZENA_SIZE, 5)


def compute_frequencies(concursos: list[Concurso]) -> np.ndarray:
    freq = np.zeros(N_NUMEROS, dtype=float)
    for c in concursos:
        for d in c.dezenas:
            freq[d - 1] += 1
    return freq


def compute_atraso(concursos: list[Concurso]) -> np.ndarray:
    """Para cada número, quantos concursos (mais recentes) se passaram desde
    a última vez que ele saiu. Se nunca saiu, atraso = total de concursos."""
    total = len(concursos)
    ultimo_visto = {n: None for n in NUMEROS}
    for idx, c in enumerate(concursos):  # já ordenado por concurso asc
        for d in c.dezenas:
            ultimo_visto[d] = idx
    atraso = np.zeros(N_NUMEROS, dtype=float)
    for n in NUMEROS:
        idx = ultimo_visto[n]
        atraso[n - 1] = total if idx is None else (total - 1 - idx)
    return atraso


def compute_dezena_bonus(freq: np.ndarray) -> np.ndarray:
    """Números pertencentes a grupos de dezena historicamente menos
    sorteados recebem um bônus proporcional ao déficit do grupo."""
    grupo_freq = np.zeros(6, dtype=float)
    for n in NUMEROS:
        grupo_freq[_dezena_grupo(n)] += freq[n - 1]
    media_grupo = grupo_freq.mean() if grupo_freq.sum() > 0 else 1.0
    deficit_grupo = np.maximum(media_grupo - grupo_freq, 0.0)
    bonus = np.zeros(N_NUMEROS, dtype=float)
    for n in NUMEROS:
        bonus[n - 1] = deficit_grupo[_dezena_grupo(n)]
    return bonus


def compute_bayesian_posterior(freq: np.ndarray, total_concursos: int) -> np.ndarray:
    """Posterior Beta-Binomial por número: prior Beta(1,1), observações =
    (saiu, não saiu) por concurso. Retorna a média posterior (0..1)."""
    if total_concursos == 0:
        return np.full(N_NUMEROS, 1.0 / N_NUMEROS)
    hits = freq
    misses = total_concursos - freq
    alpha = 1.0 + hits
    beta = 1.0 + misses
    return alpha / (alpha + beta)


def _normalizar(vetor: np.ndarray) -> np.ndarray:
    v = np.clip(vetor, 0, None)
    soma = v.sum()
    if soma <= 0:
        return np.full(N_NUMEROS, 1.0 / N_NUMEROS)
    return v / soma


def compute_statistical_weights(
    concursos: list[Concurso], weights: StatWeights | None = None
) -> np.ndarray:
    """Combina atraso + frequência (invertida) + dezena + bayesiano em um
    único vetor de pesos normalizado (soma = 1), um valor por número 1..60."""
    weights = (weights or StatWeights()).normalizado()
    total = len(concursos)

    if total == 0:
        return np.full(N_NUMEROS, 1.0 / N_NUMEROS)

    freq = compute_frequencies(concursos)
    atraso = compute_atraso(concursos)
    dezena_bonus = compute_dezena_bonus(freq)
    posterior = compute_bayesian_posterior(freq, total)

    score_atraso = _normalizar(atraso)
    score_freq = _normalizar(freq.max() - freq)  # quanto menor a freq, maior o score
    score_dezena = _normalizar(dezena_bonus)
    # posterior alto = saiu mais que o esperado; para manter coerência com
    # "menos vezes saiu é mais provável", usamos o inverso do posterior.
    score_bayes = _normalizar(posterior.max() - posterior)

    combinado = (
        weights.atraso * score_atraso
        + weights.frequencia * score_freq
        + weights.dezena * score_dezena
        + weights.bayesiano * score_bayes
    )
    return _normalizar(combinado)
