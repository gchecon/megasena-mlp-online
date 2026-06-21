"""Testes para megasena/statistics_engine.py."""
from __future__ import annotations

import numpy as np
import pytest

from megasena.database import Concurso
from megasena.statistics_engine import (
    N_NUMEROS,
    StatWeights,
    compute_atraso,
    compute_bayesian_posterior,
    compute_dezena_bonus,
    compute_frequencies,
    compute_statistical_weights,
)


def _c(n: int, *dezenas: int) -> Concurso:
    return Concurso(n, "2024-01-01", tuple(dezenas))


# ---------------------------------------------------------------------------
# StatWeights.normalizado
# ---------------------------------------------------------------------------

def test_stat_weights_normalizado_sums_to_one():
    sw = StatWeights(atraso=1, frequencia=2, dezena=3, bayesiano=4)
    n = sw.normalizado()
    assert abs(n.atraso + n.frequencia + n.dezena + n.bayesiano - 1.0) < 1e-9


def test_stat_weights_normalizado_proportions():
    sw = StatWeights(atraso=1, frequencia=1, dezena=0, bayesiano=0)
    n = sw.normalizado()
    assert abs(n.atraso - 0.5) < 1e-9
    assert abs(n.frequencia - 0.5) < 1e-9
    assert n.dezena == 0.0


def test_stat_weights_all_zero_falls_back_to_uniform():
    sw = StatWeights(0, 0, 0, 0)
    n = sw.normalizado()
    assert n.atraso == pytest.approx(0.25)
    assert n.frequencia == pytest.approx(0.25)


# ---------------------------------------------------------------------------
# compute_frequencies
# ---------------------------------------------------------------------------

def test_compute_frequencies_empty_returns_zeros():
    freq = compute_frequencies([])
    assert freq.shape == (N_NUMEROS,)
    assert freq.sum() == 0.0


def test_compute_frequencies_counts_correctly():
    concursos = [
        _c(1, 1, 2, 3, 4, 5, 6),
        _c(2, 1, 7, 8, 9, 10, 11),
    ]
    freq = compute_frequencies(concursos)
    assert freq[0] == 2    # número 1 apareceu 2×
    assert freq[1] == 1    # número 2 apareceu 1×
    assert freq[6] == 1    # número 7 apareceu 1×
    assert freq[59] == 0   # número 60 nunca apareceu


def test_compute_frequencies_total_is_six_per_concurso():
    concursos = [_c(i, 1, 2, 3, 4, 5, 6) for i in range(1, 6)]
    freq = compute_frequencies(concursos)
    assert freq.sum() == 6 * 5


# ---------------------------------------------------------------------------
# compute_atraso
# ---------------------------------------------------------------------------

def test_compute_atraso_last_drawn_is_zero():
    """Número sorteado no último concurso tem atraso 0."""
    concursos = [_c(1, 1, 2, 3, 4, 5, 6), _c(2, 7, 8, 9, 10, 11, 12)]
    atraso = compute_atraso(concursos)
    assert atraso[6] == 0   # 7 saiu no concurso 2 (último)
    assert atraso[0] == 1   # 1 saiu no concurso 1 (penúltimo)


def test_compute_atraso_never_drawn_equals_total():
    """Número que nunca saiu tem atraso igual ao total de concursos."""
    concursos = [_c(1, 1, 2, 3, 4, 5, 6), _c(2, 1, 2, 3, 4, 5, 6)]
    atraso = compute_atraso(concursos)
    assert atraso[59] == 2   # número 60 nunca apareceu, total=2


def test_compute_atraso_shape():
    atraso = compute_atraso([_c(1, 1, 2, 3, 4, 5, 6)])
    assert atraso.shape == (N_NUMEROS,)
    assert (atraso >= 0).all()


# ---------------------------------------------------------------------------
# compute_dezena_bonus
# ---------------------------------------------------------------------------

def test_compute_dezena_bonus_uniform_freq_yields_zero_bonus():
    """Se todos os grupos têm a mesma frequência, o bônus é zero."""
    # 6 números por grupo, 6 grupos: basta ter freq=1 em cada grupo
    freq = np.zeros(N_NUMEROS)
    for g in range(6):
        freq[g * 10] = 6   # mesmo total por grupo
    bonus = compute_dezena_bonus(freq)
    assert (bonus == 0).all()


def test_compute_dezena_bonus_underrepresented_group_gets_bonus():
    freq = np.ones(N_NUMEROS) * 10
    freq[:10] = 0   # grupo 1-10 completamente ausente
    bonus = compute_dezena_bonus(freq)
    assert bonus[:10].sum() > 0
    assert bonus[10:].sum() == 0


# ---------------------------------------------------------------------------
# compute_bayesian_posterior
# ---------------------------------------------------------------------------

def test_compute_bayesian_posterior_shape_and_range():
    freq = np.zeros(N_NUMEROS)
    post = compute_bayesian_posterior(freq, 100)
    assert post.shape == (N_NUMEROS,)
    assert (post > 0).all()
    assert (post < 1).all()


def test_compute_bayesian_posterior_zero_concursos_is_uniform():
    freq = np.zeros(N_NUMEROS)
    post = compute_bayesian_posterior(freq, 0)
    assert np.allclose(post, 1.0 / N_NUMEROS)


def test_compute_bayesian_posterior_higher_freq_higher_posterior():
    freq = np.zeros(N_NUMEROS)
    freq[0] = 50   # número 1 saiu muito
    freq[1] = 5    # número 2 saiu pouco
    post = compute_bayesian_posterior(freq, 100)
    assert post[0] > post[1]


# ---------------------------------------------------------------------------
# compute_statistical_weights
# ---------------------------------------------------------------------------

def test_compute_statistical_weights_empty_is_uniform():
    w = compute_statistical_weights([])
    assert abs(w.sum() - 1.0) < 1e-9
    assert np.allclose(w, w[0])


def test_compute_statistical_weights_sums_to_one():
    concursos = [_c(i, 1, 2, 3, 4, 5, 6) for i in range(1, 20)]
    w = compute_statistical_weights(concursos)
    assert abs(w.sum() - 1.0) < 1e-9


def test_compute_statistical_weights_all_nonnegative():
    concursos = [_c(i, i % 60 + 1, (i + 1) % 60 + 1, (i + 2) % 60 + 1,
                    (i + 3) % 60 + 1, (i + 4) % 60 + 1, (i + 5) % 60 + 1)
                 for i in range(30)]
    w = compute_statistical_weights(concursos)
    assert (w >= 0).all()


def test_compute_statistical_weights_respects_custom_stat_weights():
    """Com peso 100% em atraso, números com maior atraso devem ter maior peso."""
    concursos = [_c(1, 1, 2, 3, 4, 5, 6), _c(2, 1, 2, 3, 4, 5, 7)]
    sw = StatWeights(atraso=1, frequencia=0, dezena=0, bayesiano=0)
    w = compute_statistical_weights(concursos, weights=sw)
    # número 6 (idx 5) saiu só no concurso 1, atraso=1; 7 (idx 6) saiu no 2, atraso=0
    assert w[5] > w[6]