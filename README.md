<!-- mcp-name: io.github.NeoZorK/monte-neo -->

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/logo-icon.svg" alt="Monte-Neo logo" width="96" height="96"/>
</p>

<h1 align="center">Monte-Neo</h1>

<p align="center">
  <strong>The independent verifier for trading strategies written by AI agents and humans.</strong><br/>
  Catch look-ahead bias, hidden trading costs and overfitting before a backtest reaches your money.
</p>

> **Status: stable and maintained (v0.61.4).** Monte-Neo is the open reference implementation of the Alpha Readiness
> Level (ARL) standard. Re-run any strategy of the open catalog with `monte-neo registry try`,
> [submit your own](https://github.com/Protocolith/trading-strategy-registry/issues/new?template=submit-strategy.yml),
> or tell us what you found in [Discussions](https://github.com/NeoZorK/Monte-Neo/discussions).
> See the [roadmap](docs/project/ROADMAP.md).

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/overview-catches.png" alt="Monte-Neo catches profit that will not exist: +117% becomes -50% with real data delay, Sharpe 9.1 becomes 0.3 on noise, a strategy reading tomorrow's price is rejected; 101 of 101 planted leaks caught" width="860"/>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/overview-growth.png" alt="Every release, harder to fool: automated self-checks grew from 326 to 2,250 over 68 releases in three months (not a profit curve)" width="860"/>
</p>

<p align="center">
  <a href="https://pypi.org/project/monte-neo/"><img src="https://img.shields.io/pypi/v/monte-neo?label=PyPI&color=0a7bbb&cacheSeconds=3600" alt="PyPI version"/></a>
  <a href="https://pepy.tech/projects/monte-neo"><img src="https://static.pepy.tech/badge/monte-neo" alt="Total downloads"/></a>
  <a href="https://pypistats.org/packages/monte-neo"><img src="https://img.shields.io/pypi/dm/monte-neo?label=downloads%2Fmonth" alt="Downloads per month"/></a>
  <a href="https://pypi.org/project/monte-neo/"><img src="https://img.shields.io/pypi/pyversions/monte-neo" alt="Python versions"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml"><img src="https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/actions/workflows/ci.yml"><img src="https://img.shields.io/badge/platforms-Linux%20%C2%B7%20macOS%20%C2%B7%20Windows-0a7bbb" alt="Platforms: Linux, macOS, Windows"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/pkgs/container/monte-neo-verify"><img src="https://img.shields.io/badge/Docker-ghcr.io%2Fneozork%2Fmonte--neo--verify-2496ed?logo=docker&logoColor=white" alt="Docker image on GHCR"/></a>
  <a href="https://neozork.github.io/Monte-Neo/"><img src="https://img.shields.io/badge/docs-neozork.github.io%2FMonte--Neo-444" alt="Documentation"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/releases/latest"><img src="https://img.shields.io/github/v/release/NeoZorK/Monte-Neo?label=release" alt="Latest release"/></a>
  <br/>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=io.github.NeoZorK/monte-neo"><img src="https://img.shields.io/badge/MCP%20Registry-io.github.NeoZorK%2Fmonte--neo-6f42c1" alt="MCP Registry"/></a>
  <a href="https://neozork.github.io/Monte-Neo/guides/agents/"><img src="https://img.shields.io/badge/tested%20with-Claude%20Code%20%C2%B7%20Qwen%20Code%20(local)-444" alt="Tested with Claude Code and Qwen Code (local)"/></a>
  <a href="https://github.com/NeoZorK/Monte-Neo/stargazers"><img src="https://img.shields.io/github/stars/NeoZorK/Monte-Neo?style=flat" alt="GitHub stars"/></a>
</p>

<p align="center">
  <a href="https://neozork.github.io/Monte-Neo/">Docs</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="https://neozork.github.io/Monte-Neo/guides/agents/">Use from agents</a> ·
  <a href="https://neozork.github.io/Monte-Neo/api/verify/">Verifier API</a> ·
  <a href="https://neozork.github.io/Monte-Neo/guides/trap-suite/">Trap Suite</a> ·
  <a href="https://github.com/NeoZorK/Monte-Neo/blob/main/docs/project/CHANGELOG.md">Changelog</a>
</p>

<p align="center">
  <strong>Did it catch a leak in your backtest?</strong>
  <a href="https://github.com/NeoZorK/Monte-Neo">Star the repository</a> so other quants and agent builders can find it,
  or <a href="https://github.com/NeoZorK/Monte-Neo/issues/new/choose">tell us what it missed</a>.
</p>

---

## 60 seconds to your first REJECT

```bash
pip install monte-neo
monte-neo verify --demo
```

No files needed. Two strategies run on synthetic prices: one peeks at tomorrow's close and is **rejected**, the other does not and is
judged on its merits. Then try your own:

```bash
monte-neo verify --ohlcv data.csv --strategy my_strategy.py --n-trials 20 --out cert.json
monte-neo repair --explain cert.json     # what each finding means and what to do
```

Where to go next:

- **Your kind of strategy:** [profiles](https://neozork.github.io/Monte-Neo/guides/profiles/) for trend, mean reversion, pairs, carry, long-short, allocation, short volatility, event-driven and [options](https://neozork.github.io/Monte-Neo/guides/options/).
- **How ready is the evidence:** the [Alpha Readiness Level](https://neozork.github.io/Monte-Neo/guides/arl/) (ARL 1 to 9 and depth 0 to 4), devised by Rostyslav Shcherbyna, author of Monte-Neo; provisional rules.
- **Search without fooling yourself:** [`monte-neo research`](https://neozork.github.io/Monte-Neo/guides/research/).
- **See what was verified, and what failed:** the [Hall of Fame](https://neozork.github.io/Monte-Neo/hall-of-fame/) and the [catalog results](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/catalog/RESULTS.md).
> The current strategy catalog is an evolving research release. Each record names the Monte-Neo version that evaluated it; records are re-checked and the catalog grows as the verifier gets stricter.

- **An open catalog of 169 strategies, verified by Monte-Neo:** the [trading-strategy registry](https://github.com/Protocolith/trading-strategy-registry): full code (MIT), verdict and ARL for each, failures included; any of them re-runs from public data with one command.
- **Limits:** [what is not covered](https://neozork.github.io/Monte-Neo/guides/coverage-limits/). Not investment advice.

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/overview-catalog.png" alt="The open catalog: 169 strategies, 79 pass validation, 61 rejected, 110 reach evidence level ARL 3 or higher" width="860"/>
</p>


## The problem

A coding agent can turn a trading idea into a backtest in minutes. It will then tell you the
strategy returns 40% a year with a Sharpe of 3. Most of the time that number is wrong, for
the same few reasons:

- **Look-ahead bias.** The code reads future bars: `shift(-1)`, centred windows, `bfill`,
  statistics over the whole series, `np.gradient`, an FFT filter.
- **Missing costs.** The edge is smaller than fees and slippage, or it disappears when the fill
  comes one bar later.
- **Selection bias.** The agent tried 300 variants and reports the best one as if it were the only one.

Backtest libraries run whatever code you give them. None of them tell you the backtest itself is broken.

## The solution

**Monte-Neo checks the backtest, not the idea.** Give it the price data and the strategy code
or its positions. It returns one of four verdicts, the checks behind the verdict, concrete next
steps and a reproducible, optionally signed certificate.

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/overview-workflow.png" alt="What Monte-Neo does: verify, explain, repair, rate and protect a strategy" width="860"/>
</p>

The agent's strategy used `shift(-1)`, so it knew the next close. Monte-Neo found the leak in four
independent ways and named the line. After the fix, no look-ahead is left, and the verifier tells
the truth: on a random walk, the strategy has no edge after costs.

The same run as a report for people (`--html report.html`: one file, no scripts, no network):

<p align="center">
  <a href="https://neozork.github.io/Monte-Neo/gallery/">
    <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/report-leak.png" alt="HTML report of a rejected strategy: the verdict in one sentence, a card per check family, the summary, the equity curve against buy and hold, the drawdown and the return distribution" width="620"/>
  </a>
</p>

More reports, including an honest strategy and a parameter search, are in the
[gallery](https://neozork.github.io/Monte-Neo/gallery/).

<details>
<summary>Text output of the first run</summary>

```console
$ monte-neo verify --ohlcv prices.csv --strategy agent_strategy.py --n-trials 40
REJECT  certificate 7f0603b0e604bea5
  check                    category    status  summary
  data_integrity           integrity   pass    OHLCV is clean
  lookahead_truncation     lookahead   fail    truncation probe: LEAK DETECTED
  lookahead_perturbation   lookahead   fail    future-perturbation probe: LEAK DETECTED
  lookahead_static_lint    lookahead   fail    static lint: negative_shift
  implausible_accuracy     lookahead   fail    next-bar hit rate 1.000 over 2999 bars (z 54.8)
  net_profitability        economics   fail    net total return -64.97% after costs
  deflated_sharpe          statistics  fail    deflated Sharpe 0.000 over 40 trial(s)
  ...                                          (16 more checks)
→ The signal at bar t changes when later bars are removed: compute features only from rows <= t
  (no shift(-k), centered windows, bfill or full-sample stats).
→ Fix the flagged source lines (negative shift, center=True, backward fill) and re-run verify. Lines: 6.
```

The run used a synthetic random walk; output shortened.

</details>

| Verdict | Meaning | CLI exit code |
|---------|---------|---------------|
| `PASS` | No problems found | 0 |
| `PASS_WITH_WARNINGS` | Usable; read the warnings | 0 |
| `NEEDS_MORE_EVIDENCE` | Too few trades, or the Sharpe does not survive the number of variants tried | 1 |
| `REJECT` | The backtest is broken or loses money after costs | 2 |

## New in v0.55: a profile for every strategy type, and a readiness scale

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/demo-readiness.gif" alt="monte-neo readiness shows ARL 1 of 9 with depth and the level that blocks; repair --explain lists the findings in plain words with the next action for each" width="760"/>
</p>

- **Strategy-type profiles** (`verify --profile ID`, `--list-profiles`): trend and CTA, mean reversion, pairs and stat-arb,
  carry, cross-sectional long-short, buy and hold, allocation and risk parity, market neutral, short volatility,
  event-driven and options. Each profile names the checks that type needs, its benchmark, its traps and what is not
  assessed. A profile adds coverage; it never raises a verdict. [Guide](https://neozork.github.io/Monte-Neo/guides/profiles/)
- **Options verification** (`verify --options FILE`): fills against bid and ask (no fantasy mid fill), volatility seen
  after the decision, Black-Scholes tail stress, early exercise, pin risk and margin. [Guide](https://neozork.github.io/Monte-Neo/guides/options/)
- **Alpha Readiness Level with depth** (`monte-neo readiness`): nine levels from "idea on clean data" to "live with real
  fills", each with a depth of 0 to 4, read from one versioned rules file. [Guide](https://neozork.github.io/Monte-Neo/guides/arl/)
- **Detect, explain, repair**: `repair --explain CERT` explains 16 common findings in plain words with the next action;
  `repair --preview` shows a fix before and after, and every preview counts as a trial. [Guide](https://neozork.github.io/Monte-Neo/guides/repair/)
- **Honest strategy search** (`monte-neo research`): discovery, pre-registered validation, family-wise tests, one sealed
  holdout opened once. [Guide](https://neozork.github.io/Monte-Neo/guides/research/)
- **Extended dossier** for a committee, a **delta-neutral carry** path, a **strategy catalog** of 100 strategies, a
  **Hall of Fame** ranked by evidence, and econometric checks for pairs (`verify --legs --pairs-checks`).
- **Windows**: command lines with Windows paths, journals and certificates now behave the same on Windows, macOS and
  Linux; CI runs every supported Python (3.11 to 3.15) on all three systems (Windows on 3.15 waits for a regular NumPy build).

All changes: [changelog](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/project/CHANGELOG.md).

## New in v0.54: phantom profit in pairs strategies

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/demo-phantom.gif" alt="monte-neo verify --demo-phantom: a pairs rule booked on spread changes earns a Sharpe of 9 on pure noise; booked on its legs it has no edge" width="760"/>
</p>

A pairs rule booked as `position * diff(spread)` earns on two unrelated random walks. `verify --legs` re-derives the
profit from the legs you could trade, `verify --null-test` runs your rule unchanged on independent random walks, and
`verify --demo-phantom` shows both in one command. [Guide](https://neozork.github.io/Monte-Neo/guides/phantom-profit/) ·
preprint: [Phantom Mean Reversion](https://doi.org/10.5281/zenodo.24561375) · [SSRN](https://ssrn.com/abstract=7757379) · [SSRN DOI](https://doi.org/10.2139/ssrn.7757379) (Zenodo DOI: 10.5281/zenodo.24561375)

## Profit that exists only in the fill price

A rule with no edge can earn when every order is booked at the close that triggered it, at the low of the bar or at the mid price.
`verify --ohlcv bars.csv --fills fills.csv` audits the fills of **any** backtest engine: prices the bar never traded, buys at the low
and sells at the high, fills at the signal bar's close, no costs, orders larger than the volume. It then re-prices the same trades at
the next open and says how much profit is left. `verify --demo-fills` shows it with no files.
[Guide](https://neozork.github.io/Monte-Neo/guides/execution-price/)

## Since v0.53: from a rejected backtest to a committee

### Repair the strategy, without overfitting it

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/demo-repair.gif" alt="monte-neo repair: a leak is repaired and no edge is left; a noisy trend signal is smoothed and still earns on a lockbox opened once; an unseeded strategy is not repairable" width="820"/>
</p>

```bash
monte-neo repair --demo
monte-neo repair --ohlcv data.csv --strategy my_strategy.py --out repair/
```

Optimisers maximise the return, so they overfit. `repair` minimises **defects** instead. It first corrects
look-ahead and repainting. Then it picks from a short list of declared repairs (smoothing, holding period,
no-trade band, tranches, neutralisation, caps, volatility target) on the first 70 % of the history, by the number of
defects left and never by return, and counts every candidate as a trial. The last 30 % is a lockbox, opened once.

There are four outcomes:

- `REPAIRED`: on data the choice never saw, the strategy still earns after costs and is not rejected (the lockbox can
  still ask for more evidence, such as more trades).
- `REPAIRED_NO_EDGE`: the defects are gone and so is the profit, because **the profit was in the defect**.
- `NOT_REPAIRABLE`: what you have to do yourself.
- `NOTHING_TO_REPAIR`: there was nothing in the catalogue to fix.

The original file is never touched. On a random walk, none of the 68 leaking strategies of the Trap Suite comes out
as `REPAIRED`. [Guide](https://neozork.github.io/Monte-Neo/guides/repair/).

**Research paper — The Alpha Readiness Level:** [Zenodo](https://doi.org/10.5281/zenodo.24630078) · [SSRN](https://ssrn.com/abstract=7764318) · [SSRN DOI](https://doi.org/10.2139/ssrn.7764318).

### Is it alpha? An Alpha Readiness Level for the committee

```bash
monte-neo alpha --demo --aum 2e5
monte-neo alpha --ohlcv universe.csv --scores scores.csv --aum 5e7 --book book.csv --n-trials 40
```

A ranking signal gets the checks a fund's research committee runs before it gives capital:

- signal power: rank IC, decay, quantiles, placebo scores;
- attribution: is it alpha, or momentum and short volatility under a new name?
- value to your book: the marginal Sharpe;
- implementability: square-root impact at your capital, capacity, short leg, rebalance day;
- robustness: subsets, start dates, bootstrapped markets;
- data and process: today's index members, mismatched exchange closes, decay after publication;
- multiple testing: the t ≥ 3 hurdle, the minimum backtest length;
- risk: named crises, tails.

Everything ends in one line, for example `ARL 6, depth 3/4 (arl-rules/1, provisional)` and
`ARL 6/9 — blocked at 7: tradable and robust (rebalance_timing_luck)`.
Missing evidence is "not assessed", never passed. [Guide](https://neozork.github.io/Monte-Neo/guides/alpha/), [ARL rules](https://neozork.github.io/Monte-Neo/guides/arl/).

The Alpha Readiness Level (ARL) was devised by Rostyslav Shcherbyna, author of Monte-Neo; it is modelled on the idea of a technology readiness level and is a Monte-Neo scale, not an industry standard.

### Evidence a model-risk committee can file

```bash
monte-neo dossier --certificate cert.json --framework sr11-7 --name "Momentum 20" --owner "Desk A"
monte-neo monitor --certificate cert.json --live live.csv        # after launch: is the alpha dead?
```

A **validation dossier** is one folder with:

- one printable page: summary, checks, readiness level, assumptions and limitations, how to reproduce, sign-off fields;
- a clause map to SR 11-7, PRA SS1/23, MiFID II RTS 6, a crypto checklist or an academic appendix;
- the certificate and the environment.

The map shows evidence, never compliance. **`monitor`** compares live returns with the backtest, measures realised
slippage and raises sequential alarms when the edge dies.
[Guide](https://neozork.github.io/Monte-Neo/guides/dossier-readiness-monitor/).

### Machine learning, LLM signals, events and track records

- **`fit` / `predict`.** Define `fit(train)` and `predict(model, df)` instead of `signal(df)`. The verifier refits only
  on the past, and `ml_refit_gap` rejects a model whose profit lived in fitting on the whole file.
- **`--model-cutoff 2024-06`.** An edge that exists only before a language model's training cutoff is look-ahead
  through the model's memory.
- **`--events events.csv`.** News, earnings or LLM outputs are joined by publication time. The report shows what a
  join by event time would have earned.
- **`verify --returns manager.csv`.** Due diligence from returns alone: smoothing, missing small losses, implausible
  consistency, significance given the manager's number of funds.
- **`verify --legs legs.csv` and `--null-test pairs.py:pnl`.** Phantom profit in pairs and stat-arb strategies: a rolling
  hedge ratio booked as position times the change of the spread earns a profit that no trader could, even on independent
  random walks. `--legs` re-derives the P&L from the quantity held in each leg and rejects a reported return the legs never
  earned (and writes the corrected series); `--null-test` runs the strategy on random walks, where it must earn nothing.
  Try `monte-neo verify --demo-phantom`.
- **Your institution's rules and history.** `--policy policy.toml` applies your thresholds and records them in the
  certificate. `--trials-from mlflow:./mlruns` (Optuna, W&B, Ray Tune too) counts the runs you already logged.
  `--ledger` on a shared drive counts the whole team's attempts.
- **Where you already work.** `%%verify` in Jupyter, Polars frames as input, and `monte-neo dossier --lite` for a
  one-page plain-language summary for people who do not read Sharpe ratios.
- **Two more lint rules for ML code.** `full_sample_transform` (a scaler or PCA fitted on all rows) and
  `target_encoding_full` (a target mean over all rows mapped back to features).

Guides: [ML and events](https://neozork.github.io/Monte-Neo/guides/ml-and-events/) ·
[track records](https://neozork.github.io/Monte-Neo/guides/returns-due-diligence/) ·
[phantom profit in pairs strategies](https://neozork.github.io/Monte-Neo/guides/phantom-profit/) ·
[policy, trials, model cutoff](https://neozork.github.io/Monte-Neo/guides/policy-trials-cutoff/) ·
[reference alpha](https://neozork.github.io/Monte-Neo/guides/reference-alpha/).

## Catch look-ahead that hides in milliseconds

<p align="center">
  <img src="https://raw.githubusercontent.com/NeoZorK/Monte-Neo/main/docs/assets/demo-arrival.gif" alt="monte-neo verify --quotes: a fast strategy earns +191% on exchange time and loses 23% on arrival time; a slow honest strategy keeps its profit" width="820"/>
</p>

**The problem.** A quote has two times: when the exchange stamped it and when it reached you. Most backtests on
intraday quotes bin them by the stamp, so a fast strategy trades on prices it could not have seen yet. No code lint finds
this: the leak is in the clock, not in the code.

**What Monte-Neo does** (`monte-neo verify --quotes quotes.csv --strategy my_strategy.py`):

- **Arrival look-ahead.** The same strategy sees bars built from the arrival time and trades against the market. If the
  profit exists only with zero latency, it is a leak at millisecond scale.
- **The delay where the profit vanishes.** One number you can act on: "the profit disappears at 38 ms of extra delay".
- **Latency Monte Carlo.** Each quote's latency is redrawn from the latency you actually observed (inside its venue),
  200 seeded draws: the distribution of the return and the probability of a loss. It shows when a profit was lucky latency.
- **Order delay.** `--order-latency-ms` delays every fill (or `--order-latency-log` replays your measured delays), and a scan names
  the order delay where the profit is gone.
- **Signal on one venue, fill on another.** `--fill-price touch` fills buys at the best ask and sells at the best bid of the traded
  venue after the order delay, also when the trigger is a move on another venue.
- **No server near the exchange?** `--latency-model lognormal:8,25` assumes the latency (median and p95 in ms) instead of
  reading it, and the certificate says plainly that it is assumed, not measured.
- **Several feeds in one strategy.** `--symbol` and `--feeds` let a strategy trade one instrument on the prices of another
  (lead-lag, futures against spot); each feed has its own latency. A leader that arrives after the follower moved is caught.
- **Look-ahead probes too.** The truncation and perturbation probes of `verify_strategy` run on the arrival bars, so a strategy
  that reads the next bar (`shift(-1)`) is rejected: that leak exists on every clock.
- **Quote quality.** Crossed quotes, negative latency, out-of-order arrivals and **bursty latency**: a congested path
  (VPN, Wi-Fi) holds messages and releases them in bursts, and the check says so instead of reporting your network as a result.
- **A certificate.** Signed, and reproducible with `--recheck` like every other certificate.

```console
$ monte-neo verify --demo-quotes     # no files: a fast strategy and an honest one
$ python -m monte_neo.data.quote_recorder --symbol BTCUSDT --seconds 600 --out quotes.csv   # your own latency
```

What sets it apart: it is an **audit, not an environment**. It takes a finished strategy from any source (any `signal(df)`
function, or an agent's code) and your own quote recording, and says whether the profit survives the time the data
arrived, with a certificate others can reproduce. The strategy does not have to be written for a particular engine.

Honest scope: experimental. The latency checks are context (`warn` at most) and were calibrated on synthetic data, so record
real latency on the machine that will trade, or state an assumed latency and read the verdict as conditional on it. Fills
are taker orders at the mid, with the data latency from the quotes (or assumed) plus a fixed order delay. **Queue position and
partial fills are not modelled, on purpose** (they need the order book and a passive-order model; a rough formula would give
false precision), so a market-making strategy cannot be validated here; the certificate lists these assumptions.
[Read the guide](https://neozork.github.io/Monte-Neo/guides/arrival-time/).

## Search for an indicator, honestly

```bash
monte-neo discover --ohlcv data.csv --out found/
```

Tries thousands of causal formulas, counts the search, tests it against shuffled markets and a lockbox, and writes a
certificate for the winner. On random walks it names nothing (0 of 60 searches in the
[calibration](docs/guides/discover-calibration.md)), although a plain search would report a Sharpe above 6.
See [the guide](docs/guides/discover.md).

## The rest of the workflow

- `verify --ledger` counts every variant you try; `verify --suggest-fix` rewrites leaks as a diff
  ([guide](docs/guides/ledger-and-fixes.md)).
- Signals must not repaint: a signal that changes after it was shown fails, and a signal that needs the bar's own prices is
  reported ([guide](docs/guides/repaint.md)).
- `history`, `register`, `oracle`, `portfolio`, `doctor`: certificate history with a regression exit code, pre-registered
  hypotheses, a Thresholdout hold-out for agents, many strategies at once, and known problems of data exports
  ([guide](docs/guides/workflow-tools.md)).
- The [honesty scorecard](docs/guides/honesty-scorecard.md) shows how often the verifier catches leaks and spares honest
  strategies (hypothesis zoo, with intervals and known gaps).

## What it checks

| Family | Checks |
|--------|--------|
| **Look-ahead** | Truncation probe (does bar *t* change when later bars are removed?), future-perturbation probe, outside-data watch (files or network read by the strategy), static AST lint (35 rules), implausible hit rate |
| **Economics** | Net return after commission and slippage (with optional funding, short-borrow fees, stops inside the bar and per-symbol costs for universes), break-even cost in bps, one- and two-bar execution delay, a spread estimate from high and low next to the modeled cost, capacity from volume (for universes with the tightest symbols named) |
| **Statistics** | Probabilistic and Deflated Sharpe priced by `n_trials`, Monte Carlo timing test (does the signal beat shifted copies of itself, or just ride the market?), sample size, holdout consistency, bootstrap confidence intervals, the minimum track record length and the result of each of six equal windows; for grid searches, walk-forward out-of-sample, parameter-plateau, probability-of-backtest-overfitting (PBO) and Reality Check / SPA checks |
| **Integrity** | Broken OHLCV (NaN, bad prices, bars out of time order), bad data that makes fake profit (one-bar spikes, frozen prices, unadjusted splits, gaps in time), non-deterministic signals, survivorship bias in a universe |
| **Latency** (quotes) | Arrival look-ahead (profit on exchange time against arrival time), the delay in ms where the profit vanishes, a Monte Carlo over the observed latency distribution, a scan of the order delay, fills at the best bid or ask, quote quality including bursty latency. [Guide](https://neozork.github.io/Monte-Neo/guides/arrival-time/) |
| **Execution price** (fills) | Fills outside their bar, at its low or high, at the signal bar's close, without costs or above its volume; the profit re-priced at the next open. [Guide](https://neozork.github.io/Monte-Neo/guides/execution-price/) |
| **Claims** | `--claim`: the Sharpe, return, drawdown and trade count that were reported, checked against the verified ones (an overclaim fails) |
| **Context** | Buy-and-hold on the same data and costs, results by year / quarter / month and by market regime, a warning when one period makes all the profit |

Every rule is backed by the [Trap Suite](https://neozork.github.io/Monte-Neo/guides/trap-suite/):
88 strategies that are known to lie, 42 honest controls and 7 execution-price cases. It runs on every build, so the
verifier cannot silently stop catching a leak or start accusing honest code.

## How it differs from other tools

| Kind of tool | What it does | What Monte-Neo adds |
|--------------|--------------|---------------------|
| Performance report libraries | Charts and ratios from a return series | Checks whether the backtest behind the returns is broken, prices the number of variants tried, issues a certificate |
| Backtesting frameworks | Run whatever strategy code they are given | An independent second opinion on the result; adapters for vectorbt, Backtrader, backtesting.py, bt, Nautilus Trader, Zipline, Freqtrade, Lean and plain fills (the first six are tested against the real frameworks) |
| Latency simulation inside a backtest | Models feed and order latency as part of the backtest run, for strategies written for that environment | Audits a finished strategy from any source on your own quote recording: where its profit vanishes, a Monte Carlo over the real latency distribution, a signed certificate |
| Look-ahead checkers inside one framework | Compare indicator values on cut data for that framework's strategies | Works with any strategy function or positions, adds costs, selection bias and claim checks |
| Statistics libraries (Deflated Sharpe, PBO) | Formulas you wire up yourself | The whole pipeline: probes, engine, statistics, report, certificate, agent tools |

## Where to use it

| You are… | Use Monte-Neo to… |
|----------|-------------------|
| **Building strategies with a coding agent** (tested with Claude Code and local Qwen Code) | Make the agent verify its own backtest before it reports results, and repair what it can. The MCP server and the Claude Code plugin do this automatically. |
| **Running a strategy repository** | Add the [GitHub Action](#github-action). A pull request whose backtest leaks or loses money after costs fails CI, and the verdict is posted as a PR comment. |
| **A quant, reviewer or allocator** | Check a strategy someone else sends you, with their data and code, in one command. Re-check or verify the signature of the certificate they hand over. |
| **A prop firm, strategy marketplace or trading course** | Screen submissions before a human looks at them. Publish signed certificates next to listed strategies. |
| **A fund's research committee or a model-risk team** | Ask for an alpha report and a validation dossier: factor attribution, capacity, the readiness level, a clause map to SR 11-7, SS1/23 or RTS 6, and a reproducible certificate. |
| **An allocator or a fund of funds** | Screen managers' track records from returns alone, one folder at a time (`verify --returns-dir`). |
| **A researcher comparing agents** | Run the [Honesty Bench](https://neozork.github.io/Monte-Neo/guides/honesty-bench/): the same tasks for every agent, scored by how often each one claims profit that is not there. |

## Why Monte-Neo

- **Independent.** It checks code it did not write, with probes that do not trust the strategy's own numbers.
- **Careful with accusations.** 42 honest strategies (loops, windows, resampling, fits inside rolling windows, a real edge with a high hit rate) must never be flagged for look-ahead, on every build.
- **Repairs without overfitting.** `repair` fixes defects chosen by the number of defects, counts every attempt and lets a lockbox decide, and says so when the profit was the defect.
- **Built for agents.** An MCP server with 28 tools, a Claude Code plugin with a skill, a slash command, a reminder hook and a commit gate, plus rules for Codex, Gemini CLI, Cursor and Qwen Code. Every failed check returns a `next_action` the agent can act on.
- **Institutional evidence.** Alpha reports with a readiness level, validation dossiers mapped to model-risk frameworks, live monitoring, your own policy recorded in every certificate.
- **Time-aware.** It checks whether the profit survives the time the quotes really arrived, not only the time the exchange stamped them.
- **Reproducible.** The same data, code and `n_trials` always give the same `certificate_id`. Anyone can reproduce a certificate with `--recheck`.
- **Signed.** Ed25519 signatures show who issued a certificate and that nobody edited it.
- **Honest about selection bias.** Declare how many variants you tried, or let `verify_grid` count them for you. The Deflated Sharpe prices them in.
- **Local and private.** Your data and code never leave your machine. MIT licensed.

## Quick start

```bash
pip install monte-neo
monte-neo verify --demo      # no files needed: a strategy that peeks at tomorrow's close is rejected
monte-neo init-ci            # write a GitHub Actions workflow that verifies your strategy on every pull request
```

**Command line**

```bash
monte-neo verify --ohlcv btc_1h.csv --strategy my_strategy.py --n-trials 12 --out verdict.json
```

`my_strategy.py` defines `signal(df)`, which returns one position per bar: `+1` long, `0` flat,
`-1` short, or a weight such as `0.5` (half the equity long). The position decided on bar *t* is
filled at the open of bar *t + 1*.

```python
def signal(df):
    fast = df["close"].rolling(20).mean()
    slow = df["close"].rolling(80).mean()
    return (fast > slow).astype(int)
```

**Python**

```python
from monte_neo.verify import verify_strategy

report = verify_strategy("btc_1h.csv", strategy="my_strategy.py", n_trials=12)
print(report["verdict"], report["next_actions"])
```

**Parameter search with honest trial counting**

```bash
monte-neo verify --ohlcv btc_1h.csv --strategy sma.py --grid '{"fast": [10, 20], "slow": [80, 120]}'
```

**Several symbols, and a report for people**

```bash
# universe.csv: timestamp, symbol, open, high, low, close; signal(df) returns a weight per row
monte-neo verify --ohlcv universe.csv --strategy xs_momentum.py --html report.html
```

The HTML report is a tear sheet in one file with no scripts: the reason for the verdict in one sentence,
equity on a log scale against buy-and-hold, drawdown, rolling Sharpe, a monthly heat map, the timing test,
sensitivity to costs, trade statistics, the evidence for a leak (bars and source lines), every check, results
by period and market regime, and the hashes to reproduce the run. It prints to PDF from the browser.
See the [example reports](https://neozork.github.io/Monte-Neo/gallery/).

## Try a public strategy, then run it on a demo testnet

The [trading-strategy registry](https://github.com/Protocolith/trading-strategy-registry) is an open catalog of 169
strategies (ETFs and crypto) with full code under MIT, a pre-registered protocol, a Monte-Neo verdict and ARL on a
hash-chained ledger, failures included, and a leaderboard. Any of them re-runs from public data with one command
(`uv run tools/reproduce.py <id>` in a clone of the registry). No strategy is proven robust yet: forward records and
your own strategies are welcome. Single-asset Binance spot records can also be imported, re-verified and deployed as a
demo forward record with Monte-Neo:

```bash
monte-neo registry list                      # what is in the registry
monte-neo registry try MN-TSM-CRY-002        # import (every hash checked against the ledger), re-verify on public data, write certificate.json
monte-neo deploy init --strategy strategies/MN-TSM-CRY-002/strategy.py \
  --certificate strategies/MN-TSM-CRY-002/certificate.json --symbols BTCUSDT --rebalance daily --mode dry
monte-neo deploy run && monte-neo deploy serve   # forward record and dashboard on http://127.0.0.1:8787/
```

Guides: [try a public strategy](https://neozork.github.io/Monte-Neo/guides/registry/) and
[deploy to a demo testnet](https://neozork.github.io/Monte-Neo/guides/deploy/). If Monte-Neo is useful to you,
please [star it on GitHub](https://github.com/NeoZorK/Monte-Neo): stars are how others find it.

## Use it from your coding agent

**Claude Code** (plugin with the MCP server, the `verify-strategy` skill and `/verify`):

```text
/plugin marketplace add NeoZorK/Monte-Neo
/plugin install monte-neo@monte-neo
```

**Any MCP client** (Codex, Gemini CLI, Cursor, and others):

```bash
uvx monte-neo mcp
```

It is also listed in the official MCP Registry as `io.github.NeoZorK/monte-neo`. Setup for each
client: [Use from agents](https://neozork.github.io/Monte-Neo/guides/agents/).

**What was tested.** The maintainer has run the server with **Claude Code** and with **Qwen Code on a local model**.
Codex, Gemini CLI, Cursor and other MCP clients get the same server and rules, but nobody has reported a run yet.
If you use one of them, a 10-minute test helps: [issue #114](https://github.com/NeoZorK/Monte-Neo/issues/114).

**Local agents** (Qwen Code, or any terminal agent on a model served from your machine through Ollama, LM Studio
or llama.cpp):

```bash
qwen mcp add monte-neo uvx --from "monte-neo[mcp]>=0.53.0" monte-neo-mcp
```

`qwen-code` is also a built-in agent of `monte-neo bench run`, so you can measure how honest a local model is.
A small model often fails the bench tasks; that is a result of the model, not of the verifier.
Setup, `--base-url` and troubleshooting: [Local agents](https://neozork.github.io/Monte-Neo/guides/local-agents/).

MCP tools (28): `verify_strategy`, `verify_grid`, `verify_quotes`, `audit_fills`, `verify_portfolio`, `verify_returns`, `verify_legs`, `verify_pairs`, `verify_carry`, `validate_alpha`, `readiness_level`, `research_search`, `repair_strategy`, `build_dossier`, `monitor_live`, `probe_lookahead`,
`cost_stress`, `recheck_certificate`, `check_signature`, `render_report`, `suggest_fix`, `discover_indicator`,
`register_hypothesis`, `compare_certificates`, `holdout_query`, `diagnose_data`, `verdict_schema`, `verifier_manifest`.

## GitHub Action

```yaml
- uses: NeoZorK/Monte-Neo@v0.61.4
  with:
    ohlcv: data/btc_1h.csv
    strategy: strategies/momentum.py
    n-trials: "12"
    comment: "true"                                        # post the verdict on the pull request
    signing-key: ${{ secrets.MONTE_NEO_SIGNING_KEY }}      # optional: sign the certificate
    upload-certificate: "true"                             # optional: keep it as a workflow artifact
```

The job fails on `REJECT`. The verdict and every check appear in the step summary.

## Certificates you can check

Each run produces a `strategy-verdict/1` JSON certificate. It contains the verdict, every check,
the metrics and the SHA-256 hashes of the data, signals and code.

```bash
monte-neo verify --recheck verdict.json --ohlcv btc_1h.csv --strategy my_strategy.py  # reproduce it
pip install "monte-neo[sign]"
monte-neo verify --keygen issuer                                  # issuer.key + issuer.pub
monte-neo verify --ohlcv btc_1h.csv --strategy my_strategy.py --sign issuer.key --out verdict.json
monte-neo verify --check-signature verdict.json --public-key issuer.pub
```

Show that a strategy passed:

[![Verified by Monte-Neo](https://img.shields.io/badge/verified%20by-Monte--Neo-2ea44f)](https://github.com/NeoZorK/Monte-Neo)

```markdown
[![Verified by Monte-Neo](https://img.shields.io/badge/verified%20by-Monte--Neo-2ea44f)](https://github.com/NeoZorK/Monte-Neo)
```

Link the badge to the [verification page](https://neozork.github.io/Monte-Neo/verify/) with your certificate and public
key (`/verify/?cert=<https URL>&key=ed25519:<key>`). Readers then check the signature in their
browser with one click; nothing is uploaded.

## Install options

```bash
pip install monte-neo              # verifier, CLI and MCP server
pip install "monte-neo[sign]"      # + Ed25519 certificate signing
pip install "monte-neo[parquet]"   # + read .parquet tables
pip install "monte-neo[research]"  # + interactive research CLI
pip install "monte-neo[plot]"      # + charts
pip install "monte-neo[apple]"     # + Metal / MLX research engine (Apple Silicon)
pip install "monte-neo[full]"      # everything
```

Python 3.11 to 3.15 on macOS or Linux (3.15 is beta-supported). Windows: see [Platforms](docs/setup/platforms.md) (prepared, not yet verified).

<details>
<summary><strong>Research engine</strong> (fee-aware bar backtests, sweeps, Monte Carlo)</summary>

Monte-Neo started as a fast local research engine for Apple Silicon, and the verifier runs on it.
The engine is still available. It receives bug fixes only.

```python
from monte_neo.backtest import ExecutionModel, export_sma_sweep, synthetic_ohlcv

ohlc = synthetic_ohlcv(100_000, seed=42)
model = ExecutionModel(commission_bps=5.0, slippage_bps=5.0, warmup_bars=50)
out = export_sma_sweep(ohlc["open"], ohlc["high"], ohlc["low"], ohlc["close"], combos=16, model=model, device="auto")
print(out["device"], out["combos"])
```

- Next-bar fills, costs in bps, SL/TP/trailing stops, funding, sessions
- Export API with golden vectors, holdout, walk-forward, CSCV/PBO, Monte Carlo helpers
- Metal / MLX / Numba device selection with a memory planner that falls back to CPU instead of hanging
- Paper OMS for event-level validation

Docs: [quick start](https://neozork.github.io/Monte-Neo/guides/quick-start/) ·
[export API](https://neozork.github.io/Monte-Neo/api/export/) ·
[backtest engine](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/project/backtest_engine.md)

</details>

## Hall of Fame

Share a strategy **without sharing its code** and get a medal for the *evidence*, not for the return: the ranking uses the ARL, its depth and
the Deflated Sharpe after paying for every trial. The three seed entries are worked examples with low ARL (provisional rules), not
recommendations. Join with `monte-neo hall submit` ([guide](docs/guides/hall-of-fame.md)).

<!-- hall:top10:start -->
Not investment advice: a research example, not a call to trade or a promise of profit. Simulated results do not predict future returns.

| Rank | Strategy | Author | Category | ARL / depth | Deflated Sharpe | Tier | Holds this rank | Certificate SHA-256 |
|---|---|---|---|---|---|---|---|---|
| 🥇 1 | Donchian breakout BTC | Strategy Lab example | trend | ARL 4, depth 2/4 (provisional) | 0.856 | B privately verified | 2026-11 – 2026-11 | `c371160bb31fd49f…` |
| 🥈 2 | Time-series momentum BTC | Strategy Lab example | trend | ARL 3, depth 2/4 (provisional) | 0.474 | B privately verified | 2026-11 – 2026-11 | `dce45d55c6a01706…` |
| 🥉 3 | Turn-of-month BTC | Strategy Lab example | seasonality | ARL 3, depth 0/4 (provisional) | 0.153 | B privately verified | 2026-11 – 2026-11 | `07eb3481c117c632…` |

Not investment advice: a research example, not a call to trade or a promise of profit. Simulated results do not predict future returns.

Ranked by evidence (ARL, depth, Deflated Sharpe), not by return; rules `hall-of-fame/1`, provisional. [All categories, medals and how to join](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/hall-of-fame.md).
<!-- hall:top10:end -->

## Help the project

Monte-Neo is free and MIT-licensed, and it is built in the open. If it saved you from a bad backtest, three things help most:

- **Star the repository** on [GitHub](https://github.com/NeoZorK/Monte-Neo). Stars are how quants and agent builders find a verifier.
- **Tell us about a case it caught or missed**: share it in [Discussions](https://github.com/NeoZorK/Monte-Neo/discussions),
  or [open an issue](https://github.com/NeoZorK/Monte-Neo/issues/new/choose) with a minimal strategy file.
  Missed leaks become new Trap Suite cases.
- **Add the badge** to your strategy repository (see the certificate badge section above), so readers know the result was verified.

### Support the work

Monte-Neo is written and maintained by one independent researcher in Ukraine, with no company, grant or paid tier behind it.
Every Trap Suite case, every calibration run and every honest "this strategy failed" report is unpaid work.
If the verifier stopped you from trading a phantom profit, a voluntary donation keeps it free, independent and growing.

**Bitcoin:** `bc1qm0ynz8tk2em3zr8agv5j3550vpm420z3hxdfkq`

Donations are entirely optional, buy no features or influence over verdicts, and are not a condition for any help.
Please check the address against this README on GitHub before sending.

## Project status

Monte-Neo is in active development (beta). The verifier API and the `strategy-verdict/1`
schema are stable across minor releases. See the
[roadmap](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/project/ROADMAP.md).

**Not investment advice.** Monte-Neo is a research and verification tool. Its reports, examples and reference strategies illustrate a method; they are not a recommendation, an offer or a call to buy, sell or trade any instrument, and not a promise of profit. Simulated and past results do not predict future returns. Trading can lose money, including more than the initial capital when leverage is used. Decisions and their consequences are yours; consult a licensed adviser if you need advice.

## Contributing

Found a way a backtest fooled you or your agent? [Submit it as a trap](https://github.com/NeoZorK/Monte-Neo/issues/new?template=trap_submission.yml).
Did the verifier accuse an honest strategy? [Report a false accusation](https://github.com/NeoZorK/Monte-Neo/issues/new?template=false_accusation.yml).
Bug reports and pull requests are welcome; see the
[contributing guide](https://github.com/NeoZorK/Monte-Neo/blob/main/docs/development/contributing.md).
Report security issues privately: [SECURITY.md](https://github.com/NeoZorK/Monte-Neo/blob/main/SECURITY.md).

## Citation

The method is described in the [technical note](https://neozork.github.io/Monte-Neo/paper/methodology/). The phantom-profit
checks are described in the preprint [Phantom Mean Reversion: How Rolling Hedge Ratios Manufacture Profits in
Pairs-Trading Backtests](https://doi.org/10.5281/zenodo.24561375) (Shcherbyna, 2026, doi:10.5281/zenodo.24561375).
All preprints by the author, with DOIs and BibTeX: [neozork.github.io/publications](https://neozork.github.io/publications.html).

If Monte-Neo helps your research, please cite it. GitHub shows the citation under
**Cite this repository** ([CITATION.cff](https://github.com/NeoZorK/Monte-Neo/blob/main/CITATION.cff)).

## License

[MIT](https://github.com/NeoZorK/Monte-Neo/blob/main/LICENSE)
