"""Agent-facing verifier tools (plain functions; the MCP server only registers them).

Every tool takes file paths (what coding agents already have on disk) and
returns strict-JSON dictionaries.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from monte_neo._paths import strategy_file
from monte_neo._version import __version__

SERVER_INSTRUCTIONS = (
    "Monte-Neo is an independent verifier for trading-strategy backtests. "
    "Before you claim a strategy is profitable, call verify_strategy with the OHLCV file and either "
    "the positions file or the strategy .py file (a signal(df) function). Pass n_trials = how many "
    "variants you tried, or call verify_grid with your parameter grid so the verifier counts them. "
    "Treat REJECT as a bug in the backtest, fix what next_actions says and re-verify. "
    "Report the verdict and certificate_id to the user instead of your own backtest numbers. "
    "If you already have numbers you plan to report, pass them as claim (sharpe, total_return, max_drawdown, "
    "n_trades): a claim better than the verified result fails the claim_consistency check. "
    "For intraday strategies on bid/ask quotes call verify_quotes: it checks whether the profit survives the "
    "time the quotes really arrived (stamp + latency). "
    "If another engine produced the result and exported its fills, call audit_fills: it checks whether those prices could be had. "
    "Every answer has a disclaimer field: when you present a result, tell the user it is not investment advice."
)


def _model(
    ohlcv_path: str, commission_bps: float, slippage_bps: float, side_mode: str | None, warmup_bars: int | None,
    signals_path: str | None, funding_bps_per_bar: float = 0.0, borrow_bps_per_bar: float = 0.0,
    sl_pct: float = 0.0, tp_pct: float = 0.0, trail_pct: float = 0.0,
) -> tuple[Any, Any]:
    from monte_neo.verify import load_ohlcv, load_signals, model_from_costs
    from monte_neo.verify.market import bar_count

    df = load_ohlcv(ohlcv_path)
    if side_mode is None:
        has_short = signals_path is not None and bool((load_signals(signals_path) < 0).any())
        side_mode = "long_short" if (has_short or signals_path is None) else "long_flat"
    model = model_from_costs(
        commission_bps=commission_bps,
        slippage_bps=slippage_bps,
        side_mode=side_mode,
        warmup_bars=warmup_bars,
        n_bars=bar_count(df),
        funding_bps_per_bar=funding_bps_per_bar,
        borrow_bps_per_bar=borrow_bps_per_bar,
        sl_pct=sl_pct,
        tp_pct=tp_pct,
        trail_pct=trail_pct,
    )
    return df, model


def _strategy(strategy_path: str, df: Any, market: Any, timeout: float | None, jobs: int, isolate: bool) -> tuple[Any, str, Any]:
    """(signal function or worker runner, source text, runner to close or None)."""
    from monte_neo.verify.ingest import load_signal_fn
    from monte_neo.verify.limits import read_source
    from monte_neo.verify.verdict import _runner_for

    runner = _runner_for(strategy_path, market, df, jobs, timeout, isolate)
    if runner is not None:
        return runner, read_source(runner.path), runner
    fn, source = load_signal_fn(strategy_path)
    return fn, source, None


def _compact(report: dict[str, Any]) -> dict[str, Any]:
    """Keep details only for failing / warning checks and drop chart series (saves agent context)."""
    out = dict(report)
    out.pop("series", None)
    out["checks"] = [
        c if c["status"] in ("fail", "warn") else {k: v for k, v in c.items() if k != "details"}
        for c in report["checks"]
    ]
    return out


def verify_strategy(
    ohlcv_path: str,
    signals_path: str | None = None,
    strategy_path: str | None = None,
    n_trials: int | None = None,
    commission_bps: float = 5.0,
    slippage_bps: float = 5.0,
    side_mode: str | None = None,
    warmup_bars: int | None = None,
    positions: str = "auto",
    timeout: float = 300.0,
    jobs: int = 1,
    isolate: bool = False,
    claim: dict[str, Any] | str | None = None,
    funding_bps_per_bar: float = 0.0,
    borrow_bps_per_bar: float = 0.0,
    sl_pct: float = 0.0,
    tp_pct: float = 0.0,
    trail_pct: float = 0.0,
    symbol_costs: dict[str, Any] | str | None = None,
    compact: bool = True,
    ledger: bool = False,
    repaint: str = "auto",
    signal_timing: str = "close",
    registration: str | None = None,
    policy_path: str | None = None,
    trials_from: str | None = None,
    model_cutoff: str | None = None,
    events_path: str | None = None,
    events_delay: float = 0.0,
) -> dict[str, Any]:
    """Verify a strategy backtest and return a strategy-verdict/1 certificate.

    Args:
        ohlcv_path: CSV/Parquet with open, high, low, close (optional timestamp).
        signals_path: Positions per bar (+1 long, 0 flat, -1 short, or weights in [-1, 1]) as CSV/Parquet/NPY.
        strategy_path: Python file 'path.py[:func]' defining func(df) -> positions.
            Enables look-ahead probes and static lint. Runs with your permissions.
        n_trials: Number of variants tried before choosing this one (selection bias).
        ledger: Count the variants tried on this data in .monte-neo/ledger.jsonl (hash-chained); the larger of the
            count and n_trials deflates the Sharpe. Turn it on when you try several variants.
        commission_bps: Commission per side in basis points.
        slippage_bps: Slippage per side in basis points.
        side_mode: 'long_flat' or 'long_short' (default inferred).
        warmup_bars: Bars skipped before trading (default min(60, n/10)).
        positions: 'sign' (+1/0/-1), 'weight' (fraction of equity in [-1, 1]) or 'auto'
            (weights when all values are in [-1, 1] and some are fractional).
        timeout: Seconds allowed per signal() call; the strategy runs in a worker process.
        jobs: Worker processes for the probe calls (raise for slow strategies).
        isolate: Block network, subprocesses and file writes for the strategy.
        claim: What was claimed, e.g. {"sharpe": 2.1, "total_return": 0.85, "max_drawdown": 0.12,
            "n_trades": 300} (or a JSON file path): a claim better than the verified result fails.
        funding_bps_per_bar: Funding on every open position, bps of its value per bar (default 0).
        borrow_bps_per_bar: Borrow fee on short positions only, bps of their value per bar (default 0).
        sl_pct: Stop-loss in percent of the entry price, tested inside each bar (default 0 = off).
        tp_pct: Take-profit in percent of the entry price (default 0 = off).
        trail_pct: Trailing stop in percent from the best price since entry (default 0 = off).
        symbol_costs: Universes only: costs by symbol, e.g. {"AAA": {"commission_bps": 2, "slippage_bps": 1}, "default": {"slippage_bps": 10}}
            (or a JSON file path). A symbol takes its own values, then "default", then the uniform costs above.
        repaint: 'off', 'auto' or 'strict': how densely to check that a signal never changes after it was shown (history)
            and while the bar forms. A signal that changes after it was shown fails.
        signal_timing: 'close' (default) or 'open': 'open' declares the signal known at the bar's open; one that needs the
            bar's own prices fails.
        registration: Id of a pre-registered hypothesis (register_hypothesis); the certificate says whether it protects the result.
        policy_path: TOML file with the institution's thresholds (monte-neo policy init); a breach shows in the policy row.
        trials_from: Count variants already tried in a tracker, offline: mlflow:PATH[:EXPERIMENT],
            optuna:sqlite:///study.db[:STUDY], wandb:export.csv, csv:trials.csv or ledger:PATH (the largest count is used).
        model_cutoff: 'YYYY-MM' training cutoff of an LLM or foundation model the strategy uses: the edge must survive it.
        events_path: Events (published_at, optional event_time and symbol, value columns): joined by publication time
            as ev_<column> columns the strategy reads; with event_time the leaky join is priced (pit_events).
        events_delay: Seconds after publication before an event is usable.
    A strategy file may define fit(train) and predict(model, df) instead of signal(df): the verifier then refits the
    model only on the past (walk-forward) and compares with the whole-file fit (ml_refit_gap).
        compact: Drop details of passing checks to keep the response short.
    """
    from monte_neo.verify import verify_strategy as _verify

    if not signals_path and not strategy_path:
        return {"error": "provide signals_path or strategy_path"}
    df, model = _model(
        ohlcv_path, commission_bps, slippage_bps, side_mode, warmup_bars, signals_path, funding_bps_per_bar, borrow_bps_per_bar,
        sl_pct, tp_pct, trail_pct,
    )
    runs = {"timeout": timeout, "jobs": jobs, "isolate": isolate} if strategy_path else {}
    extra_checks = None
    if trials_from:
        from monte_neo.verify.trials_import import trials_for_verify

        n_trials, row = trials_for_verify(trials_from, n_trials)
        extra_checks = [row]
    report = _verify(
        df, signals=signals_path, strategy=strategy_path, model=model, n_trials=n_trials, positions=positions, claim=claim,
        symbol_costs=symbol_costs, ledger=ledger or None, repaint=repaint, signal_timing=signal_timing, registration=registration,
        policy=policy_path, model_cutoff=model_cutoff, extra_checks=extra_checks, events=events_path,
        events_delay=events_delay, **runs
    )
    return _compact(report) if compact else report


def verify_grid(
    ohlcv_path: str,
    strategy_path: str,
    grid: dict[str, list[Any]],
    commission_bps: float = 5.0,
    slippage_bps: float = 5.0,
    side_mode: str | None = None,
    folds: int = 4,
    positions: str = "auto",
    timeout: float = 300.0,
    jobs: int = 1,
    isolate: bool = False,
    claim: dict[str, Any] | str | None = None,
    funding_bps_per_bar: float = 0.0,
    borrow_bps_per_bar: float = 0.0,
    sl_pct: float = 0.0,
    tp_pct: float = 0.0,
    trail_pct: float = 0.0,
    symbol_costs: dict[str, Any] | str | None = None,
    compact: bool = True,
) -> dict[str, Any]:
    """Run the parameter search inside the verifier and verify the best combo.

    Prefer this over verify_strategy when you tuned parameters: n_trials and the
    spread of trial Sharpes are measured instead of declared, and an anchored
    walk-forward scores re-selected parameters out of sample.

    Args:
        ohlcv_path: CSV/Parquet with open, high, low, close.
        strategy_path: Python file 'path.py[:func]' defining func(df, **params) -> positions.
        grid: Parameter grid, e.g. {"fast": [10, 20], "slow": [50, 100]} (max 512 combos).
        commission_bps: Commission per side in basis points.
        slippage_bps: Slippage per side in basis points.
        side_mode: 'long_flat' or 'long_short' (default long_short).
        folds: Walk-forward folds.
        positions: 'sign', 'weight' or 'auto' (see verify_strategy).
        timeout: Seconds allowed per signal() call; the strategy runs in worker processes.
        jobs: Worker processes (the grid's combos run in parallel).
        isolate: Block network, subprocesses and file writes for the strategy.
        claim: What was claimed (see verify_strategy); compared with the verified result.
        funding_bps_per_bar: Funding on every open position, bps of its value per bar (default 0).
        borrow_bps_per_bar: Borrow fee on short positions only, bps of their value per bar (default 0).
        sl_pct: Stop-loss in percent of the entry price, tested inside each bar (default 0 = off).
        tp_pct: Take-profit in percent of the entry price (default 0 = off).
        trail_pct: Trailing stop in percent from the best price since entry (default 0 = off).
        symbol_costs: Universes only: costs by symbol, e.g. {"AAA": {"commission_bps": 2, "slippage_bps": 1}, "default": {"slippage_bps": 10}}
            (or a JSON file path). A symbol takes its own values, then "default", then the uniform costs above.
        compact: Drop details of passing checks to keep the response short.
    """
    from monte_neo.verify import verify_grid as _verify_grid

    df, model = _model(
        ohlcv_path, commission_bps, slippage_bps, side_mode, None, None, funding_bps_per_bar, borrow_bps_per_bar, sl_pct, tp_pct, trail_pct
    )
    report = _verify_grid(
        df, grid, strategy=strategy_path, model=model, folds=folds, positions=positions,
        timeout=timeout, jobs=jobs, isolate=isolate, claim=claim, symbol_costs=symbol_costs,
    )
    return _compact(report) if compact else report


def recheck_certificate(
    certificate_path: str,
    ohlcv_path: str | None = None,
    signals_path: str | None = None,
    strategy_path: str | None = None,
    timeout: float = 300.0,
    isolate: bool = False,
    quotes_path: str | None = None,
) -> dict[str, Any]:
    """Reproduce a strategy-verdict/1 certificate from its original inputs.

    Args:
        certificate_path: JSON certificate written by verify (--out) or returned by a tool.
        ohlcv_path: The same OHLCV file that was verified (not for a quote certificate).
        signals_path: The same positions file (or use strategy_path).
        strategy_path: The same strategy file that was verified.
        timeout: Seconds allowed per signal() call; the strategy runs in a worker process.
        isolate: Block network, subprocesses and file writes for the strategy.
        quotes_path: The same quotes file, for a certificate issued by verify_quotes (needs strategy_path).
    """
    from monte_neo.verify import recheck_certificate as _recheck
    from monte_neo.verify import to_jsonable

    if quotes_path:
        from monte_neo.verify.quotes_verdict import recheck_quotes

        if not strategy_path:
            return {"error": "provide strategy_path with quotes_path"}
        return to_jsonable(recheck_quotes(certificate_path, quotes_path, strategy=strategy_path))
    if not ohlcv_path:
        return {"error": "provide ohlcv_path (or quotes_path for a quote certificate)"}
    if not signals_path and not strategy_path:
        return {"error": "provide signals_path or strategy_path"}
    runs = {"timeout": timeout, "isolate": isolate} if strategy_path else {}
    return to_jsonable(_recheck(certificate_path, ohlcv_path, signals=signals_path, strategy=strategy_path, **runs))


def check_signature(certificate_path: str, public_key: str | None = None) -> dict[str, Any]:
    """Check the Ed25519 signature of a strategy-verdict/1 certificate.

    Args:
        certificate_path: Signed JSON certificate.
        public_key: The issuer's published key ('ed25519:<base64>' or a .pub file). Without it
            the check proves only that the certificate was not edited after signing.
    """
    from monte_neo.verify.signing import check_signature as _check

    try:
        return _check(certificate_path, public_key=public_key)
    except Exception as exc:  # missing extra or unreadable file: report, do not crash the server
        return {"error": str(exc)}


def probe_lookahead(
    ohlcv_path: str, strategy_path: str, timeout: float = 300.0, jobs: int = 1, isolate: bool = False
) -> dict[str, Any]:
    """Look-ahead probes only: static lint, outside data, determinism, truncation, future perturbation.

    Args:
        ohlcv_path: CSV/Parquet with open, high, low, close.
        strategy_path: Python file 'path.py[:func]' defining func(df) -> positions.
        timeout: Seconds allowed per signal() call; the strategy runs in a worker process.
        jobs: Worker processes for the probe calls.
        isolate: Block network, subprocesses and file writes for the strategy.
    """
    from monte_neo.verify import lint_source, load_ohlcv, resolve_positions, to_jsonable, to_positions
    from monte_neo.verify.io_guard import IOWatch
    from monte_neo.verify.market import market_for

    df = load_ohlcv(ohlcv_path)
    market = market_for(df)  # one instrument, or a universe probed across all symbols at once
    watch = IOWatch((df.attrs["source_path"],))
    runner = None
    try:
        with watch:
            fn, source, runner = _strategy(strategy_path, df, market, timeout, jobs, isolate)
            values = market.read_values(fn, None)
            mode = resolve_positions(values, "auto")
            determinism, truncation, perturbation = market.probes(fn, to_positions(values, mode), mode, 24)
    finally:
        if runner is not None:
            runner.close()
    for name in runner.files if runner is not None else []:
        if name not in watch.files:
            watch.files.append(name)
    for host in runner.connections if runner is not None else []:
        if host not in watch.connections:
            watch.connections.append(host)
    report: dict[str, Any] = {
        "static_lint": lint_source(source),
        "determinism": determinism,
        "truncation": truncation,
        "perturbation": perturbation,
    }
    outside = bool(watch.files or watch.connections)
    report["external_data"] = {
        "status": "fail" if outside else "pass", "files": watch.files, "connections": watch.connections,
    }
    report["leak_detected"] = any(
        report[k]["status"] == "fail" for k in ("static_lint", "external_data", "truncation", "perturbation")
    )
    return to_jsonable(report)


def cost_stress(
    ohlcv_path: str,
    signals_path: str | None = None,
    strategy_path: str | None = None,
    commission_bps: float = 5.0,
    slippage_bps: float = 5.0,
    side_mode: str | None = None,
    positions: str = "auto",
    timeout: float = 300.0,
) -> dict[str, Any]:
    """Break-even cost (bps per side) and returns under 0/1/2 bars of execution delay.

    Args:
        ohlcv_path: CSV/Parquet with open, high, low, close.
        signals_path: Positions per bar file (or use strategy_path).
        strategy_path: Python file 'path.py[:func]' defining func(df) -> positions.
        commission_bps: Commission per side in basis points.
        slippage_bps: Slippage per side in basis points.
        side_mode: 'long_flat' or 'long_short' (default inferred).
        positions: 'sign', 'weight' or 'auto' (see verify_strategy).
        timeout: Seconds allowed for the signal() call; the strategy runs in a worker process.
    """
    from monte_neo.verify import breakeven_cost_bps, delay_scan, resolve_positions, to_jsonable
    from monte_neo.verify.market import market_for

    if not signals_path and not strategy_path:
        return {"error": "provide signals_path or strategy_path"}
    df, model = _model(ohlcv_path, commission_bps, slippage_bps, side_mode, None, signals_path)
    market = market_for(df)
    fn, runner = None, None
    try:
        if strategy_path:
            fn, _, runner = _strategy(strategy_path, df, market, timeout, 1, False)
        values = market.read_values(fn, signals_path)
    except ValueError as exc:
        return {"error": str(exc)}
    finally:
        if runner is not None:
            runner.close()
    sig = market.positions(values, resolve_positions(values, positions), model)[0]
    return to_jsonable({"breakeven": breakeven_cost_bps(market.ohlc, sig, model), "delay": delay_scan(market.ohlc, sig, model)})


def render_report(certificate_path: str, html_path: str) -> dict[str, Any]:
    """Write a certificate as a self-contained HTML report for people (equity chart, checks, periods).

    Args:
        certificate_path: JSON certificate written by verify (--out) or saved from verify_strategy.
        html_path: Where to write the .html file.
    """
    from pathlib import Path

    from monte_neo.verify.recheck import load_certificate
    from monte_neo.verify.report_html import write_html

    if Path(html_path).suffix.lower() not in (".html", ".htm"):
        # An agent acting on injected instructions must not be able to overwrite arbitrary files.
        return {"error": f"html_path must end with .html or .htm, got {Path(html_path).name!r}"}
    try:
        path = write_html(load_certificate(certificate_path), html_path)
    except Exception as exc:  # unreadable or not a certificate: report, do not crash the server
        return {"error": str(exc)}
    return {"html_path": str(path), "bytes": path.stat().st_size}


def verify_quotes(
    quotes_path: str,
    strategy_path: str,
    bar_ms: float = 1000.0,
    commission_bps: float = 1.0,
    slippage_bps: float = 0.0,
    latency_samples: int = 200,
    positions: str = "auto",
    compact: bool = True,
    symbol: str | None = None,
    order_latency_ms: float = 0.0,
    feeds: list[str] | None = None,
    latency_model: str | None = None,
    probes: bool = True,
    fill_price: str = "mid",
    order_latency_log_path: str | None = None,
) -> dict[str, Any]:
    """Verify a strategy against the time its quotes really arrived; returns a strategy-verdict/1 certificate.

    Use this for intraday strategies built on bid/ask quotes. A backtest that bins quotes by the exchange
    stamp lets the strategy act on prices that had not reached you yet; this tool also bins them by
    stamp + latency and compares.

    Args:
        quotes_path: CSV/Parquet of one instrument with timestamp, bid, ask and latency_ms (or an arrival timestamp).
        strategy_path: Python file 'path.py[:func]' defining func(df) -> positions on bars of open, high, low,
            close, volume. Runs with your permissions.
        bar_ms: Bar length in milliseconds.
        commission_bps: Commission per side in basis points (default 1: quote strategies trade often).
        slippage_bps: Slippage per side in basis points.
        latency_samples: Seeded redraws of the observed latency for the Monte Carlo.
        positions: 'sign', 'weight' or 'auto'.
        compact: Drop details of passing checks to keep the response short.
        symbol: The symbol to verify when the table holds several.
        order_latency_ms: Delay from the decision to the fill in ms (the data latency comes from the quotes).
        feeds: Other symbols the strategy reads (needs symbol); their columns are prefixed by the symbol with
            non-word characters replaced by "_", e.g. ETH_USDT_X_close.
        latency_model: Assume the data latency instead of reading it: "constant:MS" or "lognormal:MEDIAN_MS,P95_MS".
        probes: Also run the look-ahead probes of verify_strategy on the arrival bars.
        fill_price: "mid" (the mid of the next bar) or "touch": buys fill at the best ask and sells at the best bid of
            the traded symbol at decision time + order delay, also when the decision comes from another venue in feeds.
        order_latency_log_path: With fill_price="touch": a table of measured order delays (timestamp, latency_ms; or
            sent, filled) replayed instead of one constant.
    """
    from monte_neo.verify.quotes_verdict import verify_quotes as _verify

    report = _verify(
        quotes_path, strategy=strategy_path, bar_ms=bar_ms, commission_bps=commission_bps, slippage_bps=slippage_bps,
        samples=latency_samples, positions=positions, symbol=symbol, order_latency_ms=order_latency_ms,
        feeds=feeds, latency_model=latency_model, probes=probes, fill_price=fill_price,
        order_latency_log=order_latency_log_path,
    )
    return _compact(report) if compact else report


def audit_fills(fills_path: str, ohlcv_path: str, fill_at: str = "auto", compact: bool = True) -> dict[str, Any]:
    """Audit the prices a backtest says it traded at: could they have happened, and what profit stays at a reachable price?

    Use this when a backtest engine other than Monte-Neo produced the result and exported its fills. It finds fills outside
    their bar, buys at the low and sells at the high, fills at the close that produced the signal, fills with no cost at all
    and orders larger than the bar's volume, then re-prices the same trades at the next open. Returns a strategy-verdict/1 certificate.

    Args:
        fills_path: CSV/Parquet with timestamp, price, quantity (buys positive, sells negative; or a side column) and an optional fee.
        ohlcv_path: The bars of the same instrument, stamped at their open (timestamp, open, high, low, close[, volume]).
        fill_at: "open" (the order was decided before the bar it fills on), "close" (decided from that bar's close) or "auto".
        compact: Drop details of passing checks to keep the response short.
    """
    from monte_neo.verify.fill_audit import audit_fills as _audit

    report = _audit(ohlcv_path, fills_path, fill_at=fill_at)
    return _compact(report) if compact else report


def suggest_fix(strategy_path: str, certificate_path: str | None = None) -> dict[str, Any]:
    """Suggest a causal rewrite of a strategy file that reads the future (negative shifts, centred windows, whole-table statistics...).

    Returns the rewrites (rule, line, before, after), the patched source, a unified diff and the lint findings that
    remain. The patch keeps the shape of the strategy, not its meaning: verify it with verify_strategy before using it,
    and write the patched source to a new file yourself (nothing is written here). Comments are not kept.
    With ``certificate_path`` (a verify certificate) the result also has ``advice``: for every failing or warning check
    the fix-it text, the declared repair transforms (rebalance tranches, beta hedge, lower trading frequency) and what
    only you can do (add delisted symbols, extend the history). Repairs are trials: use the repair tool, not hand tuning.
    """
    from monte_neo.verify.fixes import advise, suggest_fixes

    path = Path(strategy_file(strategy_path))
    if not path.is_file():
        raise FileNotFoundError(f"strategy file not found: {path}")
    result = suggest_fixes(path.read_text(encoding="utf-8"), filename=path.name)
    if certificate_path is not None:
        from monte_neo.verify.recheck import load_certificate

        cert = load_certificate(certificate_path)
        result["advice"] = advise(cert)
        from monte_neo.readiness import readiness
        from monte_neo.verify.fixes import advise_depth

        result["depth_advice"] = advise_depth(readiness(certificate=cert))
    return result


def discover_indicator(
    ohlcv_path: str, budget: int = 2000, seed: int = 1, null_runs: int = 39, lockbox: float = 0.2,
    cost_bps: float = 5.0, side: str = "long_short", evolve: int = 0,
) -> dict[str, Any]:
    """Search causal indicator formulas on a price table and verify the winner.

    The search is counted (effective trials after clustering), tested against the same search on shuffled markets,
    Reality Check / SPA, and a lockbox opened once. Returns found, reasons, the source of the winner, the
    certificate and the search statistics (the per-candidate journal is left out). Nothing is written.
    """
    from monte_neo.discover import Config, discover
    from monte_neo.verify import load_ohlcv

    cfg = Config(budget=budget, seed=seed, null_runs=null_runs, lockbox=lockbox, cost_bps=cost_bps, side=side, evolve=evolve)
    result = discover(load_ohlcv(ohlcv_path), cfg)
    return {k: v for k, v in result.items() if k != "journal"}


def register_hypothesis(hypothesis: str, strategy_path: str | None = None, params: dict[str, Any] | None = None, n_trials: int | None = None) -> dict[str, Any]:
    """Write a hypothesis down before testing it (pre-registration, hash-chained in .monte-neo/registrations.jsonl).

    Pass the returned id as ``registration`` to verify_strategy: the certificate then says whether the verified code is the
    registered one. Register before the first run; a later registration does not protect against HARKing.
    """
    from monte_neo.verify.register import Registry

    source = Path(strategy_file(strategy_path)).read_text(encoding="utf-8") if strategy_path else None
    entry = Registry().register(hypothesis, source=source, params=params, n_trials=n_trials)
    return {"id": f"reg-{entry['seq']}-{entry['hash'][:8]}", "registered_at": entry["at"], "variant": entry["variant"]}


def compare_certificates(old_path: str, new_path: str) -> dict[str, Any]:
    """What changed between two certificates: verdict, metrics, check statuses, and whether the verdict regressed."""
    import json as _json

    from monte_neo.verify.history import diff_certificates

    return diff_certificates(_json.loads(Path(old_path).read_text(encoding="utf-8")), _json.loads(Path(new_path).read_text(encoding="utf-8")))


def holdout_query(ohlcv_path: str, strategy_path: str, oracle_path: str | None = None) -> dict[str, Any]:
    """Ask the hold-out oracle (Thresholdout) whether a strategy's hold-out result agrees with its training result.

    Answers 'consistent' with the training Sharpe, or 'not consistent' with a noisy hold-out Sharpe that spends budget.
    The hold-out is never shown. Initialise once with `monte-neo oracle init`.
    """
    from monte_neo.verify import load_ohlcv
    from monte_neo.verify.oracle import HoldoutOracle

    return HoldoutOracle(oracle_path).query(load_ohlcv(ohlcv_path), strategy_path)


def verify_portfolio(ohlcv_path: str, strategy_paths: list[str]) -> dict[str, Any]:
    """Verify several strategies together: effective number of independent strategies, SPA over the list, the best one deflated, the ensemble."""
    from monte_neo.verify import load_ohlcv
    from monte_neo.verify.portfolio import verify_portfolio as _portfolio

    return _portfolio(load_ohlcv(ohlcv_path), list(strategy_paths), names=[Path(strategy_file(s)).stem for s in strategy_paths])


def diagnose_data(table_path: str, provider: str = "auto") -> dict[str, Any]:
    """Known problems of a data provider's export (Binance, Yahoo, Polygon, Databento, TradingView, MT5): bar labels, time zones, units, adjustments."""
    from monte_neo.verify.doctor import diagnose

    return diagnose(table_path, provider)


def validate_alpha(
    prices_path: str,
    scores_path: str,
    horizon: int = 1,
    quantiles: int = 5,
    claimed_ir: float | None = None,
    aum: float | None = None,
    seed: int = 0,
    factors_path: str | None = None,
    book_path: str | None = None,
    n_trials: int = 1,
    funding_path: str | None = None,
    aum_grid: list[float] | None = None,
    min_capacity: float | None = None,
    liquid_top: int | None = None,
    terminal_returns: dict[str, float] | None = None,
    rebalance_phase: str | None = None,
    ledger: bool = False,
) -> dict[str, Any]:
    """Does a cross-sectional score predict returns, and can its top-minus-bottom portfolio be traded? (alpha-report/1)

    Call it before you call a ranking signal "alpha". Family A: rank IC with Newey-West t, IC decay, quantile
    monotonicity, long and short legs, breadth, permuted-score placebos, selection against timing. Family D: market
    impact and participation at ``aum``, capacity curve, short feasibility, holding period against signal decay,
    dependence on the rebalance day.

    Args:
        prices_path: Universe prices (.csv / .parquet): timestamp, symbol, close[, volume].
        scores_path: Scores (.csv / .parquet): timestamp (or date), symbol, score; the score at t ranks returns after t.
        horizon: Forward-return horizon in bars.
        quantiles: Quantile buckets.
        claimed_ir: Claimed annual information ratio (checked against IC and breadth).
        aum: Capital you plan to run, for market impact and participation.
        seed: Seed for bootstraps and placebos.
        factors_path: Factor returns file (date + factors); default: market, size, momentum, reversal and low-volatility factors built from the universe.
        book_path: Returns of the user's existing book (date + one column per strategy): marginal Sharpe, overlap.
        n_trials: Variants tried before this one (Harvey-Liu-Zhu hurdle, minimum backtest length, Sharpe haircut).
        funding_path: Funding history (timestamp, symbol, funding_bps a long pays per bar): real funding on every perpetual leg.
        aum_grid: AUMs for the capacity grid in one run; min_capacity is the AUM where the net return must stay positive.
        liquid_top: Trade only the K most liquid symbols known before each date (point-in-time universe).
        terminal_returns: Return of each delisted symbol on the bar after its last price ({symbol: return}); undeclared delistings are flagged.
        rebalance_phase: K/H, run the report for one rebalance phase (scores held between rebalances).
        ledger: Count the score variants tried on these prices in .monte-neo/ledger.jsonl (hash-chained); the larger of
            the count and n_trials is used. ARL levels 4 and above need this (or another record of the trials).

    The report also covers attribution (is it a known factor, hidden short volatility), value to a book, multiple
    testing and risk (neutrality, concentration, named crises, tail risk).
    """
    from monte_neo.alpha import validate_alpha as _validate

    return _validate(
        prices_path, scores_path, horizon=horizon, quantiles=quantiles, claimed_ir=claimed_ir, aum=aum, seed=seed,
        factors=factors_path, book=book_path, n_trials=n_trials, funding=funding_path, aum_grid=aum_grid, min_capacity=min_capacity,
        liquid_top=liquid_top, terminal_returns=terminal_returns, rebalance_phase=rebalance_phase, ledger=ledger or None,
    )


def verify_returns(
    returns_path: str,
    benchmark_path: str | None = None,
    n_strategies: int = 1,
    claim: dict[str, Any] | str | None = None,
) -> dict[str, Any]:
    """Due diligence on a track record given only as returns (no code, no positions): strategy-verdict/1.

    Smoothed returns (Getmansky-Lo-Makarov), missing small losses (a kink at zero), implausibly consistent gains, round
    numbers, significance with the manager's number of strategies (Deflated Sharpe), a drawdown too shallow for the
    volatility, the relation to a benchmark and a claim check. Look-ahead and costs cannot be checked from returns alone;
    the report says so.

    Args:
        returns_path: CSV/Parquet with a date column and a return column (decimals or percent).
        benchmark_path: Optional benchmark returns in the same format.
        n_strategies: How many funds or strategies the manager runs (prices the selection of the best one).
        claim: What the manager claims, e.g. {"annual_return": 0.18, "sharpe": 2.0, "max_drawdown": 0.06}.
    """
    from monte_neo.verify.returns_dd import verify_returns as _verify_returns

    return _verify_returns(returns_path, benchmark=benchmark_path, n_strategies=n_strategies, claim=claim)


def verify_legs(legs_path: str, tolerance: float = 0.05, pnl: str = "log", periods_per_year: float | None = None) -> dict[str, Any]:
    """Re-derive a spread / pairs / stat-arb strategy's P&L from its leg positions and compare it with the reported return.

    Catches "phantom mean reversion": a rolling hedge ratio booked as position * change of the spread earns a profit that
    no trader could (it even earns on independent random walks). The check fails (verdict REJECT, check
    ``accounting_mismatch``) when more than ``tolerance`` of the reported P&L is not what the legs earned. The fix is in
    ``next_actions``: book position.shift(1) * (d_y - beta.shift(1) * d_x).

    Args:
        legs_path: CSV/Parquet with date, px_<leg> and qty_<leg> for every leg, and reported_return. The quantity is held
            over the bar that ends at date (decided at the previous bar); optional ``cost`` column.
        tolerance: Largest unexplained share of the P&L (default 0.05).
        pnl: "log" (P&L = quantity * change of the log price) or "simple" (quantity = fraction of equity).
        periods_per_year: Bars per year; inferred from the dates when omitted.
    """
    from monte_neo.verify.legs import verify_legs as _verify_legs

    return _verify_legs(legs_path, tolerance=tolerance, pnl=pnl, periods_per_year=periods_per_year)


def verify_pairs(
    legs_path: str, pairs_tested: int | None = None, variants_per_pair: int = 1, legging_delay_bars: float | None = None,
    legging_delay_ms: float | None = None, bar_ms: float | None = None, borrow_bps: float = 0.0, borrow_unavailable: float = 0.0,
    break_date: str | None = None, tolerance: float = 0.05, pnl: str = "log", periods_per_year: float | None = None,
) -> dict[str, Any]:
    """Pairs / stat-arb verification: the accounting check of verify_legs plus econometrics.

    Adds Engle-Granger + KPSS cointegration (Johansen for 3+ legs), half-life, hedge-ratio stability, rolling
    cointegration, structural breaks of the spread and of the hedge ratio (CUSUM, sup-Wald, Bai-Perron; the row names
    the date the link broke), Deflated Sharpe over the pairs screened, and the P&L with a late second leg and a borrow
    fee. Relationship failures give NEEDS_MORE_EVIDENCE, never REJECT by themselves; the accounting mismatch still rejects.

    Args:
        legs_path: CSV/Parquet legs table, see verify_legs.
        pairs_tested: Pairs screened before this one was picked (the Sharpe ratio is deflated by it).
        variants_per_pair: Parameter variants tried per pair.
        legging_delay_bars: Delay of the second leg in bars (default: scan, headline 1 bar).
        legging_delay_ms: Delay in milliseconds (needs bar_ms).
        bar_ms: Bar length in milliseconds.
        borrow_bps: Annual borrow fee of the short side in bps.
        borrow_unavailable: Share of bars (0-1) where the short cannot be borrowed.
        break_date: Optional date for a Chow test of the spread level.
        tolerance: Largest unexplained share of the P&L (default 0.05).
        pnl: "log" or "simple", see verify_legs.
        periods_per_year: Bars per year; inferred from the dates when omitted.
    """
    from monte_neo.verify.legs import verify_legs as _verify_legs
    from monte_neo.verify.pairs_verify import PairsOptions

    opts = PairsOptions(
        pairs_tested=pairs_tested, variants_per_pair=variants_per_pair, legging_delay_bars=legging_delay_bars,
        legging_delay_ms=legging_delay_ms, bar_ms=bar_ms, borrow_bps=borrow_bps, borrow_unavailable=borrow_unavailable,
        break_date=break_date,
    )
    return _verify_legs(legs_path, tolerance=tolerance, pnl=pnl, periods_per_year=periods_per_year, pairs=opts)


def build_dossier(
    certificate_path: str,
    out_dir: str,
    framework: str = "generic",
    name: str | None = None,
    owner: str | None = None,
    purpose: str | None = None,
    alpha_path: str | None = None,
) -> dict[str, Any]:
    """Write a validation dossier folder from a certificate, for a model-risk committee, a validator or an auditor.

    The folder holds dossier.html (one page: summary, checks, framework map, assumptions and limitations, how to
    reproduce, blank sign-off fields), dossier.json, certificate.json, environment.json, REPRODUCE.md and limitations.md.
    The framework map shows evidence per clause, not compliance.

    Args:
        certificate_path: A strategy-verdict/1 certificate (JSON).
        out_dir: Folder to write.
        framework: 'generic', 'sr11-7', 'ss1-23' or 'rts6'.
        name: Model name. owner: Model owner. purpose: What the model is for.
        alpha_path: Optional alpha-report/1 JSON of the strategy's signal.
    """
    import json as _json

    from monte_neo.dossier import build_dossier as _build
    from monte_neo.dossier import write_dossier
    from monte_neo.verify.recheck import load_certificate

    cert = load_certificate(certificate_path)
    alpha = _json.loads(Path(alpha_path).read_text(encoding="utf-8")) if alpha_path else None
    dossier = _build(cert, framework=framework, meta={"name": name, "owner": owner, "purpose": purpose}, alpha=alpha)
    out = write_dossier(dossier, cert, out_dir)
    clauses = dossier["framework"]["clauses"]
    return {
        "dossier_id": dossier["dossier_id"], "verdict": dossier["verdict"], "html": str(out / "dossier.html"),
        "coverage": {c["clause"]: c["coverage"] for c in clauses}, "limitations": dossier["limitations"],
    }


def monitor_live(
    certificate_or_backtest_path: str,
    live_path: str,
    fills_path: str | None = None,
    slippage_bps: float | None = None,
    haircut: float = 0.5,
    source: str | None = None,
    custody: str | None = None,
) -> dict[str, Any]:
    """After launch: does the live (or paper) strategy behave like its backtest, and is the alpha dead? (live-monitor/1)

    Live against backtest on the same dates (correlation, tracking error), realised slippage from fills against the
    modelled one (with a recommended value), sequential alarms (CUSUM, SPRT) against the backtest edge shrunk by
    ``haircut``, and the live history still needed to confirm the edge.

    Args:
        certificate_or_backtest_path: The strategy's certificate (.json) or a backtest returns file (date, return).
        live_path: Live or paper returns (date, return) or fills (timestamp, symbol, side, quantity, price[, reference_price]).
        fills_path: Optional fills file when live_path holds returns.
        slippage_bps: Modelled slippage to compare with (default: the certificate's).
        haircut: Share of the backtest edge expected live (default 0.5).
        source: real_fills, paper, testnet or simulated. Only real_fills (with enough bars and fills) can support ARL 9.
        custody: Statement that the fills are held at a real venue or broker (needed for ARL 9 depth D4).
    """
    from monte_neo.verify.live import verify_live

    return verify_live(certificate_or_backtest_path, live_path, fills=fills_path, modelled_slippage_bps=slippage_bps, haircut=haircut, source=source, custody=custody)


def readiness_level(
    certificate_path: str | None = None, alpha_path: str | None = None, live_path: str | None = None,
    holdout_path: str | None = None, n_trials: int | None = None,
) -> dict[str, Any]:
    """The Alpha Readiness Level (ARL 1-9) and its depth (0-4) for the evidence given, with the rules version.

    The ARL rates the evidence, not the investment. Each level has a depth: a criterion without evidence scores 0 and is
    listed as not assessed with the command that would produce it. The rules are provisional until the owner freezes them.
    """
    import json

    from monte_neo.readiness import readiness
    from monte_neo.verify.sealed_holdout import SealedHoldout

    def load(p: str | None) -> dict[str, Any] | None:
        return json.loads(Path(p).read_text(encoding="utf-8")) if p else None

    return readiness(load(certificate_path), load(alpha_path), load(live_path), n_trials=n_trials,
                     holdout=SealedHoldout(holdout_path).evidence() if holdout_path else None)


def research_search(
    project: str, action: str, data_path: str | None = None, discovery_end: str | None = None, validation_end: str | None = None,
    strategy_path: str | None = None, grid: dict[str, list[Any]] | None = None, params: dict[str, Any] | None = None, top: int | None = None,
    min_sharpe: float = 0.0, candidates: list[str] | None = None, rule: str | None = None, batch: int | None = None,
    candidate: str | None = None, override: bool = False, confirm: bool = False, returns_path: str | None = None,
    grammar_path: str | None = None, profile: str | None = None, policy: dict[str, Any] | None = None, step: str | None = None,
    certify_top: int = 0, max_seconds: float | None = None, dry_run: bool = False, dossier_dir: str | None = None, hall_dir: str | None = None,
    author: str | None = None, category: str | None = None, tier: str = "C",
) -> dict[str, Any]:
    """One step of an honest strategy search; the protocol refuses steps that would let you fool yourself.

    Also: init with grammar_path (a plugin file with SOURCE and GRID) and profile; screen without a strategy runs the whole grammar and resumes after an
    interruption (max_seconds); promote (same as preregister: the list and its hash are written before validation); holdout (freezes candidate if needed
    and opens once; confirm=True); status (progress, ETA, warnings, next step); report (research-report/1 with search statistics, FDR, effective tries,
    detectable Sharpe, ARL per certified candidate with certify_top, diagnosis and next actions); forward with step freeze, record or status (hash-chained
    forward journal of the frozen rule); handoff (dossier_dir and/or hall_dir for the frozen champion); init with dry_run runs everything on synthetic data.

    Steps in order: init (data_path, discovery_end, validation_end: the split is fixed once), screen (strategy_path plus grid or params,
    runs on discovery only), preregister (top=K or candidates, before validation is read), validate (once per batch; SPA, Reality Check,
    Romano-Wolf and the Sharpe luck delivers for the number of candidates), freeze (candidate, confirm=True), open_holdout (confirm=True;
    one opening only, a second one destroys D4 of the ARL depth for good), certify, funnel (counts per stage, publish losers too).
    family (returns_path: a folder or wide table of candidate returns tried elsewhere; no project needed) gives Reality Check, SPA, Romano-Wolf and the luck level.
    Never open the holdout to look; freeze one candidate and open it once.
    """
    from monte_neo.research.service import run_action

    return run_action(project, action, data=data_path, discovery_end=discovery_end, validation_end=validation_end, strategy=strategy_path, grid=grid,
                      params=params, top=top, min_sharpe=min_sharpe, candidates=candidates, rule=rule, batch=batch, candidate=candidate,
                      override=override, confirm=confirm, returns=returns_path, grammar=grammar_path, profile=profile, policy=policy, step=step,
                      certify_top=certify_top, max_seconds=max_seconds, dry_run=dry_run, dossier_dir=dossier_dir, hall_dir=hall_dir, author=author,
                      category=category, tier=tier)


def verify_carry(
    carry_path: str, strategy_path: str, spot_cost_bps: float = 10.0, perp_cost_bps: float = 5.0, n_trials: int | None = None,
    capital_cost_apr: float = 0.0, perp_leverage: float = 3.0, margin_policy: dict[str, float] | None = None,
    universe_rule: dict[str, Any] | None = None, reference_symbol: str | None = None, capacity_spread_bars: int = 1,
) -> dict[str, Any]:
    """Verify a delta-neutral carry rule (spot long, perpetual short) with the full verifier; funding is explicit P&L.

    Use it instead of verify_returns for carry: the signal-level checks (look-ahead, truncation, cost stress, significance)
    run on the entry rule, and the certificate adds ``carry_decomposition`` (is the profit funding or the basis moving).

    Args:
        carry_path: Table (.csv / .parquet) of timestamp, spot_close, perp_close and funding_rate (fraction a long pays per bar) or funding_bps.
        strategy_path: File with signal(df) returning 1 (hold the pair) or 0 (flat); df has spot_close, perp_close, basis, funding_rate.
        spot_cost_bps: All-in cost of one spot fill, bps. Entry and exit pay both legs.
        perp_cost_bps: All-in cost of one perpetual fill, bps.
        n_trials: Variants tried to find this rule.
        capital_cost_apr: Yearly cost of the capital tied up while the pair is held (0.05 = 5 %).
        perp_leverage: Leverage of the short perpetual for the margin check; the spot leg is not collateral.
        margin_policy: Declared collateral policy {trigger, delay_bars, cost_bps}; liquidation is tested on the bar high (column perp_high).
        universe_rule: {top_n, lookback_bars, rebalance_every, on}: ex-ante composition of a basket that the verifier recomputes; only it can lift the survivorship cap.
        reference_symbol: Coin used as the market for residual_alpha and hidden_short_volatility.
        capacity_spread_bars: Bars an order may be spread over for capacity (quote volume of the thinner leg).

    A symbol column in the table makes a basket of coins (one weight per row). Carry rules: accuracy is measured on the basis, the sample is the
    effective number of independent accrual periods, the beta reference is the underlying, and carry_future_probe catches a rule that reads the
    next funding or the next basis.
    """
    from monte_neo.verify.carry import verify_carry as _verify

    return _compact(_verify(carry_path, strategy=strategy_path, spot_cost_bps=spot_cost_bps, perp_cost_bps=perp_cost_bps, n_trials=n_trials,
                                 capital_cost_apr=capital_cost_apr, perp_leverage=perp_leverage, margin_policy=margin_policy,
                                 universe_rule=universe_rule, reference_symbol=reference_symbol, capacity_spread_bars=capacity_spread_bars))


def repair_strategy(
    ohlcv_path: str,
    strategy_path: str,
    out_dir: str = "repair",
    commission_bps: float = 5.0,
    slippage_bps: float = 5.0,
    n_trials: int | None = None,
    budget: int = 24,
) -> dict[str, Any]:
    """Repair a strategy's defects without overfitting it, or say why it cannot be repaired (repair-report/1).

    Look-ahead and repainting are corrected first (causal rewrites, one-bar delay). Then a few declared repairs
    (smoothing, holding period, no-trade band, volatility targeting, neutralisation, caps, liquidity filter) are chosen
    on the first 70 % of the history by the number of defects, never by return, each counted as a trial. The rest of
    the history is a lockbox opened once. Outcomes: REPAIRED (the lockbox still earns after costs and is not rejected; read its failed checks), REPAIRED_NO_EDGE
    (the profit was in the defect), NOT_REPAIRABLE (what the user must do), NOTHING_TO_REPAIR. The original file is never
    changed; out_dir gets strategy.repaired.py, repair.diff, certificate.json and repair-report.json/html. Do not call it
    again on the same data to look for a better outcome: report the outcome as it is.

    Args:
        ohlcv_path: Prices (.csv / .parquet).
        strategy_path: Strategy file 'path.py[:func]'.
        out_dir: Folder for the results.
        commission_bps: Commission per side. slippage_bps: Slippage per side.
        n_trials: Variants tried before the repair. budget: At most this many candidate repairs.
    """
    from monte_neo.repair import repair_strategy as _repair
    from monte_neo.repair.report import write_html
    from monte_neo.verify.market import bar_count

    df, model = _model(ohlcv_path, commission_bps, slippage_bps, None, None, None, 0.0, 0.0, 0.0, 0.0, 0.0)
    rep = _repair(df, strategy_path, out_dir=out_dir, model=model, n_trials=n_trials, budget=budget)
    write_html(rep, out_dir)
    return {k: rep.get(k) for k in ("outcome", "headline", "original", "corrections", "chosen", "final", "lockbox", "not_repairable", "dev")} | {
        "files": [str(p) for p in sorted(Path(out_dir).iterdir())], "n_bars": bar_count(df)}


def verdict_schema() -> dict[str, Any]:
    """JSON schema of the strategy-verdict/1 certificate."""
    from monte_neo.verify import VERDICT_JSON_SCHEMA

    return VERDICT_JSON_SCHEMA


def verifier_manifest() -> dict[str, Any]:
    """Execution semantics and check catalogue — read before building a backtest."""
    from monte_neo.verify.checks import NEXT_ACTIONS
    from monte_neo.verify.fill_audit import ACTIONS as FILL_ACTIONS
    from monte_neo.verify.pairs_verify import NEXT_ACTIONS as PAIRS_ACTIONS

    return {
        "engine": "monte-neo",
        "version": __version__,
        "execution": {
            "fill": "signal on bar t fills at open of bar t+1",
            "costs": "commission_bps + slippage_bps per side on fill notional",
            "positions": (
                "signs (+1 long, 0 flat, -1 short; any number is reduced to its sign) or weights "
                "(fraction of equity in [-1, 1], e.g. 0.5 = long half); 'auto' reads weights when all values "
                "are in [-1, 1] and some are fractional; NaN = flat"
            ),
        },
        "verdicts": {
            "PASS": "no problems found",
            "PASS_WITH_WARNINGS": "usable, read the warnings",
            "NEEDS_MORE_EVIDENCE": "statistics too weak (few trades, Sharpe does not survive n_trials)",
            "REJECT": "backtest is broken or unprofitable after costs (look-ahead, bad data, losses)",
        },
        "checks": {**NEXT_ACTIONS, **PAIRS_ACTIONS, **FILL_ACTIONS},
        "instructions": SERVER_INSTRUCTIONS,
    }


TOOLS: tuple[Callable[..., dict[str, Any]], ...] = (
    verify_strategy,
    verify_grid,
    recheck_certificate,
    check_signature,
    probe_lookahead,
    cost_stress,
    render_report,
    verify_quotes,
    audit_fills,
    suggest_fix,
    discover_indicator,
    register_hypothesis,
    compare_certificates,
    holdout_query,
    verify_portfolio,
    diagnose_data,
    validate_alpha,
    verify_returns,
    verify_legs,
    verify_pairs,
    build_dossier,
    monitor_live,
    readiness_level,
    research_search,
    verify_carry,
    repair_strategy,
    verdict_schema,
    verifier_manifest,
)

__all__ = [
    "SERVER_INSTRUCTIONS",
    "recheck_certificate",
    "TOOLS",
    "audit_fills",
    "build_dossier",
    "check_signature",
    "cost_stress",
    "compare_certificates",
    "diagnose_data",
    "discover_indicator",
    "holdout_query",
    "monitor_live",
    "register_hypothesis",
    "probe_lookahead",
    "render_report",
    "repair_strategy",
    "suggest_fix",
    "validate_alpha",
    "verdict_schema",
    "verifier_manifest",
    "verify_grid",
    "verify_portfolio",
    "verify_quotes",
    "verify_legs",
    "verify_pairs",
    "verify_returns",
    "verify_strategy",
]
