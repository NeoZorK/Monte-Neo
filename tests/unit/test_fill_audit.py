"""Fill audit: input errors, options, the command line and the MCP tool (the traps live in tests/traps/test_fill_traps.py)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from monte_neo.cli.verify_cmd import main as verify_main
from monte_neo.mcp import tools
from monte_neo.verify import audit_fills
from monte_neo.verify.fill_audit import load_fills
from monte_neo.verify.fill_demo import bounce_bars, reversal_fills


def _bars(n: int = 6) -> pd.DataFrame:
    base = np.arange(n, dtype=float) + 100.0
    return pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=n, freq="h", tz="UTC"), "open": base, "high": base + 1, "low": base - 1, "close": base + 0.5})


def _fills(**extra: list) -> pd.DataFrame:
    return pd.DataFrame({"timestamp": ["2025-01-01T01:00:00Z", "2025-01-01T03:10:00Z"], "price": [101.2, 102.9], "quantity": [1.0, -1.0]} | extra)


def _row(report: dict, check_id: str) -> dict:
    return next(c for c in report["checks"] if c["id"] == check_id)


def test_profit_is_the_cash_of_the_fills_and_reprices_at_the_bar_open() -> None:
    report = audit_fills(_bars(), _fills(fee=[0.1, -0.1]))
    m = report["metrics"]
    assert m["reported_profit"] == pytest.approx(102.9 - 101.2 - 0.2) and m["reachable_profit"] == pytest.approx(103 - 101 - 0.2)
    assert _row(report, "fill_repricing")["status"] == "pass" and _row(report, "fill_volume")["status"] == "skip"
    assert report["verdict"] == "NEEDS_MORE_EVIDENCE"  # no volume: the size was not checked


def test_an_open_position_is_marked_at_the_last_close() -> None:
    one = _fills().iloc[:1]
    assert audit_fills(_bars(), one)["metrics"]["reported_profit"] == pytest.approx(105.5 - 101.2)


def test_declared_close_reprices_at_the_next_open() -> None:
    fills = _fills().assign(price=[101.5, 103.5])
    auto, declared = audit_fills(_bars(), fills), audit_fills(_bars(), fills, fill_at="open")
    assert _row(auto, "fill_signal_close")["status"] == "warn" and auto["metrics"]["reachable_profit"] == pytest.approx(104 - 102)
    assert _row(declared, "fill_signal_close")["status"] == "pass" and declared["metrics"]["reachable_profit"] == pytest.approx(103 - 101)
    assert auto["certificate_id"] != declared["certificate_id"]


def test_side_column_aliases_and_order() -> None:
    table = pd.DataFrame({"Time": ["2025-01-01T03:00:00Z", "2025-01-01T01:00:00Z"], "fill_price": [3, 1], "qty": [2, 2], "side": ["Sell", "BUY"]})
    got = load_fills(table)
    assert got["quantity"].tolist() == [2.0, -2.0] and got["price"].tolist() == [1.0, 3.0] and got["fee"].tolist() == [0.0, 0.0]


@pytest.mark.parametrize(
    ("fills", "message"),
    [
        (pd.DataFrame({"timestamp": [], "price": [], "quantity": []}), "no fills"),
        (_fills().drop(columns="price"), "missing"),
        (_fills(side=["buy", "hold"]), "side"),
        (_fills(symbol=["A", "B"]), "2 symbols"),
        (_fills().assign(price=[0.0, 1.0]), "do not parse"),
        (_fills().assign(timestamp=["2024-01-01", "2025-01-01"]), "outside the bars"),
        (_fills().assign(timestamp=["2025-01-01", "2026-01-01"]), "outside the bars"),
    ],
)
def test_broken_fills_are_errors(fills: pd.DataFrame, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        audit_fills(_bars(), fills)


@pytest.mark.parametrize(
    ("bars", "message"),
    [
        (_bars().drop(columns="timestamp"), "timestamp column"),
        (_bars().assign(symbol=list("AABBCC")), "several symbols"),
        (_bars().assign(timestamp=range(6)), "not numbers"),
        (_bars().iloc[::-1], "oldest first"),
        (_bars().assign(close=[1, 2, 3, 4, 5, None]), "missing prices"),
    ],
)
def test_broken_bars_are_errors(bars: pd.DataFrame, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        audit_fills(bars, _fills())
    with pytest.raises(ValueError, match="fill_at"):
        audit_fills(_bars(), _fills(), fill_at="never")


def test_resting_limits_that_make_the_profit_warn_and_say_why() -> None:
    bars = bounce_bars(800)
    o, lo, h = (bars[k].to_numpy() for k in ("open", "low", "high"))
    at = np.arange(1, 799)
    side = np.where(at % 2, 1.0, -1.0)
    price = np.where(side > 0, lo[at] + 0.1 * (h[at] - lo[at]), h[at] - 0.1 * (h[at] - lo[at]))
    fills = pd.DataFrame({"timestamp": bars["timestamp"].to_numpy()[at], "price": price, "quantity": side, "fee": 1e-4 * o[at]})
    row = _row(audit_fills(bars, fills), "fill_repricing")
    assert row["status"] == "warn" and "resting limit" in row["summary"]


def test_command_line_and_tool(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bars = bounce_bars(500)
    bars.to_csv(tmp_path / "bars.csv", index=False)
    reversal_fills(bars, "best_price").to_csv(tmp_path / "fills.csv", index=False)
    out = tmp_path / "c.json"
    assert verify_main(["--ohlcv", str(tmp_path / "bars.csv"), "--fills", str(tmp_path / "fills.csv"), "--out", str(out), "--html", str(tmp_path / "r.html")]) == 2
    cert = json.loads(out.read_text())
    assert cert["verdict"] == "REJECT" and cert["next_actions"] and (tmp_path / "r.html").stat().st_size > 1000
    tool = tools.audit_fills(str(tmp_path / "fills.csv"), str(tmp_path / "bars.csv"))
    assert tool["certificate_id"] == cert["certificate_id"]
    assert verify_main(["--fills", str(tmp_path / "fills.csv")]) == 3
    assert verify_main(["--ohlcv", str(tmp_path / "bars.csv"), "--fills", str(tmp_path / "none.csv")]) == 3
    capsys.readouterr()
    assert verify_main(["--demo-fills"]) == 0
    text = capsys.readouterr().out
    assert "REJECT" in text and "next open" in text


def test_an_unknown_booking_is_an_error() -> None:
    with pytest.raises(ValueError, match="booking"):
        reversal_fills(bounce_bars(50), "magic")
