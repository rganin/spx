# E12 — Opening-range / initial-balance persistence

**Question.** The opening range (initial balance, IB) is fixed by 10:30 and visible to
everyone.  If price is above the IB high at 13:00, is the close more likely to stay above it?
This tests whether a known "area" has genuine predictive content as a *scenario probability*.

**Definition.** IB = high/low of the first 30/60/90 minutes.  State at the cutoff = price
above / inside / below that range.  Event = official close relative to the same range.

**60-minute IB, state at 13:00 ET**

| 13:00 state | n | P(close > IB high) | lo | hi | P(close < IB low) | lo | hi | P(close inside IB) | lo | hi |
|---|---|---|---|---|---|---|---|---|---|---|
| above | 39 | 0.72 | 0.5622438267752261 | 0.8345667498605671 | 0.00 | 0.0 | 0.08966985360023902 | 0.28 | 0.16543325013943294 | 0.43775617322477384 |
| inside | 60 | 0.13 | 0.06914026978309641 | 0.24165394590072103 | 0.25 | 0.1577638557841185 | 0.372323109454848 | 0.62 | 0.4901736454040315 | 0.7291191041511176 |
| below | 28 | 0.00 | 0.0 | 0.12064720365810762 | 0.82 | 0.644082084514089 | 0.9212161417056989 | 0.18 | 0.0787838582943011 | 0.355917915485911 |

**Unconditional base rates (n=127)**

| event | rate |
|---|---|
| close above IB high | 0.28 |
| close below IB low | 0.30 |
| close inside IB | 0.42 |

**Fisher exact tests (state vs rest)**

| window | cutoff | p_above | p_below |
|---|---|---|---|
| 60m (09:30–10:30) | 13:00 | 0.00 | 0.00 |

**All IB windows at 13:00**

| IB window | state | n | close above | close below | close inside |
|---|---|---|---|---|---|
| 30m (09:30–10:00) | above | 49 | 0.73 | 0.02 | 0.24 |
| 30m (09:30–10:00) | inside | 40 | 0.17 | 0.25 | 0.57 |
| 30m (09:30–10:00) | below | 38 | 0.00 | 0.84 | 0.16 |
| 60m (09:30–10:30) | above | 39 | 0.72 | 0.00 | 0.28 |
| 60m (09:30–10:30) | inside | 60 | 0.13 | 0.25 | 0.62 |
| 60m (09:30–10:30) | below | 28 | 0.00 | 0.82 | 0.18 |
| 90m (09:30–11:00) | above | 34 | 0.71 | 0.00 | 0.29 |
| 90m (09:30–11:00) | inside | 71 | 0.13 | 0.20 | 0.68 |
| 90m (09:30–11:00) | below | 22 | 0.00 | 0.82 | 0.18 |

**Sub-period stability (60m IB, 13:00)**

| period | state | n | close_above | close_below | close_inside |
|---|---|---|---|---|---|
| May–Aug | above | 22 | 0.73 | 0.00 | 0.27 |
| May–Aug | below | 16 | 0.00 | 0.81 | 0.19 |
| May–Aug | inside | 34 | 0.21 | 0.24 | 0.56 |
| Sep–Nov | above | 17 | 0.71 | 0.00 | 0.29 |
| Sep–Nov | below | 12 | 0.00 | 0.83 | 0.17 |
| Sep–Nov | inside | 26 | 0.04 | 0.27 | 0.69 |

### What this says

* Opening-range persistence is **real and large**.  At 13:00, if price is above the 60-minute
  IB high, the close is above it 72% of the time
  (95% CI 56–83%); if below the IB low,
  the close is below it 82% of the time.
  Both are far above the unconditional base rates (28% and 30%).
* The inside state is weaker: price inside the IB at 13:00 closes inside it
  62% of the time, only modestly above the base rate.
* The effect is stable across May–Aug and Sep–Nov (see table), unlike the last-10-minute
  fade.
* This is **not** a point forecast.  It tells you which side of a known level the close is
  likely to be on; the distance from the level is still a random walk.

**Verdict.** Accepted as a scenario/probability mechanism.  The opening range is the most
useful "area on the chart" in this dataset — not because it attracts the close, but because
it classifies the day's regime early.

