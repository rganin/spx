# E17 — Applied probabilities: using the 80%+ events

**Question.** Several experiments produce 80%+ hit rates.  Which of them can actually
be used, and how?  The trap is that a high probability of an *event* is not the same as a
high probability of *profit* after entry price, path, stops and option credit.

---

### 1. Three probabilities that must not be mixed

At 14:00 ET, for a ±20 point band around the current price:

* **P(close inside)** — relevant to an expiry-only butterfly: **82%**.
* **P(path never touches the band)** — relevant to a short strangle with stops or a no-touch
  structure: **57%**.
* **P(touch but still close inside)** — the recovery rate: **24%**.

The 82% headline is the first number.  If your structure can be stopped on a touch, use the
second.  This single distinction kills many “80% win rate” claims.

**5-minute bars, all 127 sessions**

| cutoff | band | n | close inside | never touched | touched | touch but close in | median max excursion |
|---|---|---|---|---|---|---|---|
| 13:00 | 10 | 127.00 | 0.47 | 0.07 | 0.93 | 0.40 | 22.77 |
| 13:00 | 20 | 127.00 | 0.69 | 0.44 | 0.56 | 0.25 | 22.77 |
| 13:00 | 30 | 127.00 | 0.84 | 0.72 | 0.28 | 0.13 | 22.77 |
| 14:00 | 10 | 127.00 | 0.54 | 0.19 | 0.81 | 0.35 | 17.88 |
| 14:00 | 20 | 127.00 | 0.82 | 0.57 | 0.43 | 0.24 | 17.88 |
| 14:00 | 30 | 127.00 | 0.90 | 0.81 | 0.19 | 0.09 | 17.88 |
| 15:00 | 10 | 127.00 | 0.64 | 0.31 | 0.69 | 0.33 | 13.32 |
| 15:00 | 20 | 127.00 | 0.90 | 0.76 | 0.24 | 0.14 | 13.32 |
| 15:00 | 30 | 127.00 | 0.94 | 0.91 | 0.09 | 0.04 | 13.32 |

**1-minute bars, 65 sessions (robustness)**

| cutoff | band | n | close inside | never touched | touched | touch but close in | median max excursion |
|---|---|---|---|---|---|---|---|
| 13:00 | 10 | 65.00 | 0.55 | 0.05 | 0.95 | 0.51 | 20.41 |
| 13:00 | 20 | 65.00 | 0.78 | 0.49 | 0.51 | 0.29 | 20.41 |
| 13:00 | 30 | 65.00 | 0.88 | 0.78 | 0.22 | 0.09 | 20.41 |
| 14:00 | 10 | 65.00 | 0.60 | 0.18 | 0.82 | 0.42 | 17.50 |
| 14:00 | 20 | 65.00 | 0.83 | 0.58 | 0.42 | 0.25 | 17.50 |
| 14:00 | 30 | 65.00 | 0.92 | 0.85 | 0.15 | 0.08 | 17.50 |
| 15:00 | 10 | 65.00 | 0.68 | 0.37 | 0.63 | 0.31 | 11.98 |
| 15:00 | 20 | 65.00 | 0.88 | 0.78 | 0.22 | 0.09 | 11.98 |
| 15:00 | 30 | 65.00 | 0.92 | 0.89 | 0.11 | 0.03 | 11.98 |

---

### 2. The opening-range 72%/82% is a classifier, not an entry

The E12 result is real: above the 60-minute IB high at 13:00, the close is above that high
71.8% of the time; below the low, it is below 82.1%.  But the price is already **14.7 points
above** the high (or **21.0 points below** the low) on average.  The event is largely priced.

| state | n | P(close on IB side) | mean move from 13:00 | P(move up) | median move | sd move | mean distance beyond level |
|---|---|---|---|---|---|---|---|
| above | 39 | 0.72 | -3.97 | 0.49 | -1.02 | 13.88 | 14.74 |
| inside | 60 |  | -5.39 | 0.42 | -3.35 | 27.97 |  |
| below | 28 | 0.82 | -4.24 | 0.43 | -3.40 | 34.86 | 21.04 |

At 13:00, the above-IB state has a mean move to the close of
**-4.0 points** and a 48.7% chance of
finishing above the 13:00 price.  In other words: **the 72% is about where the close finishes
relative to a level the price has already passed, not about whether buying at 13:00 makes
money.**  Use it as a regime filter or for choosing the center of a butterfly, not as a
standalone long/short entry.

---

### 3. The late-high fade: the one tactical high-probability rule that survives costs

Rule: at 15:50, if price is in the **top 20% of the day's range**, short with the close as
the target.  Using the official close (not the 15:55 bar proxy):

| n | wins | hit | mean | median | sd | worst | best | profit_factor |
|---|---|---|---|---|---|---|---|---|
| 28 | 22 | 0.79 | 5.08 | 4.26 | 6.85 | -7.94 | 18.89 | 7.52 |

The 5m sample has **22/28 winners (79%)**, mean
**+5.1 points**, median +4.3, worst -7.9,
profit factor 7.5.  The 95% bootstrap CI for the mean is
[+2.6, +7.6].

**By month**

| month | n | mean | worst | best |
|---|---|---|---|---|
| 2026-05 | 2 | -1.91 | -3.95 | 0.13 |
| 2026-06 | 4 | 0.82 | -3.22 | 8.97 |
| 2026-07 | 8 | 3.66 | -7.94 | 18.89 |
| 2026-08 | 3 | 11.98 | 5.46 | 17.38 |
| 2026-09 | 4 | 6.26 | 1.31 | 12.72 |
| 2026-10 | 6 | 6.03 | 1.71 | 10.53 |
| 2026-11 | 1 | 16.21 | 16.21 | 16.21 |

This is not a free lunch: May was negative, July had a −7.9 loser, and the effect is
concentrated on up days in a falling market.  A practical version is: **small size, stop 10
points above entry, target the close, only when the 15:50 print is in the top quintile and
the day is not already in a violent short squeeze.**  On the 1-minute subset (n=17),
the path economics were:

| date | entry | close | pnl | mfe | mae |
|---|---|---|---|---|---|
| 2026-07-21 | 7511.11 | 7509.20 | 1.91 | 3.94 | 0.95 |
| 2026-07-30 | 7439.53 | 7437.63 | 1.90 | 6.11 | 4.38 |
| 2026-07-31 | 7508.61 | 7489.72 | 18.89 | 20.57 | 3.43 |
| 2026-08-03 | 7605.96 | 7600.50 | 5.46 | 7.24 | 2.24 |
| 2026-08-04 | 7753.90 | 7736.52 | 17.38 | 18.94 | 0.15 |
| 2026-08-26 | 7688.79 | 7675.70 | 13.09 | 15.97 | -0.06 |
| 2026-09-03 | 7749.02 | 7747.71 | 1.31 | 4.77 | 1.15 |
| 2026-09-21 | 7772.73 | 7764.70 | 8.03 | 8.51 | -0.04 |
| 2026-09-22 | 7777.36 | 7764.64 | 12.72 | 13.53 | 1.52 |
| 2026-09-25 | 7746.40 | 7743.41 | 2.99 | 4.70 | 5.67 |
| 2026-10-01 | 7676.95 | 7666.45 | 10.50 | 13.61 | 7.80 |
| 2026-10-09 | 7813.25 | 7811.54 | 1.71 | 3.59 | 0.59 |
| 2026-10-13 | 7810.38 | 7805.45 | 4.93 | 6.73 | -0.06 |
| 2026-10-15 | 7748.49 | 7744.06 | 4.43 | 7.96 | 0.36 |
| 2026-10-21 | 7761.26 | 7757.17 | 4.09 | 4.48 | 2.91 |
| 2026-10-27 | 7733.13 | 7722.60 | 10.53 | 11.16 | -0.03 |
| 2026-11-09 | 7566.15 | 7549.94 | 16.21 | 17.67 | -0.61 |

**Stop/target grid (1-minute path, n=17; descriptive, not optimized)**

| stop | target | n | mean | hit | worst | best | profit_factor |
|---|---|---|---|---|---|---|---|
| 5 | 3 | 17 | 2.06 | 0.88 | -5.00 | 3.00 | 4.50 |
| 5 | 5 | 17 | 3.18 | 0.88 | -5.00 | 5.00 | 6.40 |
| 5 | 10 | 17 | 4.93 | 0.88 | -5.00 | 10.00 | 9.38 |
| 5 | close | 17 | 6.62 | 0.88 | -5.00 | 18.89 | 12.26 |
| 10 | 3 | 17 | 3.00 | 1.00 | 3.00 | 3.00 | inf |
| 10 | 5 | 17 | 4.24 | 1.00 | 1.31 | 5.00 | inf |
| 10 | 10 | 17 | 6.28 | 1.00 | 1.31 | 10.00 | inf |
| 10 | close | 17 | 8.00 | 1.00 | 1.31 | 18.89 | inf |
| 15 | 3 | 17 | 3.00 | 1.00 | 3.00 | 3.00 | inf |
| 15 | 5 | 17 | 4.24 | 1.00 | 1.31 | 5.00 | inf |
| 15 | 10 | 17 | 6.28 | 1.00 | 1.31 | 10.00 | inf |
| 15 | close | 17 | 8.00 | 1.00 | 1.31 | 18.89 | inf |
| 20 | 3 | 17 | 3.00 | 1.00 | 3.00 | 3.00 | inf |
| 20 | 5 | 17 | 4.24 | 1.00 | 1.31 | 5.00 | inf |
| 20 | 10 | 17 | 6.28 | 1.00 | 1.31 | 10.00 | inf |
| 20 | close | 17 | 8.00 | 1.00 | 1.31 | 18.89 | inf |

Do not read the 100% hit rows as a strategy: n=17 and the sample is selected.  The
honest expectation is the 5m number (+5 points gross, ~79% hit) with a 10-point stop.

---

### 4. Butterflies are tents, not binary bets

A butterfly does **not** pay “all or nothing.”  With strikes `K−W, K, K+W`, its expiration
value is `max(0, W − |close − K|)`.  The correct fair value is therefore

`F = E[max(0, W − |close − K|)]`

not `W·(1−p)`.  The binary formula ignores the partial payoffs near the wings and can be far
off in either direction: at 14:00 a ±20 butterfly is worth about **10.1 points** while the
binary formula gives 3.6; for a ±10 it gives 5.3 while the fair value is 2.5.  That is why
E18 does the full payoff calculation.

| cutoff | wing width W | P(close inside) | fair debit F (pts) | binary approximation W(1−p) | P(profit at D=2) |
|---|---|---|---|---|---|
| 13:00 | 10 | 0.47 | 2.51 | 5.28 | 0.39 |
| 13:00 | 20 | 0.69 | 8.54 | 6.14 | 0.66 |
| 13:00 | 30 | 0.84 | 16.29 | 4.72 | 0.82 |
| 14:00 | 10 | 0.54 | 3.09 | 4.57 | 0.47 |
| 14:00 | 20 | 0.82 | 10.07 | 3.62 | 0.79 |
| 14:00 | 30 | 0.90 | 18.87 | 3.07 | 0.90 |
| 15:00 | 10 | 0.64 | 3.05 | 3.62 | 0.51 |
| 15:00 | 20 | 0.90 | 11.02 | 2.05 | 0.87 |
| 15:00 | 30 | 0.94 | 20.26 | 1.65 | 0.93 |

**Long butterfly:** buy if the actual debit `D < F`; max loss is `D`, max payoff is `W−D`.
**Short butterfly:** sell if the actual credit `C > F`; max gain is `C`, max loss is `W−C`.
The same `F` prices both sides before costs.  The 82% pin probability is not an edge by
itself; the edge is the gap between the quoted debit/credit and `F`.  See E18 for the exact
center, fair debit by width, and probability of profit at any debit.

---

### 5. Conditional bands: the average 82% is not the right number on a wide day

At 13:00, split by current range/ATR:

| cutoff | vol regime | n | P10 | P20 | P30 | median |move| | 80th pct | 90th pct |
|---|---|---|---|---|---|---|---|---|
| 13:00 | narrow | 43 | 0.58 | 0.77 | 0.88 | 8.15 | 21.79 | 36.13 |
| 13:00 | normal | 42 | 0.43 | 0.69 | 0.86 | 11.84 | 26.96 | 31.80 |
| 13:00 | wide | 42 | 0.40 | 0.62 | 0.79 | 15.79 | 30.55 | 47.96 |

On a narrow day, ±20 covers ~77%; on a normal day ~69%; on a wide day ~62%.  This is why the E14 system
uses a volatility-scaled cone instead of a fixed ±20.  For application: compute
`range/ATR` at the cutoff, pick the band from the conditional table (or use E14), and size
down on wide days.

---

### 6. Practical playbook

| Time (ET / CT) | Use | Do not use |
|---|---|---|
| 13:00 / 12:00 | point = current price; 80% band from E14 (±26 avg); IB state as a regime filter | a fixed ±20 band on a wide day; VWAP/POC/round strikes as magnets |
| 14:00 / 13:00 | best balance: ±20 close probability 82%, but never-touched only 58% | treating 82% as a no-touch probability |
| 15:00 / 14:00 | ±20 close probability 90%, never-touched 76%; useful for expiry butterflies | late directional bets based on the IB event alone |
| 15:50 / 14:50 | top-20% late fade: ~79% hit, +5 pts gross, stop 10, small size | bottom-quintile bounce (no edge); holding through a stop |
| any time | keep a prediction log; compare Brier/coverage with E14 | optimizing stops/targets on 12–28 trades |

**The one-sentence version:** the 80%+ numbers are real *conditional probabilities*, but they
become tradeable only when (a) the event is the one you are actually paid on (close vs touch),
(b) the entry price has not already discounted it (IB), and (c) the credit/stop math leaves a
positive expectancy after costs.

---

### Caveats

* n is small: 127 sessions, 65 with 1-minute bars, 28 top-quintile fade cases, 17 with
  1-minute path data.  Confidence intervals are wide (e.g. 22/28 = 60–90%).
* One regime: the 2026 decline.  The late-high fade and the negative drift are the most
  regime-sensitive results.
* SPX is an index; there are no fills, borrow, slippage or option prices in this archive.
  The butterfly math is a *necessary* condition, not a live edge; compare the historical p
  with the option-implied p before risking capital.
* This is research, not investment advice.

