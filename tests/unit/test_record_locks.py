"""Records written by several processes at once stay one chain, and a decision is taken together with its entry."""

from __future__ import annotations

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from monte_neo.verify import oracle as oracle_mod
from monte_neo.verify import sealed_holdout as sealed_mod
from monte_neo.verify.chainlog import ChainLog
from monte_neo.verify.oracle import HoldoutOracle
from monte_neo.verify.register import Registry
from monte_neo.verify.sealed_holdout import SealedHoldout

WRITER = """
import sys
from monte_neo.verify.register import Registry
for i in range(int(sys.argv[3])):
    Registry(sys.argv[1]).register(f"writer {sys.argv[2]} hypothesis {i}")
"""


def _frame(n: int = 400) -> pd.DataFrame:
    close = 100 * np.exp(np.cumsum(np.random.default_rng(3).normal(0, 0.01, n)))
    return pd.DataFrame({"timestamp": pd.date_range("2020-01-01", periods=n), "open": close, "high": close, "low": close, "close": close})


def test_parallel_processes_keep_the_registrations_intact(tmp_path: Path) -> None:
    path, writers, each = tmp_path / "registrations.jsonl", 4, 10
    procs = [subprocess.Popen([sys.executable, "-c", WRITER, str(path), str(w), str(each)], stderr=subprocess.PIPE) for w in range(writers)]
    errors = [p.communicate(timeout=120)[1].decode() for p in procs]
    assert [p.returncode for p in procs] == [0] * writers, errors
    log = ChainLog(path)
    assert log.check() == {"ok": True, "entries": writers * each, "problem": None}
    assert [e["seq"] for e in log.entries()] == list(range(1, writers * each + 1))
    assert Registry(path).register("one more")["seq"] == writers * each + 1


def test_a_broken_chain_is_still_refused_and_the_lock_is_released(tmp_path: Path) -> None:
    log = ChainLog(tmp_path / "log.jsonl")
    log.append({"a": 1})
    log.path.write_text(log.path.read_text(encoding="utf-8").replace('"a": 1', '"a": 2'), encoding="utf-8")
    for _ in range(2):
        with pytest.raises(ValueError, match="not intact"):
            log.append({"a": 3})
    with log.lock(timeout=0.5):
        pass


def test_parallel_oracle_queries_cannot_overspend_the_budget(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    df, path = _frame(), tmp_path / "oracle.jsonl"
    HoldoutOracle(path).init(df, budget=1, threshold=1e-6, sigma=0.0)
    real = oracle_mod.annualized_sharpe

    def slow(*args: object) -> float:
        time.sleep(0.05)
        return real(*args)  # type: ignore[arg-type]

    monkeypatch.setattr(oracle_mod, "annualized_sharpe", slow)

    def ask(k: int) -> str:
        pos = np.sign(np.sin(np.arange(len(df)) / (3 + k)))
        try:
            HoldoutOracle(path).query(df, lambda d: pos[: len(d)], source=f"def signal(df):\n    return {k}\n")
            return "answered"
        except ValueError as exc:
            return str(exc)

    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(ask, range(4)))
    assert answers.count("answered") == 1, answers
    assert HoldoutOracle(path).status()["budget_left"] == 0


def test_only_one_parallel_freeze_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    df, path = _frame(), tmp_path / "holdout.jsonl"
    real = sealed_mod._data_id
    monkeypatch.setattr(sealed_mod, "_data_id", lambda d: (time.sleep(0.05), real(d))[1])

    def freeze(k: int) -> bool:
        try:
            SealedHoldout(path).freeze(df, f"def signal(df):\n    return {k}\n")
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(3) as pool:
        won = list(pool.map(freeze, range(3)))
    assert won.count(True) == 1
    assert ChainLog(path).check()["entries"] == 1
