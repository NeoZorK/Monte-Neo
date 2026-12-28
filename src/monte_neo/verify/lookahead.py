"""Deterministic look-ahead probes that need no access to the strategy's intent.

* Truncation: the signal at bar ``t`` must not change when bars after ``t``
  are removed.
* Perturbation: the signals up to bar ``t`` must not change when bars after
  ``t`` are rewritten (future returns mirrored).
* Implausible accuracy: next-bar direction hit rates far above what real
  edges achieve are almost always leakage.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from monte_neo.verify.executor import FULL, Head, evaluate
from monte_neo.verify.ingest import OHLC_COLS, SignalFn, to_positions

MAX_REPORTED = 5


def _checkpoints(n_bars: int, n_checks: int, start: int | None) -> np.ndarray:
    lo = max(2, int(start) if start is not None else n_bars // 10)
    hi = n_bars - 2
    if hi <= lo:
        return np.array([hi], dtype=np.int64) if hi >= 1 else np.zeros(0, dtype=np.int64)
    return np.unique(np.linspace(lo, hi, num=max(1, int(n_checks))).astype(np.int64))


def _status(mismatches: list[dict[str, Any]], checked: int) -> str:
    if checked == 0:
        return "skip"
    return "fail" if mismatches else "pass"


def run_positions(fn: SignalFn, df: pd.DataFrame, tasks: list[Any], positions: str) -> list[np.ndarray]:
    """Positions of ``fn`` on each task (the full table, a prefix or a rewritten table).

    ``fn`` may be a :class:`~monte_neo.verify.executor.ProcessRunner`: the batch then
    runs in parallel worker processes.
    """
    out = []
    for task, values in zip(tasks, evaluate(fn, df, tasks), strict=True):
        n = len(df) if isinstance(task, Head) and task.rows < 0 else task.rows if isinstance(task, Head) else len(task)
        if values.size != n:
            raise ValueError(f"signal length {values.size} != bar count {n}")
        out.append(to_positions(values, positions))
    return out


def probe_determinism(
    fn: SignalFn, df: pd.DataFrame, full: np.ndarray | None = None, *, positions: str = "sign"
) -> dict[str, Any]:
    """Two runs on identical input must give identical signals."""
    runs = run_positions(fn, df, [FULL] if full is not None else [FULL, FULL], positions)
    first, second = (full, runs[0]) if full is not None else (runs[0], runs[1])
    diff = np.flatnonzero(first != second)
    return {
        "status": "fail" if diff.size else "pass",
        "differing_bars": int(diff.size),
        "first_differing_bar": int(diff[0]) if diff.size else None,
    }


def _decision_points(sig: np.ndarray, n_bars: int, n_checks: int, start: int | None) -> np.ndarray:
    """Bars where the position changes: a leak drives exactly these decisions."""
    lo = max(2, int(start) if start is not None else n_bars // 10)
    changes = np.flatnonzero(np.diff(sig) != 0) + 1
    changes = changes[(changes >= lo) & (changes <= n_bars - 2)]
    if changes.size == 0:
        return np.zeros(0, dtype=np.int64)
    picks = np.linspace(0, changes.size - 1, num=min(max(1, int(n_checks)), changes.size)).astype(np.int64)
    return np.unique(changes[picks])


def probe_truncation(
    fn: SignalFn,
    df: pd.DataFrame,
    *,
    n_checks: int = 24,
    start: int | None = None,
    full: np.ndarray | None = None,
    positions: str = "sign",
) -> dict[str, Any]:
    """Compare ``signal(df[:t+1])`` with ``signal(df)[:t+1]`` at checkpoints.

    A causal signal gives the same values on every prefix. Checkpoints are spread
    evenly and also placed on bars where the position changes, so sparse signals
    (a few entries) are tested where they act.
    """
    sig = run_positions(fn, df, [FULL], positions)[0] if full is None else full
    even = _checkpoints(len(df), n_checks, start)
    points = np.union1d(even, _decision_points(sig, len(df), n_checks, start))
    heads = run_positions(fn, df, [Head(int(t) + 1) for t in points], positions)
    mismatches: list[dict[str, Any]] = []
    for t, head in zip(points, heads, strict=True):
        diff = np.flatnonzero(head != sig[: int(t) + 1])
        if diff.size:
            bar = int(diff[0])
            mismatches.append(
                {"checkpoint": int(t), "bar": bar, "full": sig[bar].item(), "truncated": head[bar].item(), "changed_bars": int(diff.size)}
            )
    return {
        "status": _status(mismatches, int(points.size)),
        "checkpoints": int(points.size),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches[:MAX_REPORTED],
        "first_mismatch_bar": min(m["bar"] for m in mismatches) if mismatches else None,
    }


def feed_groups(df: pd.DataFrame) -> list[list[str]]:
    """Column names of every other instrument in the table: ``<name>_open, <name>_high, <name>_low, <name>_close``."""
    names = [str(c)[: -len("_close")] for c in df.columns if str(c).endswith("_close")]
    groups = [[f"{n}_{k}" for k in OHLC_COLS] for n in names]
    return [g for g in groups if all(c in df.columns and pd.api.types.is_numeric_dtype(df[c]) for c in g)]


def _with_feeds(out: pd.DataFrame, df: pd.DataFrame, change: Callable[[pd.DataFrame], pd.DataFrame]) -> pd.DataFrame:
    """Apply ``change`` to the prices of every other instrument too, so a rule that reads only a leader is tested on it."""
    for group in feed_groups(df):
        table = df[group].set_axis(list(OHLC_COLS), axis=1)
        out[group] = change(table)[list(OHLC_COLS)].to_numpy()
    return out


def mirror_future(df: pd.DataFrame, t: int) -> pd.DataFrame:
    """Copy of ``df`` whose bars after ``t`` follow mirrored log returns (every instrument in the table)."""
    return _with_feeds(_mirrored(df, t), df, lambda table: _mirrored(table, t))


def _mirrored(df: pd.DataFrame, t: int) -> pd.DataFrame:
    out = df.copy()
    close = out["close"].to_numpy(dtype=np.float64)
    if t + 1 >= close.size:
        return out
    log_ret = np.diff(np.log(close[t:]))
    factor = np.exp(-2.0 * np.cumsum(log_ret))
    for col in OHLC_COLS:
        vals = out[col].to_numpy(dtype=np.float64, copy=True)
        vals[t + 1 :] *= factor
        out[col] = vals
    return out


def probe_perturbation(
    fn: SignalFn,
    df: pd.DataFrame,
    *,
    n_checks: int = 6,
    start: int | None = None,
    full: np.ndarray | None = None,
    positions: str = "sign",
) -> dict[str, Any]:
    """Rewrite the future after ``t``; the past signals must stay identical."""
    sig = run_positions(fn, df, [FULL], positions)[0] if full is None else full
    points = _checkpoints(len(df), n_checks, start)
    alts = run_positions(fn, df, [mirror_future(df, int(t)) for t in points], positions)
    mismatches: list[dict[str, Any]] = []
    for t, alt in zip(points, alts, strict=True):
        diff = np.flatnonzero(alt[: int(t) + 1] != sig[: int(t) + 1])
        if diff.size:
            mismatches.append({"checkpoint": int(t), "first_changed_bar": int(diff[0]), "changed_bars": int(diff.size)})
    return {
        "status": _status(mismatches, int(points.size)),
        "checkpoints": int(points.size),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches[:MAX_REPORTED],
    }


# Positions that stay the same on unrelated prices are a stored answer, not a reading of the data.
SAME_SHARE = 0.999
FOREIGN_SEED = 20_261_004
DATE_SHIFT = pd.Timedelta(days=37, hours=7, minutes=13)  # moves weekday, hour and month of every stamp


def foreign_table(df: pd.DataFrame, *, shift_dates: bool = False) -> pd.DataFrame:
    """Same rows and columns as ``df`` with prices from an independent random walk of the same volatility.

    Prices of other instruments in the table (``<name>_open`` ... ``<name>_close``) are replaced as well; other columns are
    kept. With ``shift_dates`` every timestamp moves by a fixed span that changes
    its weekday, hour and month, so a rule tied to the calendar also sees a different input.
    """
    out = _with_feeds(_foreign(df), df, _foreign)
    if shift_dates and "timestamp" in out.columns:
        stamps = pd.to_datetime(out["timestamp"], utc=True, errors="coerce")
        out["timestamp"] = stamps + DATE_SHIFT
    return out


def _foreign(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    close = df["close"].to_numpy(dtype=np.float64)
    rets = np.diff(np.log(np.where(close > 0, close, np.nan)))
    sigma = float(np.nanstd(rets)) if rets.size > 1 and np.isfinite(np.nanstd(rets)) else 0.01
    sigma = sigma if sigma > 0 else 0.01
    rng = np.random.default_rng(FOREIGN_SEED)
    path = float(np.nanmedian(close)) * np.exp(np.cumsum(rng.normal(0.0, sigma, close.size)))
    prev = np.r_[path[0], path[:-1]]
    spread = np.abs(rng.normal(0.0, sigma / 2.0, close.size))
    out["close"] = path
    out["open"] = prev
    out["high"] = np.maximum(prev, path) * (1.0 + spread)
    out["low"] = np.minimum(prev, path) * (1.0 - spread)
    return out


def probe_data_independence(
    fn: SignalFn, df: pd.DataFrame, full: np.ndarray, *, positions: str = "sign"
) -> dict[str, Any]:
    """Do the positions change when the prices (and then the dates) are replaced by unrelated ones?

    A strategy that reads its input must answer differently on a different random walk. One that
    answers the same on a foreign price path *and* on shifted dates ignores both: it holds a stored
    answer (a cache between calls, an array computed in advance, a model fitted on the whole file).
    Identical answers on foreign prices but different ones on shifted dates mean a calendar rule, which
    is legitimate. A strategy that never changes its position says nothing either way.
    """
    changes = int(np.count_nonzero(np.diff(full) != 0)) if full.size > 1 else 0
    if changes < 4:
        return {"status": "skip", "reason": "positions (almost) never change", "position_changes": changes}
    tables = [foreign_table(df)]
    if "timestamp" in df.columns:
        tables.append(foreign_table(df, shift_dates=True))
    try:
        answers = run_positions(fn, df, tables, positions)
    except Exception as exc:  # a strategy that cannot run on other prices says nothing about storing answers
        return {"status": "skip", "reason": f"the strategy failed on the foreign table: {type(exc).__name__}"}
    same = [float(np.mean(a == full)) for a in answers]
    same_prices = same[0] >= SAME_SHARE
    same_dates = same[1] >= SAME_SHARE if len(same) > 1 else None
    stored = same_prices and same_dates is not False
    if not same_prices:
        verdict = "reads the prices"
    elif same_dates is False:
        verdict = "depends on the calendar only"
    else:
        verdict = "ignores prices and dates"
    return {
        "status": "warn" if stored else "pass",
        "kind": verdict,
        "same_on_foreign_prices": same[0],
        "same_on_foreign_prices_and_dates": same[1] if len(same) > 1 else None,
        "position_changes": changes,
        "stored_answer": bool(stored),
    }


def _hit_rate(pos: np.ndarray, move: np.ndarray) -> tuple[float, int]:
    mask = (pos != 0) & (move != 0)
    n = int(np.count_nonzero(mask))
    if n == 0:
        return 0.5, 0
    return float(np.mean(np.sign(pos[mask]) == np.sign(move[mask]))), n


def implausible_accuracy(
    open_: np.ndarray,
    close: np.ndarray,
    signals: np.ndarray,
    *,
    max_hit_rate: float = 0.7,
    min_active: int = 100,
    min_z: float = 3.5,
) -> dict[str, Any]:
    """Next-bar direction hit rate of active signals (leakage smell test).

    Arrays may be ``(bars,)`` or ``(bars, instruments)``; missing prices count as no move.

    ``fail`` needs a hit rate of at least ``max_hit_rate`` that is also far from
    chance (binomial z >= ``min_z``); a high but not significant rate is a ``warn``,
    so an honest strategy with few active bars is not accused of look-ahead.
    """
    o = np.asarray(open_, dtype=np.float64)
    c = np.asarray(close, dtype=np.float64)
    s = np.sign(np.asarray(signals, dtype=np.float64))  # direction only: weights count by their sign
    if s.shape[0] < 3:
        return {"status": "skip", "hit_rate": None, "active_bars": 0}
    pos = s[:-1]
    rate_cc, n_cc = _hit_rate(pos, np.nan_to_num(c[1:] - c[:-1]))
    rate_oc, n_oc = _hit_rate(pos, np.nan_to_num(c[1:] - o[1:]))
    rate, n = (rate_cc, n_cc) if rate_cc >= rate_oc else (rate_oc, n_oc)
    z = (rate - 0.5) * 2.0 * float(np.sqrt(n)) if n else 0.0
    if n < min_active:
        status = "skip"
    elif rate >= max_hit_rate:
        status = "fail" if z >= min_z else "warn"
    else:
        status = "pass"
    return {
        "status": status,
        "hit_rate": rate,
        "hit_rate_close_to_close": rate_cc,
        "hit_rate_next_bar_body": rate_oc,
        "active_bars": n,
        "z_score": float(z),
        "max_hit_rate": float(max_hit_rate),
        "min_z": float(min_z),
    }


__all__ = [
    "implausible_accuracy",
    "mirror_future",
    "probe_determinism",
    "probe_perturbation",
    "probe_truncation",
]
