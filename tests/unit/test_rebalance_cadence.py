"""The rebalance-day check finds the cadence of a rule that looks at the market every k bars but often keeps its position."""

from __future__ import annotations

import numpy as np
import pytest

from monte_neo.backtest.model import ExecutionModel
from monte_neo.verify.costs import delay_signals
from monte_neo.verify.engine import total_return
from monte_neo.verify.rebalance_phase import detect_cadence, rebalance_phase_row


def _weekly_rule(n: int = 3000, k: int = 7, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Close above the middle of the 55-bar range, looked at every ``k`` bars."""
    close = 100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0.001, 0.03, n)))
    pos = np.zeros(n)
    for t in range(55, n):
        window = close[t - 55 : t]
        pos[t] = pos[t - 1] if t % k else float(close[t] > (window.max() + window.min()) / 2)
    return close, pos


@pytest.mark.parametrize("k", [5, 7, 21])
def test_sparse_cadence_is_found(k: int) -> None:
    assert detect_cadence(_weekly_rule(6000, k)[1]) == k


def test_weekly_rule_that_keeps_its_position_is_not_skipped() -> None:
    close, pos = _weekly_rule()
    row = rebalance_phase_row({c: close for c in ("open", "high", "low", "close")}, pos, ExecutionModel())
    assert row["details"]["k"] == 7 and len(row["details"]["phases"]) == 7


def test_a_few_changes_off_schedule_do_not_hide_the_cadence() -> None:
    pos = _weekly_rule(6000)[1].copy()
    pos[3003:] = 1.0 - pos[3003:]
    assert detect_cadence(pos) == 7


def test_irregular_and_every_bar_trading_have_no_cadence() -> None:
    for seed in range(200):
        rng = np.random.default_rng(seed)
        n = int(rng.integers(300, 3000))
        assert detect_cadence((np.cumsum(rng.random(n) < rng.uniform(0.02, 0.4)) % 2).astype(float)) is None
    assert detect_cadence(np.arange(500, dtype=float)) is None


def test_thousands_of_changes_do_not_overflow() -> None:
    flips = np.random.default_rng(1).random(10_000) < 0.4  # looked at every 6 bars, about 4,000 changes
    assert detect_cadence(np.repeat(np.cumsum(flips) % 2, 6).astype(float)) == 6


def test_summary_names_the_worst_and_best_offset_and_they_can_be_repeated() -> None:
    close, pos = _weekly_rule(seed=1)  # a path on which the rule earns money
    ohlc = {c: close for c in ("open", "high", "low", "close")}
    row = rebalance_phase_row(ohlc, pos, ExecutionModel())
    phases = row["details"]["phases"]
    worst, best = min(phases, key=phases.__getitem__), max(phases, key=phases.__getitem__)
    assert f"(offset {worst})" in row["summary"] and f"(offset {best})" in row["summary"]
    again = total_return(ohlc, delay_signals(pos, int(worst)), ExecutionModel())
    assert again == pytest.approx(row["details"]["worst_return"])
