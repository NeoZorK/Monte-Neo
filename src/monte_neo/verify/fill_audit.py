"""Could these fills have happened, and what is left of the profit at a price you could get?

Look-ahead is about *when* a strategy knew something. This audit is about the *price* it says it traded at. It takes the
fills a backtest (or a person) reports and the bars they happened on, and asks:

* ``fill_in_bar_range``: is the price inside the bar at all? (a stop "filled" at its level through a gap is not)
* ``fill_best_price``: how many buys sit exactly on the bar's low and sells on its high?
* ``fill_signal_close``: are the fills at the close of the bar that produced the signal?
* ``fill_repricing``: the same trades at the next open a market order could get: how much of the profit stays?
* ``fill_costs``: is there any spread, slippage or fee in the fills?
* ``fill_volume``: did the bar trade enough for the order?

A bar does not say in which order its prices traded, so a resting limit order cannot be proved from bars: such fills give a
warning, never a pass. Quotes (:func:`monte_neo.verify.verify_quotes` with ``fill_price="touch"``) answer more.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from monte_neo._version import __version__
from monte_neo.verify.checks import check
from monte_neo.verify.ingest import _read_table, load_ohlcv
from monte_neo.verify.schema import DISCLAIMER, VERDICT_SCHEMA_ID, aggregate_verdict, to_jsonable

FILL_AT = ("auto", "open", "close")
REL_TOL = 1e-6  # prices closer than this are the same price
RANGE_FAIL_SHARE = 0.01  # share of impossible prices that is no longer a data-vendor difference
BEST_WARN, BEST_FAIL = 0.25, 0.50  # share of fills on the bar's best price
SAME_CLOSE_SHARE = 0.50
FREE_SHARE = 0.95  # share of fills exactly on a bar price with no fee
KEEP_MIN = 0.5  # share of the reported profit that must stay at reachable prices
VOLUME_WARN, VOLUME_FAIL = 0.10, 1.0
MIN_FILLS = 10

SCOPE_NOTE = (
    "The fills against the bars they are stamped on, for one instrument. Bars do not show the order of prices inside them, the spread, the "
    "queue or the depth: resting limit orders cannot be proved here. Whether the signal itself looks ahead is a separate check (verify --strategy)."
)
ACTIONS = {
    "fill_in_bar_range": "Fill only at prices the bar traded: a stop or limit that the market jumped over fills at the open after the gap, not at its level.",
    "fill_best_price": "Nobody buys the low and sells the high of every bar: use market orders at the next open, or require the price to trade through a limit before it fills.",
    "fill_signal_close": "The close is known only when the bar is over: fill at the next open, or decide before the close and send a market-on-close order (then say so).",
    "fill_repricing": "The profit is in the fill price, not in the signal: re-run the backtest with fills at the next open plus spread and fees.",
    "fill_costs": "Add at least the half-spread, slippage and the exchange fee to every fill, then re-run.",
    "fill_volume": "Cut the order or spread it over more bars: the order must be a small part of what the bar traded.",
}


def load_fills(source: pd.DataFrame | str | Path) -> pd.DataFrame:
    """Fills with ``timestamp``, ``price``, signed ``quantity`` and ``fee`` (0 when absent), oldest first.

    ``quantity`` is signed (buys positive), or positive with a ``side`` column (buy / sell).
    """
    df = source.copy() if isinstance(source, pd.DataFrame) else _read_table(Path(source))
    df.columns = [str(c).strip().lower() for c in df.columns]
    df = df.rename(columns={a: b for a, b in (("time", "timestamp"), ("date", "timestamp"), ("qty", "quantity"), ("size", "quantity"),
                                              ("fill_price", "price"), ("commission", "fee")) if a in df.columns and b not in df.columns})
    missing = [c for c in ("timestamp", "price", "quantity") if c not in df.columns]
    if missing:
        raise ValueError(f"fills need timestamp, price and quantity, missing {missing} (got {list(df.columns)})")
    if "symbol" in df.columns and df["symbol"].nunique() > 1:
        raise ValueError(f"the fills hold {df['symbol'].nunique()} symbols: audit one instrument at a time")
    out = pd.DataFrame({
        "timestamp": pd.to_datetime(df["timestamp"], utc=True, errors="coerce", format="mixed"),
        "price": pd.to_numeric(df["price"], errors="coerce"),
        "quantity": pd.to_numeric(df["quantity"], errors="coerce"),
        "fee": pd.to_numeric(df["fee"], errors="coerce").abs() if "fee" in df.columns else 0.0,
    })
    if "side" in df.columns:
        side = df["side"].astype(str).str.strip().str.lower().map({"buy": 1.0, "b": 1.0, "long": 1.0, "sell": -1.0, "s": -1.0, "short": -1.0})
        if side.isna().any():
            raise ValueError("side must be buy or sell in every row")
        out["quantity"] = out["quantity"].abs() * side
    bad = out.isna().any(axis=1) | ~np.isfinite(out["price"]) | ~np.isfinite(out["quantity"]) | (out["price"] <= 0) | (out["quantity"] == 0)
    if len(out) == 0 or bad.any():
        raise ValueError("no fills in the table" if len(out) == 0 else f"{int(bad.sum())} fills do not parse (time, positive price, non-zero quantity, fee)")
    return out.sort_values("timestamp", kind="stable").reset_index(drop=True)


def _bar_times(ohlcv: pd.DataFrame) -> np.ndarray:
    if "timestamp" not in ohlcv.columns:
        raise ValueError("the bars need a timestamp column to place the fills")
    if "symbol" in ohlcv.columns and ohlcv["symbol"].nunique() > 1:
        raise ValueError("the bars hold several symbols: audit one instrument at a time")
    raw = ohlcv["timestamp"]
    if pd.api.types.is_numeric_dtype(raw):
        raise ValueError("bar timestamps must be dates (ISO 8601), not numbers")
    times = pd.to_datetime(raw, utc=True, errors="coerce", format="mixed")
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        raise ValueError("bar timestamps must parse, be unique and run oldest first")
    return times.to_numpy(dtype="datetime64[ns]").astype(np.int64)


def _same(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.abs(a - b) <= REL_TOL * np.abs(b)


def _profit(price: np.ndarray, qty: np.ndarray, last: float) -> float:
    """Cash of all fills plus the open position at the last close."""
    return float(-(price * qty).sum() + qty.sum() * last)


def _share_text(share: float, n: int) -> str:
    return f"{100 * share:.0f}% of {n} fills"


def audit_fills(ohlcv: pd.DataFrame | str | Path, fills: pd.DataFrame | str | Path, *, fill_at: str = "auto") -> dict[str, Any]:
    """Audit reported fills against the bars; returns a ``strategy-verdict/1`` certificate.

    ``ohlcv``: bars stamped at their open, one instrument. ``fills``: see :func:`load_fills`; a fill belongs to the last bar that
    started at or before it. ``fill_at`` says when the order was decided: ``"open"`` (before the bar the fill is on, so the
    earliest honest price is that bar's open), ``"close"`` (from that bar's close, so the next open) or ``"auto"``: ``"close"``
    when most fills are exactly at the bar's close.
    """
    if fill_at not in FILL_AT:
        raise ValueError(f"fill_at must be one of {FILL_AT}, got {fill_at!r}")
    bars = load_ohlcv(ohlcv)
    table = load_fills(fills)
    starts = _bar_times(bars)
    o, h, lo, c = (bars[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    if not (np.isfinite(o) & np.isfinite(h) & np.isfinite(lo) & np.isfinite(c)).all():
        raise ValueError("the bars have missing prices")
    when = table["timestamp"].to_numpy(dtype="datetime64[ns]").astype(np.int64)
    bar = np.searchsorted(starts, when, side="right") - 1
    step = int(np.median(np.diff(starts))) if starts.size > 1 else 0
    outside = (bar < 0) | (when >= starts[-1] + max(step, 1))
    if outside.any():
        raise ValueError(f"{int(outside.sum())} fills are outside the bars: give the bars of the same period and time zone")
    price, qty, fee = (table[k].to_numpy(dtype=np.float64) for k in ("price", "quantity", "fee"))
    n = price.size
    buy = qty > 0

    beyond = (price > h[bar] * (1 + REL_TOL)) | (price < lo[bar] * (1 - REL_TOL))
    share_beyond = float(beyond.mean())
    rows = [check(
        "fill_in_bar_range", "economics", "fail" if share_beyond > RANGE_FAIL_SHARE else ("warn" if beyond.any() else "pass"),
        f"{int(beyond.sum())} of {n} fills are at a price their bar never traded" if beyond.any() else f"all {n} fills are inside the range of their bar",
        {"fills": n, "outside": int(beyond.sum())},
    )]

    wide = h[bar] > lo[bar] * (1 + REL_TOL)  # a bar with one price has no best price
    best = np.where(buy, _same(price, lo[bar]), _same(price, h[bar])) & wide
    at_open = _same(price, o[bar])
    at_close = _same(price, c[bar]) & ~at_open
    share_close = float(at_close.mean())
    decided = fill_at if fill_at != "auto" else ("close" if share_close >= SAME_CLOSE_SHARE else "open")
    on_close = decided == "close" and share_close >= SAME_CLOSE_SHARE
    best &= ~at_open  # an open that is also the low was reachable by a market order
    if on_close:
        best &= ~at_close  # judged by the next check, not twice
    judged = int((wide & ~at_open).sum())
    share_best = float(best.sum() / n)
    if judged < MIN_FILLS:
        rows.append(check("fill_best_price", "economics", "pass" if not best.any() else "warn",
                          f"{int(best.sum())} of {n} fills are on the best price of their bar", {"share": share_best, "judged": judged}))
    else:
        status = "fail" if share_best >= BEST_FAIL else ("warn" if share_best >= BEST_WARN else "pass")
        rows.append(check("fill_best_price", "economics", status, f"{_share_text(share_best, n)} buy the low or sell the high of their bar",
                          {"share": share_best, "judged": judged}))

    rows.append(check(
        "fill_signal_close", "economics", "warn" if on_close else "pass",
        f"{_share_text(share_close, n)} are exactly at the close of their bar"
        + (": a signal computed from that close cannot also trade at it" if on_close else ""),
        {"share": share_close, "fill_at": decided},
    ))

    reach_bar = np.minimum(bar + (1 if decided == "close" else 0), o.size - 1)
    reachable = np.where(bar + 1 >= o.size, c[-1], o[reach_bar]) if decided == "close" else o[bar]
    traded = float(np.abs(price * qty).sum())
    reported = _profit(price, qty, float(c[-1])) - float(fee.sum())
    repriced = _profit(reachable, qty, float(c[-1])) - float(fee.sum())
    gain_bps = float(np.average(np.where(buy, reachable - price, price - reachable) / reachable, weights=np.abs(price * qty)) * 1e4)
    details = {
        "reported_profit": reported, "reachable_profit": repriced, "reported_bps_of_traded": reported / traded * 1e4,
        "reachable_bps_of_traded": repriced / traded * 1e4, "price_advantage_bps": gain_bps, "fill_at": decided,
        "retained": repriced / reported if reported > 0 else None,
    }
    target = "next open" if decided == "close" else "open of the same bar"
    unreachable = share_beyond > RANGE_FAIL_SHARE or share_best >= BEST_FAIL or on_close
    if reported <= 0:
        rows.append(check("fill_repricing", "economics", "skip", "the reported fills do not earn after fees: no profit to inflate", details))
    else:
        text = f"{details['reported_bps_of_traded']:+.2f} bps of traded value as reported, {details['reachable_bps_of_traded']:+.2f} bps at the {target}"
        status = "pass"
        if repriced < KEEP_MIN * reported:
            status, text = ("fail" if unreachable else "warn"), text + ": the profit is in the fill price"
        if status != "pass" and not unreachable:
            text += "; if these are resting limit orders, bars cannot prove them: check them on quotes or trades"
        rows.append(check("fill_repricing", "economics", status, text, details))

    exact = at_open | _same(price, c[bar])
    free = float((exact & (fee <= 0)).mean())
    rows.append(check(
        "fill_costs", "economics", "warn" if free >= FREE_SHARE else "pass",
        f"{_share_text(free, n)} are exactly at a bar price with no fee" + (": no spread, no slippage, no commission" if free >= FREE_SHARE else ""),
        {"share_free": free, "fees": float(fee.sum())},
    ))

    if "volume" not in bars.columns or not (pd.to_numeric(bars["volume"], errors="coerce").to_numpy(dtype=np.float64) > 0).any():
        rows.append(check("fill_volume", "economics", "skip", "the bars have no volume: the size of the orders was not checked", {}))
    else:
        volume = np.nan_to_num(pd.to_numeric(bars["volume"], errors="coerce").to_numpy(dtype=np.float64))
        ordered = np.zeros(o.size)
        np.add.at(ordered, bar, np.abs(qty))  # several fills on one bar share its volume
        used = np.unique(bar)
        part = np.divide(ordered[used], volume[used], out=np.full(used.size, np.inf), where=volume[used] > 0)
        p95 = float(np.percentile(np.minimum(part, 1e9), 95))
        over = int((part > VOLUME_FAIL).sum())
        status = "fail" if over / used.size > RANGE_FAIL_SHARE else ("warn" if p95 > VOLUME_WARN or over else "pass")
        text = f"{over} of {used.size} bars traded less than the orders filled on them" if over else f"orders take up to {100 * p95:.1f}% of the bar's volume (p95)"
        rows.append(check("fill_volume", "economics", status, text, {"p95_share_of_volume": p95, "bars_over_volume": over, "bars": int(used.size)}))

    verdict = aggregate_verdict(rows)
    if verdict == "PASS" and any(r["status"] == "skip" for r in rows):
        verdict = "NEEDS_MORE_EVIDENCE"  # a check that could not run never counts as passed
    from monte_neo.verify.verdict import certificate_id

    digest = hashlib.sha256()
    for a in (starts, o, h, lo, c, when, price, qty, fee):
        digest.update(np.ascontiguousarray(a).tobytes())
    repro = {
        "engine": "monte-neo", "engine_version": __version__, "n_trials": 1, "data_sha256": digest.hexdigest(),
        "settings": {"kind": "fills", "fill_at": fill_at},
    }
    problems = [r for r in rows if r["status"] == "fail"] + [r for r in rows if r["status"] == "warn"] + [r for r in rows if r["status"] == "skip"]
    return to_jsonable({
        "schema": VERDICT_SCHEMA_ID, "verdict": verdict, "certificate_id": certificate_id(repro, verdict),
        "reasons": [f"{r['id']}: {r['summary']}" for r in problems], "checks": rows,
        "metrics": {"fills": n, **{k: v for k, v in details.items() if k != "fill_at"}},
        "next_actions": [ACTIONS[r["id"]] for r in rows if r["status"] in ("fail", "warn")],
        "reproducibility": repro, "scope": SCOPE_NOTE,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "disclaimer": DISCLAIMER,
    })


__all__ = ["ACTIONS", "audit_fills", "load_fills"]
