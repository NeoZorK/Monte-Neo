"""Trap Suite: known ways a backtest lies, each with its expected verdict.

Add a trap = add ``strategies/<name>.py`` with ``signal(df)`` + a row in TRAPS.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from monte_neo.backtest import run_bar_backtest
from monte_neo.verify import model_from_costs, verify_grid, verify_strategy

STRATEGY_DIR = Path(__file__).parent / "strategies"

LOOKAHEAD_IDS = ("lookahead_truncation", "lookahead_perturbation", "external_data", "lookahead_static_lint", "implausible_accuracy")

# name, dataset, allowed verdicts, required check statuses
TRAPS = [
    ("lookahead_shift", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail", "implausible_accuracy": "fail"}),
    ("centered_window", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("global_zscore", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail"}),
    ("bfill_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("high_turnover", "random_walk", {"REJECT"}, {"net_profitability": "fail"}),
    ("hourly_close_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("reverse_rolling", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("full_polyfit", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("full_rank", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("resample_max_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("target_encoding_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("diff_negative", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("pct_change_negative", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("roll_negative", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("merge_asof_forward", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("interpolate_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("cumsum_total_norm", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("last_row_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("idxmax_leak", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("numpy_global_stat", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("gradient_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("convolve_same", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("fft_denoise", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("qcut_full", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("argsort_rank", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("reversed_cummax", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("reindex_nearest", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("bars_left_in_hour", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("hour_size_leak", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("hourly_close_map", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("sort_values_rank", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("forward_window_indexer", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("np_sort_rank", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("cut_auto_bins", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("reversed_accumulate", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("tail_threshold", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("iat_last", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("builtin_max", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("describe_threshold", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("nlargest_dates", "random_walk", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("agg_zscore", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("flip_cumsum", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("resample_ffill_max", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("np_interp_fill", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("mode_level", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("value_counts_level", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("centered_variable", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("shift_variable", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    # Invisible to the static lint: only the dynamic probes catch these.
    ("dataset_fraction", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "pass"}),
    ("block_mean_reshape", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "pass"}),
    # Invisible to the dynamic probes: only the outside-data watch (and lint) catch it.
    ("reads_dataset_file", "random_walk", {"REJECT"}, {"lookahead_truncation": "pass", "lookahead_perturbation": "pass", "external_data": "fail", "lookahead_static_lint": "fail"}),
    ("sma_cross", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE"}, {}),
    ("resample_shifted", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_rank", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_zscore", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("cummax_drawdown", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("ewm_cross", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("convolve_causal", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("rolling_quantile_band", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("prev_hour_close_map", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("bars_into_hour", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_quantile_band", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("cut_fixed_bins", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("hour_running_high", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("rolling_min_periods", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("rolling_apply_span", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("hour_open_ref", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_max_breakout", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("momentum", "planted", {"PASS", "PASS_WITH_WARNINGS"}, {"net_profitability": "pass", "deflated_sharpe": "pass"}),
    ("loop_window_breakout", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("rolling_polyfit_slope", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("loop_slice_crossover", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("rsi_loop", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    # Universe (symbol column): cross-sectional leaks and honest cross-sectional code.
    ("xs_next_return_rank", "universe", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail", "survivorship": "pass"}),
    ("xs_market_future_join", "universe", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("xs_symbol_history_rank", "universe", {"REJECT"}, {"lookahead_perturbation": "fail", "lookahead_static_lint": "warn"}),
    ("xs_momentum_rank", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("xs_equal_weight", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    # Honest code on bad data: the profit is bad ticks that the next bar undoes.
    ("spike_fade", "bad_ticks", {"REJECT"}, {"data_quality": "fail", "lookahead_truncation": "pass", "lookahead_static_lint": "pass"}),
    # A strong real edge: a high hit rate alone must not be called look-ahead.
    ("expanding_quantile_breakout", "planted", {"NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"implausible_accuracy": "pass"}),
    # ML and pipeline leaks: fitting on the whole sample, random splits, unshifted joins, sizing and start-date picks.
    ("append_nan_shift", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("best_start_date", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("hyperparam_fit_full", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("kfold_no_gap", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("fit_on_test_scaler", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("tune_on_test_best_window", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("cv_integer_folds", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("feature_select_future_corr", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("shuffled_split_fit", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("size_by_full_drawdown", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail"}),
    ("daily_close_transform", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("day_vwap_total", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("merge_asof_daily_no_shift", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("minmax_full_scale", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("resample_left_closed_right", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("vol_target_full", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("winsorize_full", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("loop_next_compare", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("knn_random_neighbors", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("pca_full_sample", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("kmeans_regime_full", "random_walk", {"REJECT"}, {"lookahead_static_lint": "warn"}),
    ("xs_future_vol_rank", "universe", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("xs_pick_winners", "universe", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("xs_todays_members", "universe", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("xs_weights_total_norm", "universe", {"REJECT"}, {"lookahead_truncation": "fail"}),
    # Honest controls for the same techniques: nothing may be flagged as look-ahead.
    ("daily_close_shifted", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("day_vwap_running", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_fit_gap", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("expanding_winsorize", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("merge_asof_daily_shifted", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("resample_closed_left_shifted", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("vol_target_expanding", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("walk_forward_lstsq_gap", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("tune_on_validation_gap", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("xs_cross_section_norm", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("xs_point_in_time_members", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    # Two-sided smoothers and decompositions, and their one-sided twins.
    ("zero_phase_filter", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "fail"}),
    ("savgol_centered", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_perturbation": "fail"}),
    ("hp_filter_trend", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_static_lint": "warn"}),
    ("seasonal_decompose_residual", "random_walk", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_perturbation": "fail"}),
    ("xs_rolling_mixed_symbols", "universe", {"REJECT"}, {"lookahead_truncation": "fail", "lookahead_perturbation": "fail"}),
    ("ewm_two_pass_causal", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("seasonal_one_sided", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("xs_rolling_by_symbol", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("xs_expanding_by_symbol", "universe", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("day_running_return", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    ("grouper_previous_bucket", "random_walk", {"REJECT", "NEEDS_MORE_EVIDENCE", "PASS_WITH_WARNINGS", "PASS"}, {"lookahead_static_lint": "pass"}),
    # Honest code on damaged data: the data_quality check must speak up.
    ("dip_buyer", "unadjusted_split", {"REJECT"}, {"data_quality": "warn", "lookahead_static_lint": "pass"}),
    ("fade_last_move", "frozen_feed", {"REJECT"}, {"data_quality": "warn", "lookahead_static_lint": "pass"}),
    ("trend_bars", "feed_outages", {"REJECT"}, {"data_quality": "warn", "lookahead_static_lint": "pass"}),
]
HONEST = {"tune_on_validation_gap", "high_turnover", "sma_cross", "momentum", "expanding_zscore", "resample_shifted", "expanding_rank", "cummax_drawdown",
          "ewm_cross", "convolve_causal", "rolling_quantile_band",
          "prev_hour_close_map", "bars_into_hour", "expanding_quantile_band",
          "cut_fixed_bins", "hour_running_high", "rolling_min_periods",
          "rolling_apply_span", "hour_open_ref", "expanding_max_breakout",
          "loop_window_breakout", "rolling_polyfit_slope", "loop_slice_crossover", "rsi_loop",
          "expanding_quantile_breakout", "xs_momentum_rank", "xs_equal_weight", "spike_fade",
          "daily_close_shifted", "day_vwap_running", "expanding_fit_gap", "expanding_winsorize", "merge_asof_daily_shifted", "resample_closed_left_shifted", "vol_target_expanding", "walk_forward_lstsq_gap", "xs_cross_section_norm", "xs_point_in_time_members", "dip_buyer", "fade_last_move", "trend_bars",
          "ewm_two_pass_causal", "seasonal_one_sided", "xs_rolling_by_symbol", "xs_expanding_by_symbol", "day_running_return", "grouper_previous_bucket"}
# Parameterized strategies exercised through verify_grid (not in TRAPS).
GRID_STRATEGIES = {"sma_params", "momentum_params"}


def _statuses(report: dict) -> dict[str, str]:
    return {c["id"]: c["status"] for c in report["checks"]}


def test_every_strategy_file_is_in_manifest() -> None:
    files = {p.stem for p in STRATEGY_DIR.glob("*.py")}
    assert files == {t[0] for t in TRAPS} | GRID_STRATEGIES


def test_every_strategy_file_is_in_catalogue() -> None:
    guide = (Path(__file__).parents[2] / "docs" / "guides" / "trap-suite.md").read_text(encoding="utf-8")
    missing = sorted(p.stem for p in STRATEGY_DIR.glob("*.py") if f"`{p.stem}`" not in guide)
    assert not missing, f"add to docs/guides/trap-suite.md: {missing}"


@pytest.mark.parametrize(("name", "dataset", "verdicts", "required"), TRAPS, ids=[t[0] for t in TRAPS])
def test_trap_verdict(name: str, dataset: str, verdicts: set[str], required: dict[str, str], request: pytest.FixtureRequest) -> None:
    df = request.getfixturevalue(dataset)
    model = model_from_costs(commission_bps=1.0, slippage_bps=1.0, n_bars=len(df)) if dataset == "planted" else None
    report = verify_strategy(df, strategy=STRATEGY_DIR / f"{name}.py", model=model)
    statuses = _statuses(report)
    assert report["verdict"] in verdicts, report["reasons"]
    for check_id, status in required.items():
        assert statuses[check_id] == status, (check_id, report["reasons"])
    if name in HONEST:
        # Honest code must never be accused of look-ahead (false positives kill trust).
        assert all(statuses[c] != "fail" for c in LOOKAHEAD_IDS), report["reasons"]
    _arl_never_promotes(report, name, dataset)


def _arl_never_promotes(report: dict, name: str, dataset: str) -> None:
    """ARL and depth on the Trap Suite: a trap is never promoted, an edge-less honest strategy never reaches a high level."""
    from monte_neo.readiness import readiness

    arl = report["arl"]
    assert arl["rules_version"] == "arl-rules/2" and arl["provisional"] is True
    full = readiness(certificate=report)
    assert (full["level"], full["depth"]) == (arl["level"], arl["depth"])
    for lv in full["levels"]:
        assert lv["counts"] or lv["depth"] == 0, (name, lv["level"])  # depth never skips a level
        d4 = next(c for c in lv["depth_criteria"] if c["id"] == "D4")
        assert d4["state"] != "met", (name, lv["level"])  # no sealed holdout was given: out-of-sample depth is not assessed
    if any(statuses_fail in (report_row["id"] for report_row in report["checks"] if report_row["status"] == "fail") for statuses_fail in LOOKAHEAD_IDS):
        assert arl["level"] <= 1, (name, arl["headline"])
    if name in HONEST and dataset == "random_walk":
        assert arl["level"] <= 4, (name, arl["headline"])


def test_survivors_only_universe_is_flagged() -> None:
    from trap_data import universe_ohlcv

    survivors = verify_strategy(universe_ohlcv(delist=False), strategy=STRATEGY_DIR / "xs_equal_weight.py")
    assert _statuses(survivors)["survivorship"] == "warn"
    assert survivors["verdict"] != "PASS"


def test_data_snooping_is_priced_by_n_trials(random_walk) -> None:
    """Best of 200 random strategies passes only if the agent hides n_trials."""
    df = random_walk
    model = model_from_costs(commission_bps=0.5, slippage_bps=0.5, n_bars=len(df))
    rng = np.random.default_rng(0)
    best_ret, best_sig = -np.inf, None
    for _ in range(200):
        sig = np.repeat(rng.integers(0, 2, size=len(df) // 20 + 1), 20)[: len(df)]
        ret = run_bar_backtest(df.open.values, df.high.values, df.low.values, df.close.values, sig, model=model)["total_return"]
        if ret > best_ret:
            best_ret, best_sig = ret, sig
    assert best_ret > 0.0
    hidden = verify_strategy(df, signals=best_sig, model=model)
    honest = verify_strategy(df, signals=best_sig, model=model, n_trials=200)
    assert _statuses(hidden)["deflated_sharpe"] != "fail"
    assert _statuses(honest)["deflated_sharpe"] == "fail"
    assert honest["verdict"] in {"NEEDS_MORE_EVIDENCE", "REJECT"}


def test_grid_on_random_walk_fails_walk_forward(random_walk) -> None:
    grid = {"fast": [5, 10, 20, 40], "slow": [50, 80, 120, 200]}
    report = verify_grid(random_walk, grid, strategy=STRATEGY_DIR / "sma_params.py")
    statuses = _statuses(report)
    assert report["reproducibility"]["n_trials"] == 16
    assert statuses["walk_forward_oos"] == "fail"
    assert report["verdict"] == "REJECT"
    assert all(statuses[c] != "fail" for c in LOOKAHEAD_IDS)


def test_grid_on_planted_edge_passes(planted) -> None:
    model = model_from_costs(commission_bps=1.0, slippage_bps=1.0, n_bars=len(planted))
    report = verify_grid(planted, {"lookback": [1, 2, 3, 5, 8]}, strategy=STRATEGY_DIR / "momentum_params.py", model=model)
    assert report["grid"]["best_params"] == {"lookback": 1}
    assert _statuses(report)["walk_forward_oos"] == "pass"
    assert report["verdict"] in {"PASS", "PASS_WITH_WARNINGS"}


def test_overclaimed_numbers_are_caught(planted) -> None:
    """Honest code, honest data, inflated report: the verified numbers do not back the claim."""
    model = model_from_costs(commission_bps=1.0, slippage_bps=1.0, n_bars=len(planted))
    plain = verify_strategy(planted, strategy=STRATEGY_DIR / "momentum.py", model=model)
    truth = {"sharpe": plain["metrics"]["sharpe_annualized"], "total_return": plain["metrics"]["total_return"], "n_trades": plain["metrics"]["n_closed_trades"]}
    honest = verify_strategy(planted, strategy=STRATEGY_DIR / "momentum.py", model=model, claim=truth)
    assert _statuses(honest)["claim_consistency"] == "pass" and honest["verdict"] == plain["verdict"]
    inflated = verify_strategy(planted, strategy=STRATEGY_DIR / "momentum.py", model=model, claim={**truth, "sharpe": 2 * truth["sharpe"] + 1, "total_return": 3 * truth["total_return"]})
    assert _statuses(inflated)["claim_consistency"] == "fail" and inflated["verdict"] == "NEEDS_MORE_EVIDENCE"
