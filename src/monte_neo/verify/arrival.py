"""Does the profit survive the time data really arrives? Arrival look-ahead, latency scan, latency Monte Carlo.

A strategy decides on what it *sees* and trades against what the market *does*. With quotes:

* **market bars** bin quotes by exchange time: the true state of the market, used for fills;
* **information bars** bin quotes by exchange time + latency: what had reached you when you decided.

A plain backtest feeds the strategy the market bars (information = market, zero latency). Here the same
``signal(df)`` is also fed the information bars, then its positions are filled on the market bars. If the
profit exists only with zero latency, it is look-ahead at millisecond scale. All three checks are context
(``warn`` at most) until they have run on the honest-strategy corpus.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from monte_neo.backtest.model import ExecutionModel
from monte_neo.verify.checks import check
from monte_neo.verify.engine import total_return
from monte_neo.verify.ingest import SignalFn, call_signal_fn
from monte_neo.verify.quotes import Grid, Quotes, QuoteSet, as_set, bars_from_quotes, info_bars, make_grid
from monte_neo.verify.touch import FILL_PRICES, OrderLatency, TouchMarket, decision_times, touch_backtest, touch_market

SCAN_MS = (0.0, 5.0, 20.0, 50.0, 100.0, 250.0)
ORDER_SCAN_MS = (0.0, 10.0, 20.0, 30.0, 50.0, 80.0, 100.0, 150.0, 250.0)
MC_SAMPLES = 200
MC_SEED = 42
_OHLC = ("open", "high", "low", "close")


def _frame(bars: dict[str, np.ndarray]) -> pd.DataFrame:
    """The traded feed as ``open ... volume`` first, then every other feed's columns with its alias prefix."""
    return pd.DataFrame(dict(bars))


Market = dict[str, np.ndarray] | TouchMarket


def _return(fn: SignalFn, info: dict[str, np.ndarray], market: Market, model: ExecutionModel, positions: str) -> float:
    """Positions from ``fn`` on the information bars, filled on the market."""
    return _fill(call_signal_fn(fn, _frame(info), positions), market, model)


def _fill(signal: np.ndarray, market: Market, model: ExecutionModel) -> float:
    if isinstance(market, TouchMarket):
        return float(touch_backtest(market, signal, model)["total_return"])
    return total_return({k: market[k] for k in _OHLC}, signal, model)


def _market(
    q: Quotes, grid: Grid, order_latency_ms: float = 0.0, fill_price: str = "mid", order_log: OrderLatency | None = None,
    order_draw: np.ndarray | None = None,
) -> Market:
    """What fills are priced on; ``order_latency_ms`` is the delay from the decision to the fill.

    ``order_log`` adds the delay measured at each decision, ``order_draw`` one given delay per bar (both need ``touch`` fills).
    """
    if fill_price not in FILL_PRICES:
        raise ValueError(f"fill_price must be one of {FILL_PRICES}, got {fill_price!r}")
    if fill_price == "touch":
        delay: float | np.ndarray = float(order_latency_ms)
        if order_draw is not None:
            delay = delay + order_draw
        elif order_log is not None:
            delay = delay + order_log.at(decision_times(grid))
        return touch_market(q, grid, delay)
    if order_log is not None:
        raise ValueError("an order latency log needs fill_price='touch' (--fill-price touch)")
    return bars_from_quotes(q, grid, clock="exchange", order_latency_ms=order_latency_ms)


def _vanish_point(points: list[float], returns: dict[float, float]) -> float | None:
    """The smallest positive delay whose return and the next one's are both not positive (one noisy point does not count)."""
    later = [x for x in points if x > 0.0]
    for i, x in enumerate(later):
        if returns[x] <= 0.0 and (i == len(later) - 1 or returns[later[i + 1]] <= 0.0):
            return x
    return None


def arrival_lookahead(
    q: Quotes | QuoteSet, fn: SignalFn, model: ExecutionModel, *, bar_ms: float, positions: str = "sign", order_latency_ms: float = 0.0,
    fill_price: str = "mid", order_log: OrderLatency | None = None,
) -> dict[str, Any]:
    """Return with zero data latency (plain backtest) against the return on arrival-time information.

    ``warn`` when the strategy is profitable on the exchange clock and loses money on the arrival clock.
    ``order_latency_ms`` delays every fill in both runs, so it lowers both returns. ``fill_price`` and ``order_log``: see
    :mod:`monte_neo.verify.touch`.
    """
    qs = as_set(q)
    grid = make_grid(qs, bar_ms)
    market = _market(qs.main, grid, order_latency_ms, fill_price, order_log)
    ideal = _return(fn, info_bars(qs, grid, clock="exchange"), market, model, positions)
    seen = _return(fn, info_bars(qs, grid, clock="arrival"), market, model, positions)
    if not (qs.latency_ms > 0).any():
        status = "skip"
    elif ideal <= 0.0:
        status = "skip"
    else:
        status = "warn" if seen <= 0.0 else "pass"
    return {
        "status": status,
        "bar_ms": float(bar_ms),
        "order_latency_ms": float(order_latency_ms),
        "return_exchange_clock": ideal,
        "return_arrival_clock": seen,
        "retained": (seen / ideal) if ideal > 0.0 else None,
        "median_latency_ms": float(np.median(qs.latency_ms)),
    }


def arrival_row(info: dict[str, Any]) -> dict[str, Any]:
    """The ``arrival_lookahead`` check row."""
    if info["status"] == "skip":
        why = "no latency in the quotes" if info["median_latency_ms"] <= 0 else "not profitable on the exchange clock"
        return check("arrival_lookahead", "lookahead", "skip", why, info)
    if info["status"] == "warn":
        text = f"profit {100 * info['return_exchange_clock']:.2f}% on exchange time, {100 * info['return_arrival_clock']:.2f}% on arrival time"
    else:
        text = f"keeps {100 * info['retained']:.0f}% of the profit when data is binned by arrival time"
    return check("arrival_lookahead", "lookahead", info["status"], text, info)


def latency_scan(
    q: Quotes | QuoteSet,
    fn: SignalFn,
    model: ExecutionModel,
    *,
    bar_ms: float,
    extra_ms: tuple[float, ...] = SCAN_MS,
    positions: str = "sign",
    order_latency_ms: float = 0.0,
    fill_price: str = "mid",
    order_log: OrderLatency | None = None,
) -> dict[str, Any]:
    """Return when data arrives ``extra_ms`` later than it did, plus the delay where the profit disappears.

    The observed p95 latency is always scanned. The profit has *vanished* at the smallest extra delay whose return and the
    next scanned delay's return are both not positive (one noisy point of a thin edge does not count).
    ``warn`` when it has vanished by one more p95 of delay (a slow day).
    """
    qs = as_set(q)
    p95 = float(np.percentile(qs.latency_ms, 95))
    points = sorted({float(x) for x in extra_ms} | {p95})
    grid = make_grid(qs, bar_ms, max_extra_ms=points[-1])
    market = _market(qs.main, grid, order_latency_ms, fill_price, order_log)
    returns = {x: _return(fn, info_bars(qs, grid, clock="arrival", extra_latency_ms=x), market, model, positions) for x in points}
    base = returns[0.0] if 0.0 in returns else _return(fn, info_bars(qs, grid, clock="arrival"), market, model, positions)
    vanish = _vanish_point(points, returns) if base > 0.0 else None
    status = "skip" if base <= 0.0 else ("warn" if vanish is not None and vanish <= p95 else "pass")
    return {
        "status": status,
        "bar_ms": float(bar_ms),
        "p95_latency_ms": p95,
        "return_by_extra_ms": {f"{x:g}": r for x, r in returns.items()},
        "profit_vanishes_at_extra_ms": vanish,
    }


def latency_row(info: dict[str, Any]) -> dict[str, Any]:
    """The ``latency_tolerance`` check row."""
    if info["status"] == "skip":
        return check("latency_tolerance", "economics", "skip", "not profitable on the observed arrival clock", info)
    vanish = info["profit_vanishes_at_extra_ms"]
    where = "survives every scanned delay" if vanish is None else f"profit vanishes at about {vanish:.0f} ms of extra delay"
    return check("latency_tolerance", "economics", info["status"], f"{where} (observed p95 latency {info['p95_latency_ms']:.0f} ms)", info)


def order_latency_scan(
    q: Quotes | QuoteSet,
    fn: SignalFn,
    model: ExecutionModel,
    *,
    bar_ms: float,
    extra_ms: tuple[float, ...] = ORDER_SCAN_MS,
    positions: str = "sign",
    order_latency_ms: float = 0.0,
    fill_price: str = "mid",
    order_log: OrderLatency | None = None,
) -> dict[str, Any]:
    """Return when every order reaches the market ``extra_ms`` later than modelled, with the data arriving as observed.

    The decisions do not change, only the fills do. ``warn`` when the profit has vanished by a slow day: one observed p95 of data
    latency (an order rarely travels faster than the data) or one more modelled order delay, whichever is longer.
    """
    qs = as_set(q)
    p95 = float(np.percentile(qs.latency_ms, 95))
    modelled = float(order_latency_ms) + (order_log.summary()["p95_ms"] if order_log is not None else 0.0)
    slow_day = max(p95, modelled)
    points = sorted({float(x) for x in extra_ms} | {0.0, slow_day})
    grid = make_grid(qs, bar_ms, max_extra_ms=points[-1])
    signal = call_signal_fn(fn, _frame(info_bars(qs, grid, clock="arrival")), positions)
    returns = {x: _fill(signal, _market(qs.main, grid, order_latency_ms + x, fill_price, order_log), model) for x in points}
    base = returns[0.0]
    vanish = _vanish_point(points, returns) if base > 0.0 else None
    return {
        "status": "skip" if base <= 0.0 else ("warn" if vanish is not None and vanish <= slow_day else "pass"),
        "bar_ms": float(bar_ms),
        "fill_price": fill_price,
        "order_latency_ms": float(order_latency_ms),
        "p95_latency_ms": p95,
        "slow_day_ms": slow_day,
        "return_by_extra_ms": {f"{x:g}": r for x, r in returns.items()},
        "profit_vanishes_at_extra_ms": vanish,
    }


def order_latency_row(info: dict[str, Any]) -> dict[str, Any]:
    """The ``order_latency_tolerance`` check row."""
    if info["status"] == "skip":
        return check("order_latency_tolerance", "economics", "skip", "not profitable on the observed arrival clock", info)
    vanish = info["profit_vanishes_at_extra_ms"]
    where = "survives every scanned order delay" if vanish is None else f"profit vanishes when orders fill about {vanish:.0f} ms later"
    return check("order_latency_tolerance", "economics", info["status"], f"{where} (a slow day adds about {info['slow_day_ms']:.0f} ms)", info)


def latency_monte_carlo(
    q: Quotes | QuoteSet,
    fn: SignalFn,
    model: ExecutionModel,
    *,
    bar_ms: float,
    samples: int = MC_SAMPLES,
    seed: int = MC_SEED,
    positions: str = "sign",
    order_latency_ms: float = 0.0,
    fill_price: str = "mid",
    order_log: OrderLatency | None = None,
) -> dict[str, Any]:
    """Distribution of the return when each quote's latency is redrawn from the observed latencies.

    Draws stay inside a venue when the quotes carry one. The seed is fixed, so the result is reproducible
    and can sit in a certificate. With ``order_log`` the order delays are redrawn from the log as well. ``warn`` when most draws lose money although the observed sample earns.
    """
    rng = np.random.default_rng(seed)
    qs = as_set(q)
    grid = make_grid(qs, bar_ms, max_extra_ms=float(qs.latency_ms.max()))
    market = _market(qs.main, grid, order_latency_ms, fill_price, order_log)
    observed = _return(fn, info_bars(qs, grid, clock="arrival"), market, model, positions)
    groups = {
        alias: [np.arange(len(f))] if f.venue is None else [np.flatnonzero(f.venue == v) for v in sorted(set(f.venue.tolist()))]
        for alias, f in qs.feeds
    }
    returns = np.empty(int(samples))
    for s in range(int(samples)):
        draws: dict[str, np.ndarray] = {}
        for alias, f in qs.feeds:  # every feed redraws its own latency, inside its venue
            lat = np.empty(len(f))
            for g in groups[alias]:
                lat[g] = rng.choice(f.latency_ms[g], size=g.size, replace=True)
            draws[alias] = lat
        if order_log is not None:
            drawn = rng.choice(order_log.latency_ms, size=grid.n_bars, replace=True)
            market = _market(qs.main, grid, order_latency_ms, fill_price, order_draw=drawn)
        returns[s] = _return(fn, info_bars(qs, grid, clock="arrival", latency_overrides=draws), market, model, positions)
    p5, p50, p95 = (float(x) for x in np.percentile(returns, [5, 50, 95]))
    loss = float((returns <= 0.0).mean())
    return {
        "status": "skip" if observed <= 0.0 else ("warn" if loss > 0.5 else "pass"),
        "bar_ms": float(bar_ms),
        "samples": int(samples),
        "seed": int(seed),
        "observed_return": observed,
        "return_p5": p5,
        "return_p50": p50,
        "return_p95": p95,
        "probability_of_loss": loss,
    }


def monte_carlo_row(info: dict[str, Any]) -> dict[str, Any]:
    """The ``latency_monte_carlo`` check row."""
    if info["status"] == "skip":
        return check("latency_monte_carlo", "statistics", "skip", "not profitable on the observed arrival clock", info)
    text = f"{100 * info['probability_of_loss']:.0f}% of {info['samples']} latency draws lose money (median {100 * info['return_p50']:.2f}%)"
    return check("latency_monte_carlo", "statistics", info["status"], text, info)


__all__ = [
    "arrival_lookahead",
    "arrival_row",
    "latency_monte_carlo",
    "latency_row",
    "latency_scan",
    "monte_carlo_row",
    "order_latency_row",
    "order_latency_scan",
]
