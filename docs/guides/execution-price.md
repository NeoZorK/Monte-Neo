# Execution price: could you have traded at that price?

Look-ahead is about *when* a strategy knew something. The other half of an honest backtest is the *price* it says it traded at. A
rule with no edge at all can show a steady profit when every order is booked at the close that triggered it, at the low of the
bar, or at the mid price.

A reader asked which of the two Monte-Neo catches more often. The honest count of the Trap Suite up to v0.60.1:

| Planted cases in the Trap Suite, v0.60.1 | Count |
|---|---|
| Look-ahead and data leaks | 83 |
| Damaged data (bad ticks, an unadjusted split, a frozen feed, outages) | 4 |
| Costs and turnover | 1 |
| **Execution price** | **0** |
| Total | 88 |

(42 more cases are honest controls that must not be accused.) The verifier itself always fills at the next open, so a
`signal(df)` strategy could not cheat on the price. But the fills of *another* engine were never checked. Since v0.61 they are.

## Audit the fills of any backtest

```bash
monte-neo verify --demo-fills                                  # no files: one rule on noise, booked two ways
monte-neo verify --ohlcv bars.csv --fills fills.csv            # your own
```

`fills.csv` needs `timestamp`, `price` and `quantity` (buys positive, sells negative, or a `side` column), and optionally `fee`.
`bars.csv` holds the bars of the same instrument, stamped at their open. The same audit is `monte_neo.verify.audit_fills` in
Python and the MCP tool `audit_fills`.

| Check | Question | Status |
|---|---|---|
| `fill_in_bar_range` | Did the bar trade at that price at all? A stop "filled" at its level through a gap did not | `fail` above 1% of the fills, `warn` for any |
| `fill_best_price` | How many buys are on the bar's low and sells on its high? | `fail` from 50% of the fills, `warn` from 25% |
| `fill_signal_close` | Are the fills at the close of the bar that gave the signal? | `warn` |
| `fill_repricing` | The same trades at the next open a market order could get: how much of the profit stays? | `fail` when less than half stays and the prices were out of reach; `warn` when only resting limit orders can explain them |
| `fill_costs` | Is there any spread, slippage or fee? | `warn` when 95% of the fills are free |
| `fill_volume` | Did the bar trade enough for the order? | `fail` when orders exceed the bar's volume, `warn` above 10% of it |

The demo books one reversal rule on a random walk whose prices bounce between bid and ask. There is nothing to earn:

| Booking | Reported, bps of traded value | At a reachable price | Verdict |
|---|---|---|---|
| At the close that gave the signal | +1.16 | +0.06 | `REJECT` |
| At the next open, with half a spread and a fee | -5.23 | -1.94 | `NEEDS_MORE_EVIDENCE` (no profit to inflate) |

`--fill-at open` or `--fill-at close` says when the order was decided. The default, `auto`, reads it from the prices: most fills
exactly at the close mean the order was decided from that close.

## Bid and ask on quotes: `--fill-price touch`

With bid/ask quotes there is no need to guess. `--fill-price touch` fills every buy at the best ask and every sell at the best bid
of the traded instrument, at decision time plus the order delay:

```bash
monte-neo verify --quotes both.csv --strategy lead_lag.py --symbol BTCUSDT@BYBIT --feeds BTCUSDT@BINANCE \
    --bar-ms 10 --fill-price touch --order-latency-ms 50 --commission-bps 1 --slippage-bps 0
```

The signal may come from another venue: here a move on one venue triggers the order, and the fill is the bid or ask that stood on
the other venue 50 ms later. Both feeds are replayed by their arrival time. See [the latency audit](arrival-time.md#signal-on-one-venue-fill-on-another).

## Limits

- **Bars hide the order of prices.** A resting limit order that the market traded through can be honest, and bars cannot prove it.
  Such fills get a warning that says so, never a pass on the price. Check them on quotes or trades.
- **No queue, no partial fills, no depth.** A touch fill assumes the whole order trades at the best price. The size shown there is
  not checked. A passive (maker) strategy cannot be validated here.
- **One instrument per audit.** Split a multi-symbol log by symbol.
- **The audit reads prices, not intent.** It does not know whether the signal looked ahead; run `verify --strategy` for that.
- The thresholds were set on the synthetic cases in `tests/traps/test_fill_traps.py` (five bookings that cheat, three honest ones,
  three seeds each), not on a corpus of real logs. If it accuses an honest log, please [report it](https://github.com/NeoZorK/Monte-Neo/issues/new?template=false_accusation.yml).

## Further reading

- [Latency audit](arrival-time.md): the time the data arrived
- [Trap Suite](trap-suite.md): every planted case and honest control
- [Coverage and limits](coverage-limits.md)
