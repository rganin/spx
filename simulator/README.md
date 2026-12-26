# SPX butterfly / condor replay simulator

A local, browser-based sandbox for the E18/E19 strategy.  You pick an archived session,
replay the 5-minute chart bar by bar, price a butterfly or condor against the historical
close distribution, buy it, and advance to the close to see the settlement.

The point is to test *your* assumptions manually: where you would have placed the strikes,
whether the quote looked cheap, and what actually happened.

## Run

```bash
source .venv/bin/activate                  # numpy, pandas, scipy (see the main README)
python3 simulator/server.py                # http://127.0.0.1:8787
python3 simulator/server.py --open         # also opens a browser
python3 simulator/server.py --port 9000    # another port
```

The HTTP server is Python standard library only; it reads the archive through
`src/spxlib.py`, so run it with the project venv (`numpy`, `pandas`, `scipy`).  The front
end is plain HTML/CSS/JS with a hand-drawn canvas chart.

## What it does

| area | behaviour |
|---|---|
| **left column** | all 127 archived sessions; only prior-day info is shown (no leakage) |
| **chart** | 5-minute candles revealed up to the replay cursor, with the current price, prior close, and your tent drawn on it |
| **playback** | play / pause / step / speed, plus presets for 13:00, 14:00, 14:30, 15:00, 15:30 and the close (space = play, → = step) |
| **structure** | butterfly (wing `W`) or long condor (plateau `b`, outer wing `a`); the center tracks the price or can be pinned |
| **quote** | synthetic ask that updates as the replay advances |
| **trade** | buy at the ask (or type any debit), then advance to the close to settle |
| **review** | payoff, P&L, and (always, after the fact) the historical fair value and `ask / fair` |
| **log** | every simulated trade persists in `simulator/trades.db` with win rate, total P&L and average `ask / fair` |
| **target zone** | at 14:30 one calibrated 90% EWMA-vol band (all days, no buckets) freezes the centre strike and its range |

## The green target zone (one bucket, 14:30, 90%)

The call is made at **14:30 ET** (a 30-minute shift from 14:00) and frozen.  There are no
confidence buckets: every session gets the same calibrated **90% band**.

* **target strike** = the 5-point strike nearest the 14:30 price.
* **scale** = an EWMA(λ=0.94) of squared 5-minute log returns:

  `s = sqrt(EWMA((log C_t - log C_{t-1})^2)) * price * sqrt(bars_left)`

* **band** = `price ± k90 * s`, with `k90` a Student-t quantile fitted on the other 126
  sessions' normalised errors.
* **range** = the band rounded outward to the 5-point strike grid.

Leave-one-out coverage across the 127 sessions is **94.5%** at 14:30, with a **median of 11
strikes** (mean 12.1, p10/p90 8/16).  The previous range+close-to-close scale covered 93.7%
at the same median but with a heavier tail (mean 12.5, p90 18) and a weaker September
(85.7% vs 90.5% now).

### Why a range, not a single strike

Using the strike nearest the cutoff price, the chance the close settles in that strike
bucket is:

| strike grid | hit rate |
|---|---|
| 5 points | 18% |
| 10 points | 29% |
| 25 points | 56% |
| 50 points | 73% |
| 100 points | 87% |

A single 5-point strike cannot be reliable on most days.  The centre strike is the target;
the range is the claim.

### One bucket, all days

Same method at each cutoff, leave-one-out, as 5-point strike ranges:

| cutoff | coverage | median strikes |
|---|---|---|
| 13:00 | 91.3% | 16 |
| 14:00 | 92.1% | 13 |
| **14:30** | **94.5%** | **11** |
| 15:00 | 94.5% | 10 |

The width adapts to the day; the probability does not.  Examples at 14:30:

| day | strike | range | strikes | close | result |
|---|---|---|---|---|---|
| 2026-10-15 | 7720 | 7695-7745 | 11 | 7744.06 | inside |
| 2026-10-12 | 7800 | 7790-7815 | 6 | 7807.24 | inside |
| 2026-11-17 | 7330 | 7280-7380 | 21 | 7340.53 | inside |
| 2026-11-11 | 7625 | 7600-7650 | 11 | 7619.38 | inside |

Volatile days still get a wider range; that is the price of one-bucket 90% coverage.  The
volatile tercile covers 92.9% (16 median strikes), the calm tercile 95.3% (8).

### Scale bake-off at 14:30 (leave-one-out strike ranges)

| scale | coverage | median strikes |
|---|---|---|
| **close-to-close EWMA (implemented)** | **94.5%** | **11** |
| range + close-to-close (previous) | 93.7% | 11 |
| Parkinson EWMA | 93.7% | 11 |
| high/low ensemble (GK/Park/RS) | 93.7% | 11 |
| range diffusion | 92.9% | 12 |
| close-to-close std | 92.1% | 11 |
| Garman-Klass EWMA | 92.1% | 11 |
| Rogers-Satchell EWMA | 92.1% | 11 |

The high/low estimators (Garman-Klass, Parkinson, Rogers-Satchell) were the user's
hypothesis.  They work — 93.7% at 11 strikes — but they do **not** beat the simpler EWMA of
close-to-close variance at the 14:30 lock.  The shape of the day's high/low adds nothing
beyond the level of volatility, so the app uses the simpler scale.

### Point-model bake-off: nothing beats the last price

A walk-forward search of 58 point models (anchors, shrinkage, ridge/lasso/elastic-net/Huber/
PLS, section cross-interpolation, linear/log/polynomial/cubic-spline extrapolation, damped
Holt, Kalman, Fourier/spectral, a damped-oscillator fit, k-NN and path-integral analogs,
random forest / extra trees / gradient boosting / MLP / SVR) found no reliable winner:

| cutoff | best model | MAE | naive MAE | skill | paired p |
|---|---|---|---|---|---|
| 14:00 | ridge on range geometry | 10.90 | 11.68 | +6.7% | 0.59 |
| 14:30 | damped Holt | 10.56 | 10.83 | +2.5% | 0.52 |
| 15:00 | damped Holt | 10.03 | 10.37 | +3.2% | 0.54 |

The rankings swap between cutoffs, the monthly splits disagree, and every paired-bootstrap
confidence interval includes zero.  The move from the cutoff to the official close is close
to a martingale; the predictable part is the width, not the direction.  See
`experiments/E20_close_methods/` for the full tables.

### Caveats

The band is leave-one-out on 127 sessions in one regime; 94.5% is a historical frequency,
not a guarantee.  An expanding-window walk-forward over the last 67 sessions gives **92.5%**
at 14:30 (14:00: 94.0%).  Coverage is not uniform: calm days 95.3% (8 median strikes), mid
95.2% (11), volatile 92.9% (16); September is the weak month at 85.7% walk-forward (90.5%
leave-one-out).  The 5-point centre strike is only 18%, so the range is the claim.

The lock is `LOCK_MINUTE = 870` in `simulator/forecast.py`; the band is the 90% Student-t
`p90` from the EWMA scale.  Uncheck `target zone` to hide it.  Backend tests: `test_zone_*`
in `test_sim.py`.

## How prices are simulated

The archive has **no option prices**, so the simulator has to generate them.  Two numbers
drive every quote:

1. **Fair value** — the mean expiration payoff of the *same relative structure* (same offset
   from spot, same width) across the other 126 sessions, evaluated at the same clock time.
   Leave-one-out, so the day you are trading never contributes to its own fair value.
   This is exactly the E19 calculation, which is why the numbers match the research.
2. **Quote** — `fair × richness + half-spread`, rounded up to the 0.05 tick.

`richness` is how rich the market is:

| market mode | richness |
|---|---|
| `realistic` (default) | one draw per day/structure from N(1, 0.18), clipped to [0.45, 1.9], plus a slow intraday wobble |
| `fair` | 1.0 — no edge available |
| `cheap` | 0.75 |
| `rich` | 1.15 |

`realistic` is the honest test: some days the market sells you the tent at 0.7× fair, some
days at 1.4×, and you do not know which until the day is over.  `fair` is the control
condition — it should produce a coin flip.

The quote is deterministic for a given (day, structure, minute), so refreshing or replaying
never re-rolls a fill.

## The workflow this is built for

1. Pick a recent day.
2. Hit **14:00**, then **play** (or step) and watch the quote move.
3. Set the structure: center follows price unless you pin it; try `W=20` at the money, and a
   `W=5` ten or fifteen points away.
4. Buy at the ask, then hit **close**.
5. Read the position card: payoff, P&L, and the fair value you were charged against.
6. Repeat.  The log's `avg ask/fair` and P&L are the test of the E19 thesis: if the discount
   is real, P&L should improve as `ask/fair` falls.

## Leakage rules

* `/api/day` only returns bars up to `cursor`; the rest of the day is never sent.
* The official close is only released by `/api/trade/<id>/settle` once the client reports it
  has reached the last bar.  (This is honour-system on the client side; do not call it from
  the console if you want an honest test.)
* Fair value is leave-one-out.

## Files

```
simulator/
  server.py        HTTP server, pricing, market model, SQLite log
  forecast.py      causal 90% strike band (EWMA vol + leave-one-out t-fit)
  test_sim.py      functional tests (python3 simulator/test_sim.py)
  trades.db        created on first run
  static/
    index.html     layout
    style.css      dark theme
    app.js         canvas chart, replay, ticket, log
```
