"""Synthetic bars and fill logs for the fill audit: the same trades booked honestly and booked at prices nobody gets."""

from __future__ import annotations

import numpy as np
import pandas as pd

BOOKINGS = ("next_open", "signal_close", "best_price", "gap_stop", "free_fills", "oversize", "vwap", "limit_through")
HALF_SPREAD = 5e-4


def bounce_bars(n: int = 4_000, *, seed: int = 11, edge: float = 0.0) -> pd.DataFrame:
    """Hourly bars of a random walk; opens and closes print at the bid or the ask at random (the bid-ask bounce).

    ``edge`` adds a drift per bar whose sign lasts for weeks, so an honest trend rule can earn on it.
    """
    rng = np.random.default_rng(seed)
    regime = 1.0 - 2.0 * (np.cumsum(rng.random(n) < 1 / 300) % 2)
    steps = rng.normal(0.0, 1e-3, (n, 4)) + edge * regime[:, None] / 4
    path = 100.0 * np.exp(np.cumsum(steps.ravel()).reshape(n, 4))
    side = rng.choice([-1.0, 1.0], (n, 4))
    prints = path * (1.0 + HALF_SPREAD * side)
    return pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=n, freq="h", tz="UTC"),
        "open": prints[:, 0], "high": prints.max(axis=1), "low": prints.min(axis=1), "close": prints[:, 3],
        "volume": rng.uniform(5_000.0, 15_000.0, n),
    })


def reversal_fills(bars: pd.DataFrame, booking: str = "next_open", *, trend: bool = False) -> pd.DataFrame:
    """Fills of a one-bar reversal rule (``trend=True``: a slow trend rule) under one of :data:`BOOKINGS`."""
    if booking not in BOOKINGS:
        raise ValueError(f"booking must be one of {BOOKINGS}, got {booking!r}")
    o, h, lo, c = (bars[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close"))
    n = c.size
    if trend:
        want = np.sign(pd.Series(c).diff(48).fillna(0.0).to_numpy())
    else:
        want = -np.sign(np.diff(c, prepend=c[0]))
    qty = np.diff(want, prepend=0.0)[: n - 1]  # decided at the close of bar i, traded from bar i + 1 on
    at = np.flatnonzero(qty != 0)
    qty, nxt = qty[at] * 10.0, at + 1
    side = np.sign(qty)
    stamps = bars["timestamp"]
    paid = o[nxt] * (1.0 + side * HALF_SPREAD)
    fee = np.zeros(at.size)
    bar = nxt
    if booking == "signal_close":
        price, bar = c[at], at
    elif booking == "best_price":
        price = np.where(side > 0, lo[nxt], h[nxt])
    elif booking == "gap_stop":  # a level the market has already jumped over
        price = np.where(side > 0, lo[nxt], h[nxt]) * (1.0 - side * 2e-3)
    elif booking == "free_fills":
        price = o[nxt]
    elif booking == "vwap":
        price, fee = (o[nxt] + h[nxt] + lo[nxt] + c[nxt]) / 4.0, np.abs(qty) * o[nxt] * HALF_SPREAD
    elif booking == "limit_through":  # a limit a third of the way into the bar: traded through, not touched
        price, fee = np.where(side > 0, lo[nxt] + (h[nxt] - lo[nxt]) / 3.0, h[nxt] - (h[nxt] - lo[nxt]) / 3.0), np.abs(qty) * o[nxt] * HALF_SPREAD
    else:
        price = np.clip(paid, lo[nxt], h[nxt])
        fee = np.abs(qty) * o[nxt] * 2e-4
        if booking == "oversize":
            qty = qty * 2_000.0
            fee = fee * 2_000.0
    return pd.DataFrame({"timestamp": stamps.to_numpy()[bar], "price": price, "quantity": qty, "fee": fee})


__all__ = ["BOOKINGS", "HALF_SPREAD", "bounce_bars", "reversal_fills"]
