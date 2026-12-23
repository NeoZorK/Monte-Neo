"""Timing significance: does the signal beat shifted copies of itself?

A strategy can be profitable only because it holds the market while prices drift up.
Circularly shifting the positions against the prices keeps the exposure, the trade
count and the holding periods, and destroys only the timing. If the real return does
not beat most shifted copies, the profit comes from market exposure, not from the signal.

The drawdown gets the same test. A strategy that is often in cash falls less than the market whatever
its signal does; its drawdown is evidence of timing only when most shifted copies fall further.

Offsets are evenly spaced (no randomness), so the result is reproducible and belongs
in a certificate.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from monte_neo.backtest.model import ExecutionModel
from monte_neo.verify.engine import is_weights, simulate

N_SHIFTS = 200
ALPHA = 0.05


def _outcome(ohlc: dict[str, np.ndarray], signals: np.ndarray, model: ExecutionModel) -> tuple[float, float]:
    """Net total return and maximum drawdown (a positive fraction) of ``signals``."""
    run = simulate(ohlc, signals, model)
    return float(run["total_return"]), float(run["max_drawdown"])


def timing_significance(
    ohlc: dict[str, np.ndarray],
    signals: np.ndarray,
    model: ExecutionModel,
    *,
    n_shifts: int = N_SHIFTS,
    alpha: float = ALPHA,
) -> dict[str, Any]:
    """p-value of the net return against ``n_shifts`` circular shifts of the positions.

    ``p = (1 + #shifts with return >= actual) / (n_shifts + 1)``. Shifts start at 5% of
    the sample (at least 10 bars) so a shifted copy never overlaps its own timing.

    ``drawdown_p_value`` is the same share for the maximum drawdown: shifted copies that fell no further
    than the strategy did. It is information only and does not change ``status``.
    """
    sig = np.asarray(signals)
    sig = np.ascontiguousarray(sig if is_weights(sig) else sig.astype(np.int64))
    n = sig.shape[0]
    ohlc = {k: np.ascontiguousarray(v, dtype=np.float64) for k, v in ohlc.items()}
    lo = max(10, n // 20)
    hi = n - lo
    if hi <= lo:
        return {"status": "skip", "p_value": None, "actual_return": None, "n_shifts": 0}
    actual, actual_dd = _outcome(ohlc, sig, model)
    if not np.any(sig):
        return {"status": "skip", "p_value": None, "actual_return": actual, "n_shifts": 0}
    offsets = np.unique(np.linspace(lo, hi, num=int(n_shifts)).astype(np.int64))
    # Shift along time only: a multi-instrument matrix keeps its cross-section together.
    outcomes = np.array([_outcome(ohlc, np.roll(sig, int(k), axis=0), model) for k in offsets])
    outcomes = outcomes[np.isfinite(outcomes).all(axis=1)]  # defensive: a copy without a finite result is not evidence
    shifted, shifted_dd = outcomes[:, 0], outcomes[:, 1]
    if shifted.size == 0:
        return {"status": "skip", "p_value": None, "actual_return": actual, "n_shifts": 0}
    beaten = int(np.count_nonzero(shifted < actual))
    p_value = float((1 + np.count_nonzero(shifted >= actual)) / (shifted.size + 1))
    return {
        "status": "pass" if p_value <= alpha else "warn",
        "p_value": p_value,
        "alpha": float(alpha),
        "actual_return": actual,
        "n_shifts": int(shifted.size),
        "share_beaten": beaten / shifted.size,
        "shifted_median_return": float(np.median(shifted)),
        "actual_max_drawdown": actual_dd,
        "shifted_median_max_drawdown": float(np.median(shifted_dd)),
        "drawdown_p_value": float((1 + np.count_nonzero(shifted_dd <= actual_dd)) / (shifted_dd.size + 1)),
        "shifted_returns": [round(float(v), 5) for v in shifted],  # for the report's histogram
    }


__all__ = ["timing_significance"]
