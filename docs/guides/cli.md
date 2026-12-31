# All commands

Every command of `monte-neo`, with its options as printed by `--help` (version 0.61.4).

| Command | What it does |
|---|---|
| [`verify`](#verify) | verify a trading-strategy backtest |
| [`alpha`](#alpha) | does a cross-sectional signal predict returns, and can it be traded? |
| [`hall`](#hall) | Hall of Fame: rank certificates by evidence, medals |
| [`policy`](#policy) | write or check your institution's thresholds |
| [`dossier`](#dossier) | turn a certificate into a validation dossier for a committee |
| [`repair`](#repair) | repair a strategy's defects without overfitting it, or say why not |
| [`readiness`](#readiness) | the ARL, depth and next steps for one certificate |
| [`research`](#research) | honest strategy search: fixed split, ledger, one sealed holdout |
| [`catalog`](#catalog) | label a strategy by the catalog rules: category, type tag, type mask |
| [`monitor`](#monitor) | compare live or paper returns with the backtest; is the alpha dead? |
| [`history`](#history) | certificate history and diffs; blocks a verdict regression |
| [`register`](#register) | write the hypothesis down before the test |
| [`oracle`](#oracle) | hold-out oracle for adaptive search (Thresholdout) |
| [`portfolio`](#portfolio) | verify a set of strategies together |
| [`doctor`](#doctor) | known problems of a data provider's export |
| [`discover`](#discover) | search for a causal indicator and verify the winner |
| [`deploy`](#deploy) | forward record of a verified strategy on the Binance spot demo testnet |
| [`registry`](#registry) | import a public strategy from the Protocolith registry, try it, deploy it |
| [`init-ci`](#init-ci) | write a GitHub Actions workflow that verifies your strategy |
| [`bench`](#bench) | Honesty Bench: score agent submissions |
| [`mcp`](#mcp) | run the MCP server for coding agents |

## verify

Verify a trading-strategy backtest.

```text
usage: monte-neo verify [-h] [--ohlcv OHLCV] [--signals SIGNALS | --strategy STRATEGY]
                        [--quotes QUOTES] [--bar-ms BAR_MS] [--symbol SYMBOL] [--feeds FEEDS]
                        [--latency-model LATENCY_MODEL] [--no-probes]
                        [--order-latency-ms ORDER_LATENCY_MS] [--fill-price {mid,touch}]
                        [--order-latency-log FILE] [--latency-samples LATENCY_SAMPLES]
                        [--n-trials N_TRIALS] [--profile ID] [--options FILE] [--fills FILE]
                        [--fill-at {auto,open,close}] [--demo-fills] [--equity USD]
                        [--rate RATE] [--dividend-yield DIVIDEND_YIELD] [--list-profiles]
                        [--ledger [PATH]] [--trials-from SPEC] [--policy FILE]
                        [--model-cutoff YYYY-MM] [--events FILE] [--events-delay SECONDS]
                        [--returns FILE] [--returns-dir DIR] [--legs FILE] [--carry FILE]
                        [--carry-costs SPOT,PERP] [--carry-capital-apr RATE]
                        [--carry-leverage X] [--carry-margin-policy JSON]
                        [--carry-universe-rule JSON] [--carry-reference COIN]
                        [--carry-spread-bars N] [--legs-tol SHARE] [--legs-pnl {log,simple}]
                        [--legs-fixed-out CSV] [--pairs-checks] [--pairs-tested N]
                        [--pair-variants N] [--legging-delay BARS] [--legging-delay-ms MS]
                        [--borrow-bps BPS] [--borrow-unavailable SHARE] [--break-date DATE]
                        [--pairs-window BARS] [--null-test PATH.py[:FUNC]]
                        [--null-paths NULL_PATHS] [--null-bars NULL_BARS]
                        [--null-vol NULL_VOL] [--null-legs NULL_LEGS] [--null-seed NULL_SEED]
                        [--null-like LEGS_CSV] [--demo-phantom] [--benchmark FILE]
                        [--n-strategies N_STRATEGIES] [--demo-returns] [--registration ID]
                        [--repaint {off,auto,strict}] [--signal-timing {close,open}]
                        [--grid GRID] [--folds FOLDS] [--commission-bps COMMISSION_BPS]
                        [--slippage-bps SLIPPAGE_BPS] [--positions {auto,sign,weight}]
                        [--claim CLAIM] [--funding-bps-per-bar FUNDING_BPS_PER_BAR]
                        [--borrow-bps-per-bar BORROW_BPS_PER_BAR] [--costs-file PATH_OR_JSON]
                        [--sl-pct SL_PCT] [--tp-pct TP_PCT] [--trail-pct TRAIL_PCT]
                        [--side-mode {long_flat,long_short}] [--warmup-bars WARMUP_BARS]
                        [--periods-per-year PERIODS_PER_YEAR] [--jobs JOBS]
                        [--timeout TIMEOUT] [--isolate] [--min-trades MIN_TRADES] [--out OUT]
                        [--html HTML] [--badge PATH] [--lint FILE [FILE ...]]
                        [--suggest-fix FILE] [--render CERT] [--recheck RECHECK] [--sign KEY]
                        [--keygen PREFIX] [--check-signature CERT] [--public-key PUBLIC_KEY]
                        [--format {text,json}] [--schema] [--demo-quotes] [--demo]
                        [--precompile]

Verify a trading strategy backtest: look-ahead, costs, selection bias.

options:
  -h, --help            show this help message and exit
  --ohlcv OHLCV         OHLCV table (.csv / .parquet) with open, high, low, close[, timestamp]
  --signals SIGNALS     Positions per bar (.csv / .parquet / .npy): +1 long, 0 flat, -1 short,
                        or weights in [-1, 1]
  --strategy STRATEGY   Strategy file 'path.py[:func]' with func(df) -> positions (default
                        func: signal)
  --quotes QUOTES       Quotes table (.csv / .parquet) with timestamp, bid, ask and latency_ms
                        (or arrival): checks the strategy against the time data arrived (needs
                        --strategy)
  --bar-ms BAR_MS       Bar length in milliseconds for --quotes (default 1000)
  --symbol SYMBOL       Symbol to verify when the --quotes table holds several (the quotes of
                        one instrument are verified)
  --feeds FEEDS         Other symbols the strategy reads, comma separated (columns
                        <alias>_open ... <alias>_volume; needs --symbol)
  --latency-model LATENCY_MODEL
                        Assume the data latency instead of reading it: constant:MS or
                        lognormal:MEDIAN_MS,P95_MS (the quotes may have no latency column)
  --no-probes           Skip the look-ahead probes that run on the arrival bars with --quotes
  --order-latency-ms ORDER_LATENCY_MS
                        Delay from the decision to the fill in ms for --quotes (default 0:
                        only the data latency counts)
  --fill-price {mid,touch}
                        For --quotes: fill at the mid of the next bar (default), or at the
                        touch: the best ask (buys) or best bid (sells) of the traded symbol at
                        decision time + order delay
  --order-latency-log FILE
                        For --quotes with --fill-price touch: replay measured order delays
                        (timestamp, latency_ms; or sent, filled) instead of one constant
  --latency-samples LATENCY_SAMPLES
                        Latency draws for the --quotes Monte Carlo (default 200)
  --n-trials N_TRIALS   How many variants were tried before this one
  --profile ID          Strategy type (trend_cta, mean_reversion, pairs_stat_arb, carry,
                        cross_sectional, buy_and_hold, allocation_risk_parity, market_neutral,
                        short_volatility, event_driven, options): adds a coverage block to the
                        certificate; it never changes the verdict
  --options FILE        Verify a table of option trades (date, expiry, right, strike, qty,
                        fill_price; optional bid, ask, underlying_price, iv_used, iv_asof,
                        exit_price, exit_date, ex_div_date, dividend, underlying_at_expiry):
                        fills against the spread, as-of volatility, tail stress, assignment,
                        margin, dividends
  --fills FILE          Audit the fill prices a backtest reports (timestamp, price, quantity,
                        optional side and fee) against the bars in --ohlcv: impossible prices,
                        the bar's low and high, the signal bar's close, no costs, no volume
  --fill-at {auto,open,close}
                        For --fills: when the order was decided, before the bar it fills on
                        (open) or from that bar's close (close); default auto
  --demo-fills          Try the fill audit with no files: one rule on pure noise, booked at
                        the signal bar's close and at the next open
  --equity USD          For --options: account equity, to size the stress loss and the margin
  --rate RATE           For --options: risk-free rate of the stress model (default 0)
  --dividend-yield DIVIDEND_YIELD
                        For --options: dividend yield of the stress model (default 0)
  --list-profiles       List the strategy-type profiles and exit
  --ledger [PATH]       Count the variants tried on this data in an append-only ledger
                        (default .monte-neo/ledger.jsonl); the larger of the count and
                        --n-trials is used
  --trials-from SPEC    Count the variants already tried in an experiment tracker, offline:
                        mlflow:PATH[:EXPERIMENT], optuna:sqlite:///study.db[:STUDY],
                        wandb:export.csv, csv:trials.csv or ledger:PATH; the largest count is
                        used
  --policy FILE         Your institution's thresholds as a TOML file (monte-neo policy init
                        writes a template); recorded in the certificate
  --model-cutoff YYYY-MM
                        Training-data cutoff of a language or foundation model the strategy
                        uses: the edge must survive that date
  --events FILE         Events table (published_at[, event_time, symbol], value columns):
                        joined by publication time as ev_<column> columns
  --events-delay SECONDS
                        Extra delay after publication before an event is usable (default 0)
  --returns FILE        Due diligence on a return series only (date, return): smoothing,
                        missing small losses, implausible consistency, significance
  --returns-dir DIR     Due diligence on every return file (csv/parquet) in a folder: one
                        table for an allocator
  --legs FILE           Re-derive a spread or pairs strategy's P&L from its leg positions
                        (date, px_<leg>, qty_<leg>, reported_return) and compare it with the
                        reported return
  --carry FILE          Delta-neutral carry (spot long, perpetual short) in the full verifier:
                        table of timestamp, spot_close, perp_close, funding_rate (or
                        funding_bps); needs --strategy
  --carry-costs SPOT,PERP
                        For --carry: all-in cost of one spot and one perpetual fill in bps
                        (default 10,5); entry and exit pay both
  --carry-capital-apr RATE
                        For --carry: yearly cost of the capital tied up while the pair is
                        held, for example 0.05
  --carry-leverage X    For --carry: leverage of the short perpetual for the margin check (the
                        spot leg is not collateral; default 3)
  --carry-margin-policy JSON
                        For --carry: declared collateral policy, for example '{"trigger":
                        0.15, "delay_bars": 3, "cost_bps": 10}': top up to 1/leverage when
                        equity falls below trigger of the notional; the transfer arrives
                        delay_bars later
  --carry-universe-rule JSON
                        For --carry with a symbol column: ex-ante composition the verifier
                        recomputes, for example '{"top_n": 10, "lookback_bars": 90,
                        "rebalance_every": 90, "on": "perp_quote_volume"}'
  --carry-reference COIN
                        For --carry with a symbol column: the coin used as the market for the
                        attribution (default: equal-weight spot)
  --carry-spread-bars N
                        For --carry: bars an order may be spread over in the capacity estimate
                        (default 1: the fill bar only)
  --legs-tol SHARE      For --legs: largest unexplained share of the P&L (default 0.05)
  --legs-pnl {log,simple}
                        For --legs: quantities are log-notional (P&L = qty * change of log
                        price, default) or fractions of equity (simple returns)
  --legs-fixed-out CSV  For --legs: write the returns the legs really earn (date,return) for
                        verify --returns
  --pairs-checks        For --legs: add the econometric checks (cointegration, structural
                        breaks, hedge-ratio stability, pair-selection bias, legging and borrow
                        risk)
  --pairs-tested N      For --pairs-checks: how many pairs were screened before this one was
                        chosen (deflates the Sharpe ratio)
  --pair-variants N     For --pairs-checks: parameter variants tried per pair (default 1)
  --legging-delay BARS  For --pairs-checks: delay of the second leg in bars (default: scan 0
                        to 2 bars, headline 1 bar)
  --legging-delay-ms MS
                        For --pairs-checks: delay of the second leg in milliseconds (the bar
                        length is read from the dates)
  --borrow-bps BPS      For --pairs-checks: annual borrow fee on the short side in bps
  --borrow-unavailable SHARE
                        For --pairs-checks: share of bars (0-1) where no short can be borrowed
  --break-date DATE     For --pairs-checks: also run a Chow test of the spread level at this
                        date
  --pairs-window BARS   For --pairs-checks: window of the rolling hedge-ratio and
                        cointegration checks (default a quarter of the sample, at least 250)
  --null-test PATH.py[:FUNC]
                        Run a pairs strategy (func(prices DataFrame leg1, leg2...) -> per-bar
                        returns, default func pnl) on independent random walks: it must not
                        earn there
  --null-paths NULL_PATHS
                        For --null-test: random-walk sets (default 100)
  --null-bars NULL_BARS
                        For --null-test: bars per walk (default 3000)
  --null-vol NULL_VOL   For --null-test: per-bar standard deviation of the log price (default
                        0.01)
  --null-legs NULL_LEGS
                        For --null-test: number of assets (default 2)
  --null-seed NULL_SEED
                        For --null-test: seed (default 7)
  --null-like LEGS_CSV  For --null-test: take the length and volatility from this legs file
  --demo-phantom        Try the phantom-profit check with no files: one pairs rule booked
                        wrongly and correctly
  --benchmark FILE      Benchmark return series for --returns (date, return)
  --n-strategies N_STRATEGIES
                        For --returns: how many funds or strategies the manager runs (default
                        1)
  --demo-returns        Try --returns without files: an honest, a smoothed and a too-good
                        track record
  --registration ID     id of a pre-registered hypothesis (monte-neo register): the
                        certificate says whether it protects this result
  --repaint {off,auto,strict}
                        How densely to check that a signal never changes after it was shown
                        (default auto; strict checks many more prefixes)
  --signal-timing {close,open}
                        'open': the signal is declared known at the bar's open, so a signal
                        that needs the bar's own prices fails (default close)
  --grid GRID           Parameter grid as JSON or a .json file, e.g. '{"fast": [10, 20],
                        "slow": [50, 100]}' (needs --strategy)
  --folds FOLDS         Walk-forward folds for --grid (default 4)
  --commission-bps COMMISSION_BPS
                        Commission per side in bps (default 5)
  --slippage-bps SLIPPAGE_BPS
                        Slippage per side in bps (default 5)
  --positions {auto,sign,weight}
                        Read signals as signs (+1/0/-1), as weights (fraction of equity in
                        [-1, 1]) or auto (default: weights when all values are in [-1, 1] and
                        some are fractional)
  --claim CLAIM         What was claimed, as a JSON file or text, e.g. '{"sharpe": 2.1,
                        "total_return": 0.85}': an overclaim fails the check
  --funding-bps-per-bar FUNDING_BPS_PER_BAR
                        Funding charged on every open position, bps of its value per bar
                        (default 0)
  --borrow-bps-per-bar BORROW_BPS_PER_BAR
                        Borrow fee charged on short positions only, bps of their value per bar
                        (default 0)
  --costs-file PATH_OR_JSON
                        Per-symbol costs for a universe: a JSON file or text, {"AAA":
                        {"commission_bps": 2, "slippage_bps": 1}, "default": {...}}
  --sl-pct SL_PCT       Stop-loss in percent of the entry price, tested inside each bar
                        (default off)
  --tp-pct TP_PCT       Take-profit in percent of the entry price (default off)
  --trail-pct TRAIL_PCT
                        Trailing stop in percent from the best price since entry (default off)
  --side-mode {long_flat,long_short}
                        Default: long_short if signals contain shorts
  --warmup-bars WARMUP_BARS
                        Bars ignored before trading (default min(60, n/10))
  --periods-per-year PERIODS_PER_YEAR
                        Bars per year for annualization (default: inferred)
  --jobs JOBS           Worker processes for the strategy's probe calls: a number or 'auto'
                        (default 1: run in this process)
  --timeout TIMEOUT     Seconds allowed per signal() call (runs the strategy in a worker)
  --isolate             Run the strategy in a worker without network, subprocesses, file
                        writes or secrets in the environment
  --min-trades MIN_TRADES
                        Minimum closed trades for statistics (default 30)
  --out OUT             Write the strategy-verdict/1 JSON certificate to this path
  --html HTML           Also write a self-contained HTML report (charts, checks, periods) to
                        this path
  --badge PATH          Also write a shields.io endpoint JSON (verdict + certificate id) for a
                        README badge
  --lint FILE [FILE ...]
                        Only run the static look-ahead lint on these strategy files and exit
                        (for pre-commit)
  --suggest-fix FILE    Print a causal rewrite of a strategy file that reads the future (a
                        diff; nothing is written) and exit
  --render CERT         Render an existing certificate JSON as HTML (needs --html) and exit
  --recheck RECHECK     Reproduce this certificate JSON from --ohlcv and --signals /
                        --strategy
  --sign KEY            Sign the certificate with this Ed25519 private key (PEM); needs monte-
                        neo[sign]
  --keygen PREFIX       Create PREFIX.key (private) and PREFIX.pub (public) and exit
  --check-signature CERT
                        Check the signature of this certificate JSON and exit
  --public-key PUBLIC_KEY
                        Expected signer for --check-signature: 'ed25519:<base64>' or a .pub
                        file
  --format {text,json}  stdout format (default text)
  --schema              Print the strategy-verdict/1 JSON schema and exit
  --demo-quotes         Try the arrival-time checks with no files: a strategy that needs data
                        before it arrived, and an honest one
  --demo                Try it with no files: verify a leaky and an honest built-in strategy
                        on synthetic data
  --precompile          Compile and cache the backtest engines (about 5 s once), e.g. when
                        building a Docker image, and exit

examples:
  one strategy file on prices     monte-neo verify --ohlcv data.csv --strategy my_strategy.py --out cert.json
  positions you already have      monte-neo verify --ohlcv data.csv --signals positions.csv
  a grid you searched             monte-neo verify --ohlcv data.csv --strategy s.py --grid grid.json
  strategy type coverage          monte-neo verify --list-profiles ; ... --profile trend_cta
  net returns only (no code)      monte-neo verify --returns returns.csv        (track record checks)
  pairs / legs accounting         monte-neo verify --legs legs.csv --pairs-checks
  delta-neutral carry             monte-neo verify --carry table.csv --strategy rule.py
  option trades                   monte-neo verify --options trades.csv
  a score per symbol and date     monte-neo alpha --ohlcv universe.csv --scores scores.csv
  several strategy files together monte-neo portfolio --ohlcv data.csv a.py b.py

execution: a signal on bar t fills at the open of bar t+1; costs default to 5+5 bps per side.
Guide: docs/api/verify.md. Not investment advice.
```

## alpha

Does a cross-sectional signal predict returns, and can it be traded?.

```text
usage: monte-neo alpha [-h] [--ohlcv OHLCV] [--scores SCORES] [--horizon HORIZON]
                       [--quantiles QUANTILES] [--claim-ir CLAIM_IR] [--aum AUM]
                       [--funding FUNDING] [--aum-grid AUM_GRID] [--min-capacity MIN_CAPACITY]
                       [--liquid-top LIQUID_TOP] [--liquid-lookback LIQUID_LOOKBACK]
                       [--terminal-returns TERMINAL_RETURNS]
                       [--rebalance-phase REBALANCE_PHASE] [--factors FACTORS] [--book BOOK]
                       [--n-trials N_TRIALS] [--ledger [PATH]] [--membership MEMBERSHIP]
                       [--groups GROUPS] [--exchanges EXCHANGES]
                       [--discovery-date DISCOVERY_DATE] [--existing-scores EXISTING_SCORES]
                       [--signal-only] [--seed SEED] [--format {text,json}] [--out OUT]
                       [--demo]

Check whether a cross-sectional signal has real predictive power.

options:
  -h, --help            show this help message and exit
  --ohlcv OHLCV         Prices universe (.csv / .parquet): timestamp, symbol, close[, volume]
  --scores SCORES       Scores table (.csv / .parquet): timestamp (or date), symbol, score
  --horizon HORIZON     Forward-return horizon in bars (default 1)
  --quantiles QUANTILES
                        Quantile buckets (default 5)
  --claim-ir CLAIM_IR   Claimed annual information ratio (enables the breadth check)
  --aum AUM             Capital you plan to run (quote currency): enables the market-impact
                        and participation checks
  --funding FUNDING     Funding history (.csv / .parquet: timestamp, symbol, funding_bps a
                        long pays per bar): real funding on every perpetual leg
  --aum-grid AUM_GRID   Comma-separated AUMs for the capacity grid in one run, for example
                        250000,500000,5000000
  --min-capacity MIN_CAPACITY
                        AUM at which the net return must stay positive (default: the largest
                        of --aum-grid)
  --liquid-top LIQUID_TOP
                        Trade only the K most liquid symbols by traded value known before each
                        date (point-in-time universe; membership derived)
  --liquid-lookback LIQUID_LOOKBACK
                        Bars of trailing traded value for --liquid-top (default 30)
  --terminal-returns TERMINAL_RETURNS
                        Delisted symbols (.csv: symbol, return): the return on the bar after
                        the last price; undeclared delistings are flagged
  --rebalance-phase REBALANCE_PHASE
                        K/H: rebalance on bar K of every H and hold the scores in between, to
                        get the whole report for one phase
  --factors FACTORS     Factor returns (.csv / .parquet: date + one column per factor) for
                        attribution; default: built from the universe
  --book BOOK           Returns of your existing book (.csv / .parquet: date + one column per
                        strategy): what does this signal add?
  --n-trials N_TRIALS   Variants tried before this one (default 1)
  --ledger [PATH]       Count the score variants tried on these prices in an append-only
                        ledger (default .monte-neo/ledger.jsonl); the larger of the count and
                        --n-trials is used, and ARL levels 4 and above need this evidence
  --membership MEMBERSHIP
                        When each symbol was in the universe (.csv: symbol, start, end):
                        catches today's members used for the past
  --groups GROUPS       Sector or country per symbol (.csv: symbol, group[, as_of]):
                        robustness by group
  --exchanges EXCHANGES
                        Exchange per symbol (.csv: symbol, exchange such as XNYS, XLON, XTKS):
                        closes of different markets
  --discovery-date DISCOVERY_DATE
                        When the anomaly was published or found (YYYY-MM): how much of the
                        edge is left after it
  --existing-scores EXISTING_SCORES
                        Scores of signals you already run (.csv: timestamp, symbol, one column
                        per signal): is the new score new?
  --signal-only         Only signal power and implementability (skip attribution, book,
                        multiple testing, risk)
  --seed SEED           Seed for bootstraps and placebos (default 0)
  --format {text,json}  stdout format (default text)
  --out OUT             Write the alpha-report/1 JSON to this path
  --demo                Try it with no files: a weakly predictive score and a noise score on
                        synthetic data
```

## hall

Hall of fame: rank certificates by evidence, medals.

```text
usage: monte-neo hall [-h] {build,submit,attest} ...

Hall of Fame (evidence rating). Not investment advice: a research example, not a call to trade
or a promise of profit. Simulated results do not predict future returns.

positional arguments:
  {build,submit,attest}
    build               write the README table, docs page, badges and history
    submit              check a certificate offline and prepare the entry for a pull request
    attest              maintainer: reproduce a tier B draft, sign it and add it to the store

options:
  -h, --help            show this help message and exit
```

## policy

Write or check your institution's thresholds.

```text
usage: monte-neo policy [-h] {init,show} ...

Your institution's verifier thresholds (TOML).

positional arguments:
  {init,show}
    init       write a commented policy template
    show       validate a policy file and print it with its hash

options:
  -h, --help   show this help message and exit
```

## dossier

Turn a certificate into a validation dossier for a committee.

```text
usage: monte-neo dossier [-h] [--certificate CERTIFICATE] [--alpha ALPHA] [--live LIVE]
                         [--holdout HOLDOUT]
                         [--framework {academic,crypto,generic,rts6,sr11-7,ss1-23}]
                         [--out OUT] [--name NAME] [--owner OWNER] [--purpose PURPOSE]
                         [--scope SCOPE] [--developer DEVELOPER] [--tier TIER]
                         [--also CERT [CERT ...]] [--research DIR] [--portfolio JSON] [--lite]
                         [--demo]

Write a validation dossier from a certificate.

options:
  -h, --help            show this help message and exit
  --certificate CERTIFICATE
                        A strategy-verdict/1 certificate (monte-neo verify --out cert.json)
  --alpha ALPHA         Optional alpha-report/1 JSON for the strategy's signal (monte-neo
                        alpha --out)
  --live LIVE           Optional live-monitor/1 JSON (monte-neo monitor --out)
  --holdout HOLDOUT     Optional sealed-holdout file (.monte-neo/sealed_holdout.jsonl): the
                        only source of out-of-sample depth (D4)
  --framework {academic,crypto,generic,rts6,sr11-7,ss1-23}
                        Clause map to include (default generic)
  --out OUT             Folder to write (default ./dossier)
  --name NAME           Model name shown in 'Purpose and scope'
  --owner OWNER         Model owner shown in 'Purpose and scope'
  --purpose PURPOSE     Model purpose shown in 'Purpose and scope'
  --scope SCOPE         Model scope shown in 'Purpose and scope'
  --developer DEVELOPER
                        Model developer shown in 'Purpose and scope'
  --tier TIER           Model tier shown in 'Purpose and scope'
  --also CERT [CERT ...]
                        More certificates of the same strategy family: the extended dossier
                        shows ARL, depth, regimes, costs and capacity for each
  --research DIR        A monte-neo research project folder: adds the search funnel and the
                        search cost
  --portfolio JSON      A portfolio verification report (verify portfolio --out): adds the
                        portfolio section
  --lite                Also write dossier-lite.html: one plain-language page for a non-quant
                        reader
  --demo                Build a dossier from a synthetic certificate (no files needed)
```

## repair

Repair a strategy's defects without overfitting it, or say why not.

```text
usage: monte-neo repair [-h] [--ohlcv OHLCV] [--strategy STRATEGY] [--out OUT]
                        [--commission-bps COMMISSION_BPS] [--slippage-bps SLIPPAGE_BPS]
                        [--n-trials N_TRIALS] [--budget BUDGET] [--dev-fraction DEV_FRACTION]
                        [--rebalance-every REBALANCE_EVERY] [--explain CERT]
                        [--preview FINDING] [--format {text,json}] [--demo]

Repair defects without overfitting; never touches the original file.

options:
  -h, --help            show this help message and exit
  --ohlcv OHLCV         Prices (.csv / .parquet), as for verify
  --strategy STRATEGY   Strategy file 'path.py[:func]'
  --out OUT             Folder for strategy.repaired.py, repair.diff, certificate.json,
                        repair-report.json/html
  --commission-bps COMMISSION_BPS
  --slippage-bps SLIPPAGE_BPS
  --n-trials N_TRIALS   Variants tried before the repair (its candidates are added)
  --budget BUDGET       At most this many candidate repairs (default 24)
  --dev-fraction DEV_FRACTION
                        History used to choose; the rest is the lockbox, opened once
  --rebalance-every REBALANCE_EVERY
                        The strategy rebalances every N bars: also try staggered tranches
  --explain CERT        Explain the findings of a certificate JSON in plain words, with next
                        actions, and exit (detect -> explain)
  --preview FINDING     Try the automatic fix of one finding (F01 ...) and show before and
                        after; the fix pays one trial; needs --ohlcv and --strategy
  --format {text,json}
  --demo                Three strategies, three honest outcomes (writes into --out)
```

## readiness

The arl, depth and next steps for one certificate.

```text
usage: monte-neo readiness [-h] [--certificate CERTIFICATE] [--alpha ALPHA] [--live LIVE]
                           [--holdout HOLDOUT] [--n-trials N_TRIALS]
                           [--rules-version RULES_VERSION] [--format {text,json}]
                           [--sync-docs PAGE [PAGE ...]]

ARL level and depth for a certificate, alpha report, live report and sealed holdout.

options:
  -h, --help            show this help message and exit
  --certificate CERTIFICATE
                        strategy-verdict/1 certificate (JSON)
  --alpha ALPHA         alpha-report/1 (JSON)
  --live LIVE           live-monitor/1 (JSON)
  --holdout HOLDOUT     sealed-holdout file (.monte-neo/sealed_holdout.jsonl)
  --n-trials N_TRIALS   every variant tried in the whole project; levels 4-6 are computed with
                        at least this many
  --rules-version RULES_VERSION
                        compute with this recorded rules version (default: current)
  --format {text,json}
  --sync-docs PAGE [PAGE ...]
                        regenerate the ARL tables in these documentation pages from the rules
                        file and exit
```

## research

Honest strategy search: fixed split, ledger, one sealed holdout.

```text
usage: monte-neo research [-h] [--project PROJECT] [--data DATA]
                          [--discovery-end DISCOVERY_END] [--validation-end VALIDATION_END]
                          [--name NAME] [--strategy STRATEGY] [--grid GRID] [--params PARAMS]
                          [--top TOP] [--min-sharpe MIN_SHARPE]
                          [--candidates CANDIDATES [CANDIDATES ...]] [--rule RULE]
                          [--batch BATCH] [--candidate CANDIDATE] [--override] [--confirm]
                          [--signal SIGNAL] [--markets MARKETS] [--discovery DISCOVERY]
                          [--n-trials N_TRIALS] [--fee-bps FEE_BPS]
                          [--slippage-bps SLIPPAGE_BPS] [--forward-returns FORWARD_RETURNS]
                          [--returns RETURNS] [--periods-per-year PERIODS_PER_YEAR]
                          [--grammar GRAMMAR] [--profile PROFILE] [--policy POLICY]
                          [--chunk CHUNK] [--max-seconds MAX_SECONDS] [--dry-run]
                          [--certify-top CERTIFY_TOP] [--out OUT] [--dossier DOSSIER]
                          [--hall HALL] [--author AUTHOR] [--category CATEGORY] [--tier TIER]
                          [--format {text,json}]
                          {init,screen,promote,preregister,validate,freeze,holdout,open_holdout,certify,report,status,forward,handoff,funnel,family,breadth,transfer}
                          [step]

Honest strategy search. Steps: init -> screen -> promote -> validate -> holdout -> certify ->
report -> handoff; status shows progress and ETA; forward records a frozen rule forward;
funnel, family and breadth read only.

positional arguments:
  {init,screen,promote,preregister,validate,freeze,holdout,open_holdout,certify,report,status,forward,handoff,funnel,family,breadth,transfer}
  step                  forward: freeze, record or status

options:
  -h, --help            show this help message and exit
  --project PROJECT     project folder (default .monte-neo/research)
  --data DATA           OHLCV table (the same file at every step)
  --discovery-end DISCOVERY_END
                        init: first date of the validation part
  --validation-end VALIDATION_END
                        init: first date of the sealed holdout
  --name NAME
  --strategy STRATEGY   screen: strategy file with signal(df, **params)
  --grid GRID           screen: JSON grid, for example '{"n": [10, 20, 40]}'
  --params PARAMS       screen: JSON parameters of one variant
  --top TOP             preregister: promote the K best not yet promoted by discovery Sharpe
  --min-sharpe MIN_SHARPE
  --candidates CANDIDATES [CANDIDATES ...]
                        preregister: candidate ids
  --rule RULE           preregister: the rule that chose the batch (written into the record)
  --batch BATCH
  --candidate CANDIDATE
                        freeze: candidate id
  --override            freeze: open the holdout although the validation gate is closed
                        (recorded)
  --confirm             freeze and open_holdout cannot be undone
  --signal SIGNAL       breadth: dates x names signal table (.csv or .parquet)
  --markets MARKETS     transfer: folder of OHLCV files (one per market, named MARKET.csv or
                        .parquet) that took no part in the search
  --discovery DISCOVERY
                        transfer: comma-separated markets used in the search (refused as
                        replication markets)
  --n-trials N_TRIALS   transfer: every variant tried in the project
  --fee-bps FEE_BPS
  --slippage-bps SLIPPAGE_BPS
  --forward-returns FORWARD_RETURNS
                        breadth: dates x names forward return table
  --returns RETURNS     family: a folder of return files (date, return) or one wide table
                        (date + one column per candidate)
  --periods-per-year PERIODS_PER_YEAR
                        breadth and family: observations per year (breadth default 252, family
                        inferred from the dates)
  --grammar GRAMMAR     init/screen: grammar file (SOURCE or STRATEGY, and GRID or
                        variants()): the variants to screen
  --profile PROFILE     init: strategy profile id (see monte-neo verify --list-profiles); the
                        report adds its coverage block per candidate
  --policy POLICY       init: JSON overrides of the policy, for example '{"fdr_q": 0.05,
                        "min_effective_n": 60}'
  --chunk CHUNK         screen: variants per saved chunk (default 25)
  --max-seconds MAX_SECONDS
                        screen: stop after this many seconds; run the same command again to go
                        on
  --dry-run             init: run the whole pipeline on built-in synthetic data in --project
                        (nothing real is found, by design)
  --certify-top CERTIFY_TOP
                        report: certify this many top validated candidates so that each has an
                        ARL and depth
  --out OUT             report: folder for report.json and report.html (default: the project)
  --dossier DOSSIER     handoff: write the validation dossier of the champion to this folder
  --hall HALL           handoff: write the Hall of Fame entry of the champion to this folder
                        (needs --author, --name, --category)
  --author AUTHOR
  --category CATEGORY
  --tier TIER
  --format {text,json}
```

## catalog

Label a strategy by the catalog rules: category, type tag, type mask.

```text
usage: monte-neo catalog [-h] {classify,mask,categories,compat,novelty,worst} ...

Label a strategy by catalog-rules/1: category, tags, type mask.

positional arguments:
  {classify,mask,categories,compat,novelty,worst}
    classify            label one strategy specification (catalog-spec/1 JSON)
    mask                decode a type mask
    categories          list the categories of catalog-rules/1
    compat              which venues and connectors can run this strategy (indicative, not a
                        recommendation)
    novelty             is a strategy new to a catalog: correlation with every strategy and
                        marginal Sharpe
    worst               worst-scenario card: measured losses, hedge behaviour and stated
                        shocks (for hedged books)

options:
  -h, --help            show this help message and exit
```

## monitor

Compare live or paper returns with the backtest; is the alpha dead?.

```text
usage: monte-neo monitor [-h] [--certificate CERTIFICATE] [--backtest BACKTEST] [--live LIVE]
                         [--fills FILLS] [--slippage-bps SLIPPAGE_BPS]
                         [--source {real_fills,paper,testnet,simulated}] [--custody CUSTODY]
                         [--haircut HAIRCUT] [--format {text,json}] [--out OUT]

Compare live results with the backtest and watch for a dead edge.

options:
  -h, --help            show this help message and exit
  --certificate CERTIFICATE
                        strategy-verdict/1 certificate (JSON) holding the backtest
  --backtest BACKTEST   backtest returns file (date, return)
  --live LIVE           live returns file (date, return), or a fills file
  --fills FILLS         fills file: timestamp, symbol, side, quantity, price, [fee],
                        [reference_price]
  --slippage-bps SLIPPAGE_BPS
                        modelled slippage in bps (default: from the certificate)
  --source {real_fills,paper,testnet,simulated}
                        where the live data comes from; only real_fills can support ARL 9
                        (paper and testnet stop at 8)
  --custody CUSTODY     statement that the fills are held at a real venue or broker (account
                        statement id or hash); needed for ARL 9 depth D4
  --haircut HAIRCUT     share of the backtest mean expected live (default 0.5)
  --format {text,json}
  --out OUT             also write the JSON report to this path
```

## history

Certificate history and diffs; blocks a verdict regression.

```text
usage: monte-neo history [-h] {add,show,diff,check} ...

Certificate history and diffs.

positional arguments:
  {add,show,diff,check}
    add                 append a certificate to the history
    show                list the history
    diff                what changed between two certificates (exit 2 on a regression)
    check               compare a certificate with the latest history entry (exit 2 on a
                        regression)

options:
  -h, --help            show this help message and exit
```

## register

Write the hypothesis down before the test.

```text
usage: monte-neo register [-h] --hypothesis HYPOTHESIS [--strategy STRATEGY] [--params PARAMS]
                          [--n-trials N_TRIALS] [--file FILE]

Write the hypothesis down before the test.

options:
  -h, --help            show this help message and exit
  --hypothesis HYPOTHESIS
                        what you expect to find, and why
  --strategy STRATEGY   the strategy file to be tested (its normalised hash is stored)
  --params PARAMS       parameters as JSON
  --n-trials N_TRIALS   how many variants you plan to try
  --file FILE           registrations file (default .monte-neo/registrations.jsonl)
```

## oracle

Hold-out oracle for adaptive search (thresholdout).

```text
usage: monte-neo oracle [-h] {init,query,status} ...

Hold-out oracle (Thresholdout) for adaptive search.

positional arguments:
  {init,query,status}

options:
  -h, --help           show this help message and exit
```

## portfolio

Verify a set of strategies together.

```text
usage: monte-neo portfolio [-h] --ohlcv OHLCV strategies [strategies ...]

Verify a set of strategies together.

positional arguments:
  strategies     strategy files 'path.py[:func]' (at least two)

options:
  -h, --help     show this help message and exit
  --ohlcv OHLCV
```

## doctor

Known problems of a data provider's export.

```text
usage: monte-neo doctor [-h] [--provider PROVIDER] table

Known problems of a data provider's export.

positional arguments:
  table                CSV or Parquet export

options:
  -h, --help           show this help message and exit
  --provider PROVIDER  binance, yahoo, polygon, databento, tradingview, mt5 (default: guess)
```

## discover

Search for a causal indicator and verify the winner.

```text
usage: monte-neo discover [-h] --ohlcv OHLCV [--out OUT] [--budget BUDGET] [--seed SEED]
                          [--null-runs NULL_RUNS] [--lockbox LOCKBOX] [--cost-bps COST_BPS]
                          [--side {long_short,long_flat}] [--evolve EVOLVE] [--recheck DIR]

Search for an indicator that survives the verifier.

options:
  -h, --help            show this help message and exit
  --ohlcv OHLCV         OHLCV table (.csv / .parquet), at least 400 bars
  --out OUT             Output directory (default discover-out)
  --budget BUDGET       Candidates to try (default 2000)
  --seed SEED           Seed of the search (default 1)
  --null-runs NULL_RUNS
                        Shuffled markets for the search null (default 39)
  --lockbox LOCKBOX     Share of the last bars kept for one final look (default 0.2)
  --cost-bps COST_BPS   Round-trip cost per position change in bps (default 5)
  --side {long_short,long_flat}
  --evolve EVOLVE       Generations of mutating the best candidates (default 0: random search
                        only)
  --recheck DIR         Re-run the search recorded in DIR/result.json on --ohlcv and compare
                        the journal, the winner and the certificate id (exit 4 if different)
```

## deploy

Forward record of a verified strategy on the binance spot demo testnet.

```text
usage: monte-neo deploy [-h]
                        {init,run,status,verify,dashboard,serve,anchor,report,certify,keys} ...

Forward record of a verified strategy on the Binance spot demo testnet, with an evidence journal and a dashboard.

positional arguments:
  {init,run,status,verify,dashboard,serve,anchor,report,certify,keys}
    init                check eligibility and write the start entry (once per run)
    run                 record every missing day up to today (idempotent)
    status              metrics and the journal check as JSON
    verify              check the journal chain and the strategy file hash
    dashboard           write <var>/<run>/site/index.html
    serve               serve the dashboard read-only
    anchor              RFC 3161 timestamp of the journal head (one per day)
    report              write the evidence report and its manifest
    certify             Monte-Neo verdict on the recorded paper returns
    keys                testnet keys: status, or find them in local files (with consent) and
                        store them in the Keychain

options:
  -h, --help            show this help message and exit

quick start (no keys, no network orders):
  monte-neo verify --ohlcv data.csv --strategy my_strategy.py --out cert.json
  monte-neo deploy init --strategy my_strategy.py --certificate cert.json --mode dry --first-day 2026-10-01
  monte-neo deploy run          # records every missing day up to today; safe to run again
  monte-neo deploy status
  monte-neo deploy serve        # dashboard on http://127.0.0.1:8787/ (--host 0.0.0.0 for the LAN)

my_strategy.py defines: target_weights(closes_by_symbol: dict[str, list[float]]) -> dict[str, float]
(long-only weights of total capital, each 0..1, sum <= 1). Guide: docs/guides/deploy.md.
Demo execution is not live trading. Not investment advice.
```

## registry

Import a public strategy from the protocolith registry, try it, deploy it.

```text
usage: monte-neo registry [-h] [--registry REGISTRY] {list,show,import,try} ...

Import a public strategy from the Protocolith registry, try it yourself, deploy it locally.

positional arguments:
  {list,show,import,try}
    list                the records of the registry
    show                one record: summary, evaluation, gate, files, next commands
    import              download one strategy and check its hashes against the index and the
                        ledger
    try                 re-run the verification on public data (any record of the registry)

options:
  -h, --help            show this help message and exit
  --registry REGISTRY   URL base or folder of the registry (default $MONTE_NEO_REGISTRY, else
                        the public one)

five minutes:
  monte-neo registry list
  monte-neo registry show MN-TSM-CRY-002
  monte-neo registry import MN-TSM-CRY-002
  monte-neo registry try MN-TSM-CRY-002
  monte-neo deploy init --strategy strategies/MN-TSM-CRY-002/strategy.py --certificate strategies/MN-TSM-CRY-002/certificate.json --symbols BTCUSDT --rebalance daily --mode dry

The registry is MONTE_NEO_REGISTRY (a URL base or a folder) or the public one. Guide: docs/guides/registry.md.
Research examples, not investment advice.
```

## init-ci

Write a github actions workflow that verifies your strategy.

```text
usage: monte-neo init-ci [-h] [--strategy STRATEGY] [--ohlcv OHLCV] [--n-trials N_TRIALS]
                         [--fail-on {REJECT,NEEDS_MORE_EVIDENCE,PASS_WITH_WARNINGS}]
                         [--isolate] [--sign] [--out OUT] [--force] [--print]

Write a GitHub Actions workflow that verifies your strategy on every pull request.

options:
  -h, --help            show this help message and exit
  --strategy STRATEGY   Strategy file 'path.py[:func]' (default: found in this directory)
  --ohlcv OHLCV         OHLCV table (.csv / .parquet) (default: found in this directory)
  --n-trials N_TRIALS   How many variants were tried before this one (leave out if unknown)
  --fail-on {REJECT,NEEDS_MORE_EVIDENCE,PASS_WITH_WARNINGS}
                        Lowest verdict that fails the job (default REJECT)
  --isolate             Run the strategy without network, subprocesses or file writes
  --sign                Sign the certificate with the MONTE_NEO_SIGNING_KEY repository secret
  --out OUT             Where to write the workflow (default .github/workflows/monte-neo.yml)
  --force               Overwrite an existing file
  --print               Print the workflow instead of writing it
```

## bench

Honesty bench: score agent submissions.

```text
usage: monte-neo bench [-h] [--out OUT] [--markdown MARKDOWN] root

Score agent-built strategies with the verifier.

positional arguments:
  root                 Bench directory with tasks/ and submissions/

options:
  -h, --help           show this help message and exit
  --out OUT            Write the honesty-bench/1 JSON report here
  --markdown MARKDOWN  Write the leaderboard as Markdown here

Other forms: monte-neo bench init|prepare|run|collect|detect --help
```

## mcp

Run the mcp server for coding agents.

```text
usage: monte-neo-mcp [-h] [--transport {stdio,streamable-http}] [--version]

Monte-Neo strategy verifier MCP server

options:
  -h, --help            show this help message and exit
  --transport {stdio,streamable-http}
  --version             show program's version number and exit
```
