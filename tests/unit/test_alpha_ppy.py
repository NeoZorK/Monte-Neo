"""Periods per year of an alpha panel are measured from the dates, like the implementability checks."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from monte_neo.alpha.executable import net_deflated_sharpe_row
from monte_neo.alpha.implementability_common import ann_sharpe
from monte_neo.alpha.implementability_common import periods_per_year as impl_ppy
from monte_neo.alpha.panel import Panel
from monte_neo.alpha.robustness_common import periods_per_year as robust_ppy


def _panel(dates: pd.DatetimeIndex) -> Panel:
    n = len(dates)
    rng = np.random.default_rng(0)
    close = 100 + rng.random((n, 3))
    return Panel(dates=dates, symbols=["A", "B", "C"], close=close, scores=rng.standard_normal((n, 3)))


def test_daily_seven_days_a_week_is_365() -> None:
    p = _panel(pd.date_range("2022-01-01", periods=730, freq="D"))
    assert p.periods_per_year == 365.0


def test_weekday_only_is_252() -> None:
    p = _panel(pd.bdate_range("2021-01-01", periods=780))
    assert p.periods_per_year == 252.0


@pytest.mark.parametrize("bars", [5, 15, 22, 24, 30, 60])
def test_short_weekday_sample_stays_252(bars: int) -> None:
    assert _panel(pd.bdate_range("2024-01-01", periods=bars)).periods_per_year == 252.0


@pytest.mark.parametrize("bars", [10, 25, 31, 60])
def test_short_seven_day_sample_is_365(bars: int) -> None:
    assert _panel(pd.date_range("2024-01-01", periods=bars, freq="D")).periods_per_year == 365.0


def test_weekday_bars_stamped_in_a_far_timezone_stay_252() -> None:
    dates = pd.bdate_range("2024-01-01", periods=20, tz="Asia/Tokyo").tz_convert("UTC")
    assert _panel(dates).periods_per_year == 252.0


def test_intraday_stock_bars_do_not_count_nights_and_weekends() -> None:
    days = pd.bdate_range("2023-01-02", periods=250)
    dates = pd.DatetimeIndex([d + pd.Timedelta(hours=h) for d in days for h in range(14, 21)])
    assert _panel(dates).periods_per_year == pytest.approx(7 * 261, rel=0.02)


def test_weekly_bars_keep_the_measured_value() -> None:
    assert _panel(pd.date_range("2020-01-03", periods=150, freq="W-FRI")).periods_per_year == pytest.approx(52.18, rel=0.01)


def test_hourly_bars_are_not_252() -> None:
    p = _panel(pd.date_range("2022-01-01", periods=24 * 90, freq="h"))
    assert p.periods_per_year == pytest.approx(365.25 * 24, rel=0.01)


def test_all_paths_agree() -> None:
    p = _panel(pd.date_range("2022-01-01", periods=500, freq="D"))
    assert p.periods_per_year == impl_ppy(p.dates) == robust_ppy(p)


def test_deflated_sharpe_row_uses_implementability_convention() -> None:
    dates = pd.date_range("2022-01-01", periods=730, freq="D")
    p = _panel(dates)
    net = np.random.default_rng(1).normal(0.0008, 0.01, len(dates))
    row = net_deflated_sharpe_row(net, 1, p.periods_per_year, "costs")
    assert row["details"]["sharpe_annualized"] == pytest.approx(ann_sharpe(net, impl_ppy(dates)), rel=1e-6)
