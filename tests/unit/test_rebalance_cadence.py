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


def _drifting(n: int = 2000) -> dict[str, np.ndarray]:
    close = 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0.0006, 0.01, n)))
    open_ = np.concatenate([[close[0]], close[:-1]])
    return {"open": open_, "high": np.maximum(open_, close), "low": np.minimum(open_, close), "close": close}


def test_every_offset_of_a_monthly_rule_is_run_and_the_worst_is_the_true_one() -> None:
    ohlc = _drifting()
    pos = np.where(np.arange(2000) // 21 % 2 == 0, 1.0, 0.5)
    row = rebalance_phase_row(ohlc, pos, ExecutionModel())
    truth = [float(total_return(ohlc, delay_signals(pos, p), ExecutionModel())) for p in range(21)]
    assert row["details"]["k"] == 21 and row["details"]["sampled"] is False
    assert row["details"]["worst_return"] == pytest.approx(min(truth)) and row["details"]["best_return"] == pytest.approx(max(truth))
    sample = {int(round(x)) for x in np.linspace(0, 20, 12)}
    assert int(np.argmin(truth)) not in sample  # twelve evenly spaced offsets would have missed the worst one
    assert "all 21 rebalance offsets" in row["summary"]


@pytest.mark.parametrize(("k", "tried", "text"), [(63, 63, "all 63 rebalance offsets"), (64, 12, "12 of 64 rebalance offsets")])
def test_a_long_cadence_is_sampled_and_the_summary_says_so(k: int, tried: int, text: str) -> None:
    row = rebalance_phase_row(_drifting(), np.where(np.arange(2000) // k % 2 == 0, 1.0, 0.5), ExecutionModel(), k)
    assert len(row["details"]["phases"]) == tried and row["details"]["sampled"] is (tried < k)
    assert text in row["summary"]
