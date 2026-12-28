"""The look-ahead probes of ``verify_strategy``, run on the bars a strategy reads in a quote run.

``arrival_lookahead`` asks whether the profit survives the *time* data arrived. It cannot see a strategy that reads the
*future* of its own bars (``shift(-1)``): that leak exists on every clock. The truncation and perturbation probes, the static
lint and the other look-ahead checks of :func:`monte_neo.verify.verify_strategy` find it, so a quote run reuses them on the
arrival-clock bars (every feed, with the alias prefixes the strategy reads).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from monte_neo.backtest.model import ExecutionModel
from monte_neo.verify.ingest import SignalFn
from monte_neo.verify.verdict import verify_strategy

_ONE_FEED = ("open", "high", "low", "close", "volume")


def lookahead_rows(
    info: dict[str, np.ndarray], fn: SignalFn, source: str | None, model: ExecutionModel, positions: str
) -> list[dict[str, Any]]:
    """The ``lookahead`` check rows of a normal verification of the strategy on ``info`` (the bars it reads)."""
    names = list(info)

    def with_feed_names(df: pd.DataFrame) -> Any:
        # The OHLCV loader lower-cases column names; a feed column (LEAD_SIM_close) must keep the name the strategy uses.
        return fn(df.set_axis([*names, *df.columns[len(names) :]], axis=1))

    report = verify_strategy(pd.DataFrame(dict(info)), signal_fn=with_feed_names, source=source, model=model, n_trials=1, positions=positions)
    checks = [c for c in report["checks"] if c["category"] == "lookahead"]
    return [_leader_may_predict(c) if len(names) > len(_ONE_FEED) else c for c in checks]


def _leader_may_predict(row: dict[str, Any]) -> dict[str, Any]:
    """With other feeds a high hit rate is not proof of a leak: a venue that moves first predicts the one that follows."""
    if row["id"] != "implausible_accuracy" or row["status"] != "fail":
        return row
    return {**row, "status": "warn", "summary": f"{row['summary']}; a leading feed can explain it, so check that its timestamps are right"}


__all__ = ["lookahead_rows"]
