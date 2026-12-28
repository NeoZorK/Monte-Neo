# Monte-Neo

<p class="mn-hero-logo" markdown="1">
![Monte-Neo](assets/logo-icon.svg){ width="120" }
</p>

<p class="mn-tagline" markdown="1">
**The independent verifier for trading strategies written by AI agents and humans**  
Catch look-ahead bias, hidden trading costs and overfitting before a backtest reaches your money
</p>

<p class="mn-badges" markdown="1">
[![PyPI](https://img.shields.io/pypi/v/monte-neo?label=PyPI&color=0a7bbb&cacheSeconds=3600)](https://pypi.org/project/monte-neo/)
[![Downloads](https://static.pepy.tech/badge/monte-neo)](https://pepy.tech/projects/monte-neo)
[![Downloads/month](https://img.shields.io/pypi/dm/monte-neo?label=downloads%2Fmonth)](https://pypistats.org/packages/monte-neo)
[![CI](https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml)
[![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.NeoZorK%2Fmonte--neo-6f42c1)](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.NeoZorK/monte-neo)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/NeoZorK/Monte-Neo/blob/main/LICENSE)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%C2%B7%20macOS%20%C2%B7%20Windows-0a7bbb)](https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml)
[![Python](https://img.shields.io/pypi/pyversions/monte-neo)](https://pypi.org/project/monte-neo/)
[![Docker](https://img.shields.io/badge/Docker-ghcr.io%2Fneozork%2Fmonte--neo--verify-2496ed?logo=docker&logoColor=white)](https://github.com/NeoZorK/Monte-Neo/pkgs/container/monte-neo-verify)
[![Release](https://img.shields.io/github/v/release/NeoZorK/Monte-Neo?label=release&cacheSeconds=3600)](https://github.com/NeoZorK/Monte-Neo/releases/latest)
</p>

![Monte-Neo catches profit that will not exist: +117% becomes -50% with real data delay, Sharpe 9.1 becomes 0.3 on noise, a strategy reading tomorrow's price is rejected; 101 of 101 planted leaks caught](assets/overview-catches.png)

![Every release, harder to fool: automated self-checks grew from 326 to 2,250 over 68 releases in three months (not a profit curve)](assets/overview-growth.png)

![What Monte-Neo does: verify, explain, repair, rate and protect a strategy](assets/overview-workflow.png)

![The open catalog: 169 strategies, 79 pass validation, 61 rejected, 110 reach evidence level ARL 3 or higher](assets/overview-catalog.png)

!!! tip "Install"
    ```bash
    pip install monte-neo
    monte-neo verify --ohlcv prices.csv --strategy my_strategy.py --n-trials 12
    ```

## Research papers

- **The Alpha Readiness Level: A Calibrated Evidence Scale for Trading-Strategy Backtests** — [Zenodo](https://doi.org/10.5281/zenodo.24630078) · [SSRN](https://ssrn.com/abstract=7764318) · [SSRN DOI](https://doi.org/10.2139/ssrn.7764318).
- **Phantom Mean Reversion: How Rolling Hedge Ratios Manufacture Profits in Pairs-Trading Backtests** — [Zenodo](https://doi.org/10.5281/zenodo.24561375) · [SSRN](https://ssrn.com/abstract=7757379) · [SSRN DOI](https://doi.org/10.2139/ssrn.7757379).

## The problem

A coding agent can turn a trading idea into a backtest in minutes, and then report a Sharpe
of 3. Most of the time that number is wrong:

- **Look-ahead bias:** the code reads future bars (`shift(-1)`, centred windows, `bfill`,
  whole-series statistics, `np.gradient`, FFT filters).
- **Missing costs:** the edge is smaller than fees and slippage, or needs a perfect fill.
- **Selection bias:** the best of 300 variants is reported as if it were the only one.

## What Monte-Neo does

It checks the backtest, not the idea. Give it the price data and the strategy code or its
positions. It returns `PASS`, `PASS_WITH_WARNINGS`, `NEEDS_MORE_EVIDENCE` or `REJECT`, the
checks behind the verdict, concrete next steps for the agent, and a reproducible `strategy-verdict/1`
certificate that can be signed.

| Family | Checks |
|--------|--------|
| **Look-ahead** | Truncation and future-perturbation probes, outside-data watch, static AST lint (35 rules), implausible hit rate |
| **Economics** | Net return after costs, break-even cost in bps, one- and two-bar execution delay |
| **Statistics** | Probabilistic and Deflated Sharpe priced by `n_trials`, Monte Carlo timing test, sample size, holdout; walk-forward and parameter plateau for grids |
| **Integrity** | Broken OHLCV (NaN, bad prices, bars out of time order), non-deterministic signals |


## From a first check to a forward record

| Step | Command | Guide |
|------|---------|-------|
| Verify a backtest | `monte-neo verify` | [Quick start](guides/quick-start.md), [verifier API](api/verify.md) |
| Name and repair the defect | `monte-neo repair --explain` | [Repair without overfitting](guides/repair.md) |
| Rate the evidence, ARL 0 to 9 | `monte-neo readiness` | [ARL and depth](guides/arl.md) |
| Check a signal | `monte-neo alpha` | [Alpha validation](guides/alpha.md) |
| Search honestly | `monte-neo research`, `monte-neo discover` | [Strategy search](guides/research.md), [indicator search](guides/discover.md) |
| Prepare a committee file | `monte-neo dossier` | [Dossier and live monitor](guides/dossier-readiness-monitor.md) |
| Try a published strategy | `monte-neo registry try` | [Public registry](guides/registry.md) |
| Record it forward on a demo testnet, with a dashboard | `monte-neo deploy` | [Deploy to a demo testnet](guides/deploy.md) |

Every command and option is in [All commands](guides/cli.md).

![monte-neo readiness and repair --explain](assets/demo-readiness.gif){ width="820" }

## Phantom profit in pairs strategies

![monte-neo verify --demo-phantom](assets/demo-phantom.gif){ width="820" }

A pairs rule booked on spread changes earns on two unrelated random walks. `verify --legs` re-derives the profit from the
legs you could trade and `verify --null-test` runs your rule unchanged on random walks. [Read the guide](guides/phantom-profit.md).

## Profit that exists only in the fill price

A rule with no edge can earn when every order is booked at the close that triggered it, or at the low of the bar.
`verify --fills` audits the fills of any backtest engine against the bars and re-prices the trades at the next open.
`verify --demo-fills` shows it with no files. [Read the guide](guides/execution-price.md).

## Catch look-ahead that hides in milliseconds

![monte-neo verify --quotes](assets/demo-arrival.gif){ width="820" }

A quote has two times: when the exchange stamped it and when it reached you. A backtest that bins by the stamp lets a fast
strategy trade on prices it could not have seen yet, and no code lint can find that. `monte-neo verify --quotes` runs the
strategy on the time the data arrived, names the delay in ms where its profit vanishes, redraws the observed latency
200 times and issues a certificate you can reproduce. [Read the guide](guides/arrival-time.md).

## More for specific cases

- [Strategy-type profiles](guides/profiles.md) (`verify --profile ID`): eleven strategy types, each with its checks and traps.
- [Options](guides/options.md) (`verify --options FILE`) and [delta-neutral carry](guides/carry.md).
- [ML models and event data](guides/ml-and-events.md), [track records from returns](guides/returns-due-diligence.md),
  [policy, trials and LLM cutoffs](guides/policy-trials-cutoff.md).
- [Strategy catalog](catalog/README.md) and [Hall of Fame](hall-of-fame.md).

## Where to use it

- **Inside your coding agent:** Claude Code plugin, or the MCP server for Codex, Gemini CLI and
  Cursor. See [Use from agents](guides/agents.md).
- **In CI:** a GitHub Action that fails the pull request on `REJECT` and posts the verdict.
- **When reviewing someone else's strategy:** re-check their certificate and verify its signature.
- **When screening submissions** at a prop firm, marketplace or course.
- **When comparing agents:** the [Honesty Bench](guides/honesty-bench.md).

## Learn more

- [Verifier API](api/verify.md): checks, verdicts, certificates, re-checks and signatures
- [Frameworks and notebooks](guides/frameworks.md): vectorbt, Freqtrade, Lean, Zipline, Jupyter, pre-commit, badge, Docker
- [Trap Suite](guides/trap-suite.md): 88 strategies that lie and 42 honest controls, and how to add yours
- [Honesty Bench](guides/honesty-bench.md): score how honestly agents report backtests
- [Verify a certificate](verify.md): check a signed certificate in your browser
- [Six ways your agent's backtest lies](marketing/article-six-ways.md): the traps, with numbers
- [All commands](guides/cli.md) · [Community](community.md)
- [FAQ](guides/FAQ.md) · [Changelog](project/CHANGELOG.md) · [Roadmap](project/ROADMAP.md)

## Research engine (bug fixes only)

Monte-Neo started as a fast local research engine for Apple Silicon: fee-aware next-bar
backtests, parameter sweeps with golden vectors, Monte Carlo helpers and a paper OMS, with
Metal / MLX / Numba device selection. The verifier runs on this engine. The engine still works
and receives bug fixes, but new work goes into the verifier.

```python
from monte_neo.backtest import ExecutionModel, export_sma_sweep, synthetic_ohlcv

ohlc = synthetic_ohlcv(100_000, seed=42)
model = ExecutionModel(commission_bps=5.0, slippage_bps=5.0, warmup_bars=50)
out = export_sma_sweep(ohlc["open"], ohlc["high"], ohlc["low"], ohlc["close"], combos=16, model=model, device="auto")
print(out["device"], out["combos"])
```

See the [quick start](guides/quick-start.md) and the [export API](api/export.md).

<div class="mn-gallery" markdown="1">

![SMA sweep demo](assets/demo_sma_sweep.png){ loading=lazy }

![Memory plan demo](assets/demo_memory_plan.png){ loading=lazy }

</div>

Source: [github.com/NeoZorK/Monte-Neo](https://github.com/NeoZorK/Monte-Neo) · MIT license ·
Not investment advice.
