"""Fills at the best bid or ask, order delay logs, the order-delay scan and probes on several feeds."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from monte_neo.backtest.bar_engine import run_bar_equity
from monte_neo.backtest.model import ExecutionModel
from monte_neo.cli.verify_cmd import main as verify_main
from monte_neo.mcp import tools
from monte_neo.verify import load_order_latency, order_latency_scan, recheck_quotes, verify_quotes
from monte_neo.verify.lookahead import feed_groups, foreign_table, mirror_future
from monte_neo.verify.quotes import Grid, Quotes, load_quotes, synthetic_feeds, synthetic_quotes
from monte_neo.verify.quotes_probes import _leader_may_predict
from monte_neo.verify.report_html import render_html
from monte_neo.verify.touch import TouchMarket, touch_backtest, touch_market
from monte_neo.verify.verdict import model_from_costs

MODEL = model_from_costs(commission_bps=0.2, slippage_bps=0.0)
LEADER = "import numpy as np\ndef signal(df):\n    return np.sign(df['LEAD_SIM_close'].diff(3).fillna(0.0).to_numpy())\n"


def _slow(df: pd.DataFrame) -> np.ndarray:
    return np.sign(df["close"].diff(3).fillna(0.0).to_numpy())


@pytest.fixture(scope="module")
def quotes() -> pd.DataFrame:
    return synthetic_quotes(40_000, rho=0.0, drift=4e-6, regime_steps=3000)


@pytest.mark.parametrize("side_mode", ["long_short", "long_flat"])
@pytest.mark.parametrize(("commission", "slippage"), [(0.0, 0.0), (3.0, 2.0)])
def test_equals_the_bar_engine_when_bid_and_ask_are_the_same(side_mode: str, commission: float, slippage: float) -> None:
    rng = np.random.default_rng(0)
    price = 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, 2000)))
    signal = rng.integers(-1, 2, 2000)
    model = model_from_costs(commission_bps=commission, slippage_bps=slippage, side_mode=side_mode, warmup_bars=10)
    engine = run_bar_equity(price, price, price, price, signal, model=model)["total_return"]
    nxt = np.r_[price[1:], price[-1]]
    got = touch_backtest(TouchMarket(nxt, nxt, price[-1], price[-1]), signal, model)
    assert got["total_return"] == pytest.approx(engine, abs=1e-10)


def test_a_round_trip_pays_the_ask_and_receives_the_bid() -> None:
    model = ExecutionModel(side_mode="long_short", commission_bps=0.0, slippage_bps=0.0, warmup_bars=0)
    bid, ask = np.array([99.0, 109.0, 109.0]), np.array([101.0, 111.0, 111.0])
    long = touch_backtest(TouchMarket(bid, ask, 109.0, 111.0), np.array([1, 0, 0]), model)
    assert long["total_return"] == pytest.approx(109.0 / 101.0 - 1) and long["fills"] == 2 and long["trades"] == 1
    short = touch_backtest(TouchMarket(bid, ask, 109.0, 111.0), np.array([-1, 0, 0]), model)
    assert short["total_return"] == pytest.approx(1 - 111.0 / 99.0)
    held = touch_backtest(TouchMarket(bid, ask, 120.0, 122.0), np.array([1, 1, 1]), model)
    assert held["total_return"] == pytest.approx(120.0 / 101.0 - 1)
    assert touch_backtest(TouchMarket(bid, ask, 1.0, 1.0), np.zeros(3), model)["total_return"] == 0.0


def test_a_ruined_account_stops_trading() -> None:
    model = ExecutionModel(side_mode="long_short", commission_bps=0.0, slippage_bps=0.0, warmup_bars=0)
    px = np.array([100.0, 250.0, 250.0, 500.0])
    got = touch_backtest(TouchMarket(px, px, 500.0, 500.0), np.array([-1, 1, 1, 1]), model)
    assert got["total_return"] == pytest.approx(-1.5)


@pytest.mark.parametrize("signal", [np.array([0.5, 0.0]), np.zeros((2, 2))])
def test_partial_positions_are_refused(signal: np.ndarray) -> None:
    with pytest.raises(ValueError, match="full positions"):
        touch_backtest(TouchMarket(np.ones(2), np.ones(2), 1.0, 1.0), signal, MODEL)


def test_unsupported_costs_are_refused_not_ignored() -> None:
    model = model_from_costs(funding_bps_per_bar=1.0)
    with pytest.raises(ValueError, match="funding"):
        touch_backtest(TouchMarket(np.ones(2), np.ones(2), 1.0, 1.0), np.zeros(2), model)


def test_the_fill_is_the_quote_standing_after_the_delay() -> None:
    q = Quotes(np.array([0, 10, 20, 30]) * 1_000_000, np.zeros(4), np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.5, 2.5, 3.5, 4.5]))
    grid = Grid(0, 10_000_000, 3)  # decisions at 10, 20 and 30 ms
    assert touch_market(q, grid).bid.tolist() == [2.0, 3.0, 4.0]
    assert touch_market(q, grid, 9.0).ask.tolist() == [2.5, 3.5, 4.5]
    assert touch_market(q, grid, np.array([10.0, 0.0, 500.0])).bid.tolist() == [3.0, 3.0, 4.0]


def test_order_latency_log_formats_and_as_of_lookup() -> None:
    log = load_order_latency(pd.DataFrame({"timestamp": ["2025-01-01T00:00:02Z", "2025-01-01T00:00:00Z"], "latency_ms": [80, 50]}))
    base = pd.Timestamp("2025-01-01", tz="UTC").value
    assert log.at(np.array([base - 5, base, base + 1_999_999_999, base + 2_000_000_000])).tolist() == [50, 50, 50, 80]
    sent = load_order_latency(pd.DataFrame({"sent": ["2025-01-01T00:00:00Z"], "filled": ["2025-01-01T00:00:00.064Z"]}))
    assert sent.latency_ms.tolist() == pytest.approx([64.0]) and load_order_latency(sent) is sent


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ({"timestamp": ["2025-01-01"]}, "needs timestamp"),
        ({"timestamp": ["2025-01-01"], "latency_ms": [-1]}, "negative"),
        ({"timestamp": ["2025-01-01", "x"], "latency_ms": [1, 2]}, "do not parse"),
        ({"timestamp": ["x"], "latency_ms": ["y"]}, "no usable row"),
    ],
)
def test_broken_order_latency_logs_are_errors(table: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        load_order_latency(pd.DataFrame(table))


def test_a_constant_log_equals_the_constant(quotes: pd.DataFrame) -> None:
    log = pd.DataFrame({"timestamp": ["2025-10-02"], "latency_ms": [40.0]})
    kw = {"signal_fn": _slow, "bar_ms": 500.0, "model": MODEL, "samples": 2, "probes": False, "fill_price": "touch"}
    a, b = verify_quotes(quotes, order_latency_log=log, **kw), verify_quotes(quotes, order_latency_ms=40.0, **kw)
    assert a["metrics"]["return_arrival_clock"] == b["metrics"]["return_arrival_clock"]
    assert a["certificate_id"] != b["certificate_id"] and a["latency"]["order_log"]["samples"] == 1
    assert any("replayed from a log" in x for x in a["assumptions"]) and any("best ask" in x for x in a["assumptions"])


def test_option_errors(quotes: pd.DataFrame) -> None:
    kw = {"signal_fn": _slow, "bar_ms": 500.0, "model": MODEL, "samples": 2, "probes": False}
    with pytest.raises(ValueError, match="fill_price"):
        verify_quotes(quotes, fill_price="best", **kw)
    with pytest.raises(ValueError, match="touch"):
        verify_quotes(quotes, order_latency_log=pd.DataFrame({"timestamp": ["2025-10-02"], "latency_ms": [1.0]}), **kw)
    table = load_quotes(quotes)
    with pytest.raises(ValueError, match="fill_price"):
        order_latency_scan(table, _slow, MODEL, bar_ms=500.0, fill_price="best")
    log = load_order_latency(pd.DataFrame({"timestamp": ["2025-10-02"], "latency_ms": [1.0]}))
    with pytest.raises(ValueError, match="touch"):
        order_latency_scan(table, _slow, MODEL, bar_ms=500.0, order_log=log)


def test_order_scan_moves_only_the_fills(quotes: pd.DataFrame) -> None:
    table = load_quotes(quotes)
    scan = order_latency_scan(table, _slow, MODEL, bar_ms=500.0, fill_price="touch", extra_ms=(0.0, 100.0))
    later = order_latency_scan(table, _slow, MODEL, bar_ms=500.0, fill_price="touch", extra_ms=(0.0,), order_latency_ms=100.0)
    assert scan["return_by_extra_ms"]["100"] == pytest.approx(later["return_by_extra_ms"]["0"], abs=5e-4)
    assert scan["slow_day_ms"] == scan["p95_latency_ms"] and later["slow_day_ms"] == 100.0


def test_command_line_recheck_report_and_tool(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Two feeds with upper-case names and the probes on: this crashed up to v0.60.1."""
    synthetic_feeds(6_000).to_csv(tmp_path / "both.csv", index=False)
    (tmp_path / "s.py").write_text(LEADER)
    pd.DataFrame({"timestamp": ["2025-10-02T00:00:00Z", "2025-10-02T00:00:30Z"], "latency_ms": [5.0, 15.0]}).to_csv(tmp_path / "log.csv", index=False)
    base = ["--quotes", str(tmp_path / "both.csv"), "--strategy", str(tmp_path / "s.py")]
    run = [*base, "--symbol", "LAG@SIM", "--feeds", "LEAD@SIM", "--bar-ms", "10", "--commission-bps", "0", "--slippage-bps", "0",
           "--latency-samples", "2", "--fill-price", "touch", "--order-latency-log", str(tmp_path / "log.csv"), "--out", str(tmp_path / "c.json")]
    assert verify_main(run) in (0, 1, 2)
    cert = json.loads((tmp_path / "c.json").read_text())
    assert cert["reproducibility"]["settings"]["fill_price"] == "touch"
    capsys.readouterr()
    assert verify_main([*base, "--recheck", str(tmp_path / "c.json"), "--order-latency-log", str(tmp_path / "log.csv")]) == 0
    assert json.loads(capsys.readouterr().out)["inputs_match"]["order_latency_log_sha256"]
    with pytest.raises(ValueError, match="same file"):
        recheck_quotes(cert, tmp_path / "both.csv", strategy=tmp_path / "s.py")
    assert "extra order delay" in render_html(cert)
    out = tools.verify_quotes(
        str(tmp_path / "both.csv"), str(tmp_path / "s.py"), bar_ms=10.0, commission_bps=0.0, latency_samples=2, symbol="LAG@SIM",
        feeds=["LEAD@SIM"], fill_price="touch", order_latency_log_path=str(tmp_path / "log.csv"),
    )
    assert out["certificate_id"] == cert["certificate_id"]


def test_probes_change_the_prices_of_every_feed() -> None:
    rng = np.random.default_rng(1)
    px = 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, (50, 2)), axis=0))
    cols = {k: px[:, 0] for k in ("open", "high", "low", "close")} | {f"BTC_{k}": px[:, 1] for k in ("open", "high", "low", "close")}
    df = pd.DataFrame(cols | {"half_close": px[:, 0]})
    assert feed_groups(df) == [["BTC_open", "BTC_high", "BTC_low", "BTC_close"]]
    foreign, mirrored = foreign_table(df), mirror_future(df, 20)
    assert not np.allclose(foreign["BTC_close"], df["BTC_close"]) and np.allclose(foreign["half_close"], df["half_close"])
    assert np.allclose(mirrored["BTC_close"][:21], df["BTC_close"][:21]) and not np.allclose(mirrored["BTC_close"][21:], df["BTC_close"][21:])


def test_a_leading_feed_may_predict() -> None:
    row = {"id": "implausible_accuracy", "status": "fail", "summary": "hit rate 90%"}
    assert _leader_may_predict(row)["status"] == "warn" and "leading feed" in _leader_may_predict(row)["summary"]
    assert _leader_may_predict({**row, "id": "lookahead_truncation"})["status"] == "fail"
