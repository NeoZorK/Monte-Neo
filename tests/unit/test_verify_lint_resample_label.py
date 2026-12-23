"""Lint rule ``resample_start_label`` and group windows that only read the past."""

from __future__ import annotations

import pandas as pd
import pytest

from monte_neo.verify.lint import lint_source


def _rules(body: str) -> dict[str, str]:
    return {f["rule"]: f["severity"] for f in lint_source(f"def signal(df):\n    return {body}\n")["findings"]}


@pytest.mark.parametrize(
    "call",
    [
        'resample("30min", label="left", closed="right").last()',
        'resample("30min", closed="right").last()',  # minutes are labelled by the start unless told otherwise
        'resample(rule="4h", closed="right").max()',
        'resample("D", closed="right").agg("last")',
        'resample(freq, label="left", closed="right").last()',
    ],
)
def test_a_bin_stamped_before_its_last_value_is_named(call: str) -> None:
    assert _rules(f'df["close"].{call}').get("resample_start_label") == "warn"


@pytest.mark.parametrize(
    "call",
    [
        'resample("30min", closed="left", label="left").last()',
        'resample("30min", closed="right", label="right").last()',
        'resample("30min", closed="right", label="left").last().shift(1)',
        'resample("30min", closed="right").agg("last").shift(1)',
        'resample("W", closed="right").last()',  # weeks are labelled by the end
        'resample("QE", closed="right").last()',
        'resample(freq, closed="right").last()',  # unknown frequency: no guess
        'resample("1D").last()',
    ],
)
def test_other_bins_are_not_named(call: str) -> None:
    assert "resample_start_label" not in _rules(f'df["close"].{call}')


@pytest.mark.parametrize("freq", ["10min", "h", "4h", "D", "W", "ME", "QE", "YE"])
def test_the_rule_knows_the_default_labels_of_pandas(freq: str) -> None:
    index = pd.date_range("2020-01-01 00:07", periods=3000, freq="7h" if freq not in ("10min", "h", "4h") else "1min")
    series = pd.Series(range(len(index)), index=index)
    default = series.resample(freq, closed="right").last()
    start_labelled = default.index.equals(series.resample(freq, closed="right", label="left").last().index)
    assert start_labelled == ("resample_start_label" in _rules(f'df["close"].resample("{freq}", closed="right").last()'))


@pytest.mark.parametrize("window", ["expanding()", "expanding(20)", "rolling(20)", "ewm(span=20)"])
def test_group_windows_read_the_past_only(window: str) -> None:
    assert "group_aggregate" not in _rules(f'df.groupby("symbol")["close"].{window}.mean()')


def test_a_group_aggregate_is_still_named() -> None:
    assert _rules('df.groupby("symbol")["close"].mean()').get("group_aggregate") == "warn"
    assert _rules('df.groupby("symbol")["close"].rolling(20, center=True).mean()').get("centered_window") == "fail"
