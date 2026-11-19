# E16 — Spike timing and range completion

**Question.** The user's picture is a day with a big morning spike/drop, a quiet
12:00–13:00 CT window, and a late move.  Where does the volatility actually sit, and how much
of the day's range is already on the chart by 13:00?

**Intraday volatility curve**

| time | mean |5m move| (%) | sessions |
|---|---|---|
| 09:30 | 0.08 | 127 |
| 10:00 | 0.07 | 127 |
| 10:30 | 0.06 | 127 |
| 11:00 | 0.05 | 127 |
| 11:30 | 0.05 | 127 |
| 12:00 | 0.04 | 127 |
| 12:30 | 0.04 | 127 |
| 13:00 | 0.04 | 127 |
| 13:30 | 0.04 | 127 |
| 14:00 | 0.04 | 127 |
| 14:30 | 0.04 | 127 |
| 15:00 | 0.04 | 127 |
| 15:30 | 0.04 | 127 |
| 16:00 | 0.05 | 127 |

**Range completion by cutoff**

| cutoff | n | median completion | P(high already set) | P(low already set) | P(both set) | median |move to close| | mean |move to close| |
|---|---|---|---|---|---|---|---|
| 10:30 | 127.00 | 0.59 | 0.39 | 0.43 | 0.05 | 19.90 | 26.78 |
| 12:00 | 127.00 | 0.84 | 0.61 | 0.64 | 0.28 | 15.19 | 22.18 |
| 13:00 | 127.00 | 0.96 | 0.71 | 0.70 | 0.42 | 10.84 | 17.36 |
| 14:00 | 127.00 | 1.00 | 0.79 | 0.76 | 0.55 | 8.95 | 13.75 |
| 15:00 | 127.00 | 1.00 | 0.83 | 0.82 | 0.65 | 7.68 | 11.01 |

**When is the daily high/low printed?**

| window | daily high | daily low |
|---|---|---|
| 09:30–10:30 | 0.39 | 0.44 |
| 10:30–12:00 | 0.23 | 0.21 |
| 12:00–13:00 | 0.09 | 0.06 |
| 13:00–14:00 | 0.08 | 0.06 |
| 14:00–15:00 | 0.04 | 0.06 |
| 15:00–16:00 | 0.17 | 0.17 |

**When is the first >95th-percentile 5m move?**

| window of first >95th-pct 5m move | share |
|---|---|
| 09:30–10:30 | 0.85 |
| 10:30–12:00 | 0.10 |
| 12:00–13:00 | 0.02 |
| 13:00–14:00 | 0.00 |
| 14:00–15:00 | 0.02 |
| 15:00–16:00 | 0.00 |

**After a big morning move (first >95th-pct move before 13:00, n=124)**

* close above the pre-move price: 49%
* mean close − pre-move price: -2.2 pts
* median absolute continuation: 21.3 pts

### What this says

* Volatility is **U-shaped**, as expected: the open and the last hour carry the largest 5m
  moves, the lunchtime window is the quietest.
* By 13:00 ET the market has already printed a median of
  **96% of the full-day range**.  The morning really does
  contain most of the day's shape.  That is why the 13:00 chart "feels" informative.
* But the high and low are not both fixed: the high is already set
  71% of the time and the low
  70%; only
  42% of days have both.  The remaining range is
  the afternoon's job.
* Big 5m moves are concentrated early, but they do not determine the close: after the first
  big move before 13:00, the close is above the pre-move price only
  49% of the time, with a median continuation of
  21.3 points.  A spike is a volatility event, not a directional
  forecast.

**Verdict.** Descriptive support for the "morning tells you the shape" intuition, but not for
an exact close.  The afternoon is a smaller-range continuation/randomization of the morning,
not a repeat of it.

