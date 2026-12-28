"""Fills at the best bid or ask of the traded venue, a chosen delay after the decision.

``verify --quotes`` can price fills in two ways:

* ``mid`` (default): the mid price of the next bar, costs from the execution model;
* ``touch``: a buy pays the best ask, a sell receives the best bid that stood on the *traded* venue at
  decision time + order delay. The decision may come from any feed the strategy reads, so "a move on venue A,
  the fill on venue B 50 ms later" is priced on the book of venue B.

The order delay is a constant, or it is replayed from a log of measured delays (:func:`load_order_latency`): every order gets
the last delay measured at or before its decision.

Orders are takers for the full size at one level. Queue position, partial fills and the size shown at the touch are not modelled.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from monte_neo.backtest.model import ExecutionModel
from monte_neo.verify.ingest import _read_table
from monte_neo.verify.quotes import Grid, Quotes, _to_time

FILL_PRICES = ("mid", "touch")
_NS_PER_MS = 1_000_000
_LATENCY_NAMES = ("latency_ms", "order_latency_ms", "latency")
_DONE_NAMES = ("filled", "acknowledged", "ack")


@dataclass(frozen=True)
class OrderLatency:
    """Measured order delays (decision or send to fill), sorted by time."""

    at_ns: np.ndarray
    latency_ms: np.ndarray

    def __len__(self) -> int:
        return int(self.at_ns.size)

    def at(self, when_ns: np.ndarray) -> np.ndarray:
        """The last delay measured at or before each time (before the first measurement: the first one)."""
        return self.latency_ms[np.clip(np.searchsorted(self.at_ns, when_ns, side="right") - 1, 0, None)]

    def sha256(self) -> str:
        digest = hashlib.sha256(np.ascontiguousarray(self.at_ns).tobytes())
        digest.update(np.ascontiguousarray(self.latency_ms).tobytes())
        return digest.hexdigest()

    def summary(self) -> dict[str, float]:
        p50, p95, p99 = (float(x) for x in np.percentile(self.latency_ms, [50, 95, 99]))
        return {"samples": len(self), "p50_ms": p50, "p95_ms": p95, "p99_ms": p99}


def load_order_latency(source: OrderLatency | pd.DataFrame | str | Path) -> OrderLatency:
    """Order delays from a table: ``timestamp`` with ``latency_ms``, or ``sent`` with ``filled`` (or ``ack``) times."""
    if isinstance(source, OrderLatency):
        return source
    df = source.copy() if isinstance(source, pd.DataFrame) else _read_table(Path(source))
    df.columns = [str(c).strip().lower() for c in df.columns]
    start = next((c for c in ("timestamp", "sent", "time") if c in df.columns), None)
    value = next((c for c in _LATENCY_NAMES if c in df.columns), None)
    done = next((c for c in _DONE_NAMES if c in df.columns), None)
    if start is None or (value is None and done is None):
        raise ValueError(f"an order latency log needs timestamp and latency_ms, or sent and filled times (got {list(df.columns)})")
    when = _to_time(df[start])
    if value is not None:
        latency = pd.to_numeric(df[value], errors="coerce").to_numpy(dtype=np.float64)
    else:
        latency = ((_to_time(df[done]) - when).dt.total_seconds() * 1000.0).to_numpy(dtype=np.float64)
    ok = when.notna().to_numpy() & np.isfinite(latency)
    if not ok.any():
        raise ValueError("the order latency log has no usable row")
    if not ok.all():
        raise ValueError(f"the order latency log has {int((~ok).sum())} rows that do not parse")
    if (latency < 0).any():
        raise ValueError("the order latency log has negative delays: the two clocks disagree")
    ns = when.to_numpy(dtype="datetime64[ns]").astype(np.int64)
    order = np.argsort(ns, kind="stable")
    return OrderLatency(ns[order], latency[order])


@dataclass(frozen=True)
class TouchMarket:
    """Best bid and ask of the traded venue at the moment each bar's decision would fill; the last quote closes the run."""

    bid: np.ndarray
    ask: np.ndarray
    last_bid: float
    last_ask: float


def decision_times(grid: Grid) -> np.ndarray:
    """Exchange time (ns) at which the bar ``i`` is complete and the strategy decides."""
    return grid.start_ns + (np.arange(grid.n_bars, dtype=np.int64) + 1) * grid.bar_ns


def touch_market(q: Quotes, grid: Grid, order_latency_ms: float | np.ndarray = 0.0) -> TouchMarket:
    """The quote standing on the traded venue ``order_latency_ms`` (one number, or one per bar) after each decision."""
    delay = np.rint(np.asarray(order_latency_ms, dtype=np.float64) * _NS_PER_MS).astype(np.int64)
    at = np.clip(np.searchsorted(q.exchange_ns, decision_times(grid) + delay, side="right") - 1, 0, None)
    return TouchMarket(q.bid[at], q.ask[at], float(q.bid[-1]), float(q.ask[-1]))


def _targets(signal: np.ndarray, model: ExecutionModel) -> np.ndarray:
    """Position wanted after each decision: warm-up and the last bar trade nothing, as in the bar engine."""
    sig = np.asarray(signal)
    if sig.ndim != 1 or not np.isin(sig, (-1, 0, 1)).all():
        raise ValueError("fills at the touch need full positions (+1, 0, -1): use --positions sign")
    if max(model.sl_pct, model.tp_pct, model.trail_pct, model.funding_bps_per_bar, model.borrow_bps_per_bar) > 0 or model.symbol_costs:
        raise ValueError("fills at the touch do not support stops, funding, borrow fees or per-symbol costs")
    want = sig.astype(np.int64)
    if model.side_mode == "long_flat":
        want = np.maximum(want, 0)
    want = want.copy()
    want[: model.warmup_bars] = 0
    if want.size > 1:
        want[-1] = want[-2]
    return want


def touch_backtest(market: TouchMarket, signal: np.ndarray, model: ExecutionModel) -> dict[str, Any]:
    """Net return of ``signal`` with every buy at the ask and every sell at the bid; the model's costs come on top.

    Same accounting as the bar engine: a position is sized on the cash at its entry and held until the signal changes, and an
    open position is closed at the last quote.
    """
    want = _targets(signal, model)
    change = np.flatnonzero(np.diff(np.r_[0, want]) != 0)
    side = want[change]
    slip = (model.slippage_bps + model.impact_bps) * 1e-4
    fee = model.commission_bps * 1e-4
    size = model.size_fraction * model.fill_fraction * model.leverage
    buy, sell = market.ask * (1.0 + slip), market.bid * (1.0 - slip)
    end_buy, end_sell = market.last_ask * (1.0 + slip), market.last_bid * (1.0 - slip)
    entry = np.where(side > 0, buy[change], sell[change])
    out_at = np.r_[change[1:], -1]
    leave = np.where(side > 0, np.where(out_at >= 0, sell[out_at], end_sell), np.where(out_at >= 0, buy[out_at], end_buy))
    held = side != 0
    ratio = leave[held] / entry[held]
    growth = 1.0 + size * (side[held] * (ratio - 1.0) - fee * (1.0 + ratio))
    ruined = np.flatnonzero(growth <= 0.0)
    if ruined.size:  # nothing left to trade with
        growth = growth[: ruined[0] + 1]
    mid = 0.5 * (market.bid + market.ask)
    spread = 0.5 * (market.ask - market.bid)[change] / mid[change] * 1e4
    return {
        "total_return": float(np.prod(growth) - 1.0),
        "trades": int(held.sum()),
        "fills": int(change.size + (1 if held.size and held[-1] else 0)),
        "mean_half_spread_paid_bps": float(spread.mean()) if spread.size else 0.0,
    }


__all__ = [
    "FILL_PRICES",
    "OrderLatency",
    "TouchMarket",
    "decision_times",
    "load_order_latency",
    "touch_backtest",
    "touch_market",
]
