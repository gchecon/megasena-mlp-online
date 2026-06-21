"""Testes para megasena/generator.py."""
from __future__ import annotations

import numpy as np
import pytest

from megasena.generator import (
    blend_weights,
    format_bets_as_text,
    format_bets_with_stats,
    generate_bets,
    generate_single_bet,
    uniform_weights,
)
from megasena.statistics_engine import N_NUMEROS

_RNG = np.random.default_rng(42)


def _biased_weights() -> np.ndarray:
    """Peso concentrado nos primeiros 10 números (para teste de bias)."""
    w = np.zeros(N_NUMEROS)
    w[:10] = 1.0
    return w / w.sum()


# ---------------------------------------------------------------------------
# uniform_weights
# ---------------------------------------------------------------------------

def test_uniform_weights_shape_and_sum():
    u = uniform_weights()
    assert u.shape == (N_NUMEROS,)
    assert abs(u.sum() - 1.0) < 1e-9
    assert np.allclose(u, u[0])


# ---------------------------------------------------------------------------
# blend_weights
# ---------------------------------------------------------------------------

def test_blend_zero_dial_returns_stat_weights():
    sw = _biased_weights()
    assert np.allclose(blend_weights(sw, 0.0), sw)


def test_blend_one_dial_returns_uniform():
    sw = _biased_weights()
    assert np.allclose(blend_weights(sw, 1.0), uniform_weights())


def test_blend_half_dial_is_midpoint():
    sw = _biased_weights()
    expected = 0.5 * sw + 0.5 * uniform_weights()
    expected /= expected.sum()
    assert np.allclose(blend_weights(sw, 0.5), expected)


def test_blend_always_sums_to_one():
    sw = _biased_weights()
    for dial in [0.0, 0.25, 0.5, 0.75, 1.0]:
        assert abs(blend_weights(sw, dial).sum() - 1.0) < 1e-9


def test_blend_clamps_dial_outside_range():
    sw = _biased_weights()
    assert np.allclose(blend_weights(sw, -1.0), blend_weights(sw, 0.0))
    assert np.allclose(blend_weights(sw, 2.0), blend_weights(sw, 1.0))


# ---------------------------------------------------------------------------
# generate_single_bet
# ---------------------------------------------------------------------------

def test_generate_single_bet_returns_six_numbers():
    bet = generate_single_bet(uniform_weights(), np.random.default_rng(0))
    assert len(bet) == 6


def test_generate_single_bet_numbers_in_range():
    bet = generate_single_bet(uniform_weights(), np.random.default_rng(1))
    assert all(1 <= n <= 60 for n in bet)


def test_generate_single_bet_is_sorted():
    bet = generate_single_bet(uniform_weights(), np.random.default_rng(2))
    assert bet == sorted(bet)


def test_generate_single_bet_no_duplicates():
    bet = generate_single_bet(uniform_weights(), np.random.default_rng(3))
    assert len(set(bet)) == 6


# ---------------------------------------------------------------------------
# generate_bets
# ---------------------------------------------------------------------------

def test_generate_bets_returns_requested_count():
    bets = generate_bets(10, uniform_weights(), 0.0, rng=np.random.default_rng(0))
    assert len(bets) == 10


def test_generate_bets_each_bet_has_six_numbers():
    bets = generate_bets(5, uniform_weights(), 0.5, rng=np.random.default_rng(0))
    assert all(len(b) == 6 for b in bets)


def test_generate_bets_no_duplicate_bets():
    bets = generate_bets(5, uniform_weights(), 0.0, rng=np.random.default_rng(7))
    tuples = [tuple(b) for b in bets]
    assert len(tuples) == len(set(tuples))


def test_generate_bets_numbers_in_range():
    bets = generate_bets(20, uniform_weights(), 0.3, rng=np.random.default_rng(0))
    assert all(1 <= n <= 60 for bet in bets for n in bet)


# ---------------------------------------------------------------------------
# format_bets_as_text
# ---------------------------------------------------------------------------

def test_format_bets_as_text_has_header():
    text = format_bets_as_text([[1, 2, 3, 4, 5, 6]])
    assert "Mega-Sena" in text


def test_format_bets_as_text_jogo_lines():
    text = format_bets_as_text([[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]])
    assert "Jogo 01" in text
    assert "Jogo 02" in text
    assert "01 - 02 - 03 - 04 - 05 - 06" in text


# ---------------------------------------------------------------------------
# format_bets_with_stats
# ---------------------------------------------------------------------------

def test_format_bets_with_stats_has_freq_atraso_headers():
    freq = np.zeros(N_NUMEROS)
    atraso = np.zeros(N_NUMEROS)
    text = format_bets_with_stats([[1, 2, 3, 4, 5, 6]], freq, atraso, 100)
    assert "Freq" in text
    assert "Atraso" in text


def test_format_bets_with_stats_shows_concurso_count():
    freq = np.zeros(N_NUMEROS)
    atraso = np.zeros(N_NUMEROS)
    text = format_bets_with_stats([[1, 2, 3, 4, 5, 6]], freq, atraso, 2345)
    assert "2345" in text


def test_format_bets_with_stats_shows_correct_values():
    freq = np.zeros(N_NUMEROS)
    freq[0] = 42       # número 1 → índice 0
    atraso = np.zeros(N_NUMEROS)
    atraso[0] = 7
    text = format_bets_with_stats([[1, 2, 3, 4, 5, 6]], freq, atraso, 50)
    assert "42" in text
    assert "7" in text