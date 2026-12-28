"""Execution-price traps and honest controls.

Look-ahead traps cheat on *when* a strategy knew something; these cheat on the *price* it traded at. The rule and the bars are the
same in every case, only the booking of the fills changes, so nothing but the price can be the reason for the verdict.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest

from monte_neo.verify.fill_audit import audit_fills
from monte_neo.verify.fill_demo import bounce_bars, reversal_fills
from monte_neo.verify.quotes import synthetic_feeds, synthetic_quotes
from monte_neo.verify.quotes_verdict import verify_quotes
from monte_neo.verify.verdict import model_from_costs

SEEDS = (11, 12, 13)
EDGE = 8e-4  # a slow trend an honest rule can earn on

# (booking, the check that must fail or warn, its status, verdict)
TRAPS = [
    ("signal_close", "fill_repricing", "fail", "REJECT"),
    ("best_price", "fill_best_price", "fail", "REJECT"),
    ("gap_stop", "fill_in_bar_range", "fail", "REJECT"),
    ("oversize", "fill_volume", "fail", "REJECT"),
    ("free_fills", "fill_costs", "warn", "PASS_WITH_WARNINGS"),
]
HONEST = ("next_open", "vwap", "limit_through")


def _status(report: dict[str, Any]) -> dict[str, str]:
    return {c["id"]: c["status"] for c in report["checks"]}


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize(("booking", "check_id", "status", "verdict"), TRAPS, ids=[t[0] for t in TRAPS])
def test_execution_price_trap_is_caught(booking: str, check_id: str, status: str, verdict: str, seed: int) -> None:
    bars = bounce_bars(seed=seed)
    report = audit_fills(bars, reversal_fills(bars, booking))
    assert _status(report)[check_id] == status
    assert report["verdict"] == verdict


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("booking", HONEST)
def test_honest_booking_passes(booking: str, seed: int) -> None:
    bars = bounce_bars(seed=seed, edge=EDGE)
    report = audit_fills(bars, reversal_fills(bars, booking, trend=True))
    assert report["verdict"] == "PASS", _status(report)


@pytest.mark.parametrize("seed", SEEDS)
def test_a_real_slow_edge_booked_at_the_close_is_warned_not_rejected(seed: int) -> None:
    bars = bounce_bars(seed=seed, edge=EDGE)
    report = audit_fills(bars, reversal_fills(bars, "signal_close", trend=True))
    assert _status(report)["fill_repricing"] == "pass" and report["verdict"] == "PASS_WITH_WARNINGS"


def react(df: pd.DataFrame) -> np.ndarray:
    return np.sign(df["close"].diff().fillna(0.0).to_numpy())


def slow_trend(df: pd.DataFrame) -> np.ndarray:
    return np.sign(df["close"].diff(3).fillna(0.0).to_numpy())


def _wide(quotes: pd.DataFrame, half_spread: float) -> pd.DataFrame:
    mid = (quotes["bid"] + quotes["ask"]) / 2
    return quotes.assign(bid=mid * (1 - half_spread), ask=mid * (1 + half_spread))


def test_trap_the_profit_is_the_mid_price() -> None:
    """Earns when both sides trade at the mid, loses when a buy pays the ask and a sell gets the bid."""
    quotes = _wide(synthetic_quotes(30_000, rho=0.5), 2e-4)
    kw: dict[str, Any] = {"signal_fn": react, "bar_ms": 50.0, "model": model_from_costs(commission_bps=0.2, slippage_bps=0.0), "samples": 2, "probes": False}
    mid, touch = verify_quotes(quotes, **kw), verify_quotes(quotes, fill_price="touch", **kw)
    assert mid["metrics"]["return_arrival_clock"] > 0 and _status(mid)["spread_cost"] == "warn"
    assert touch["verdict"] == "REJECT" and _status(touch)["net_profitability"] == "fail"


@pytest.mark.parametrize("seed", [1, 2])
def test_honest_slow_strategy_passes_at_the_touch(seed: int) -> None:
    quotes = synthetic_quotes(100_000, seed=seed, rho=0.0, drift=4e-6, regime_steps=3000)
    model = model_from_costs(commission_bps=0.2, slippage_bps=0.0)
    report = verify_quotes(quotes, signal_fn=slow_trend, bar_ms=1000.0, model=model, samples=4, order_latency_ms=50.0, fill_price="touch")
    assert report["verdict"] == "PASS", _status(report)


def follow_the_leader(df: pd.DataFrame) -> np.ndarray:
    """After a sharp move of the leader hold its direction for 25 bars."""
    move = df["LEAD_SIM_close"].pct_change(2).fillna(0.0).to_numpy()
    return pd.Series(np.where(np.abs(move) > 6e-4, np.sign(move), np.nan)).ffill(limit=25).fillna(0.0).to_numpy()


@pytest.mark.parametrize(("delay_ms", "verdict"), [(50.0, "PASS_WITH_WARNINGS"), (80.0, "REJECT")])
def test_trap_a_cross_venue_edge_that_dies_between_50_and_80_ms(delay_ms: float, verdict: str) -> None:
    """Signal on one venue, fill at the best bid or ask of the other: 30 ms more order delay turns the result red."""
    quotes = _wide(synthetic_feeds(20_000, lead_ms=70.0), 1e-4)
    report = verify_quotes(
        quotes, signal_fn=follow_the_leader, symbol="LAG@SIM", feeds=["LEAD@SIM"], bar_ms=10.0, samples=2,
        model=model_from_costs(commission_bps=1.0, slippage_bps=0.0), order_latency_ms=delay_ms, fill_price="touch",
    )
    status = _status(report)
    assert report["verdict"] == verdict, status
    assert status["order_latency_tolerance"] == ("warn" if delay_ms == 50.0 else "skip")
    assert status["data_independence"] == "pass" and status["lookahead_truncation"] == "pass"
