# E07 — The last hour and the closing auction

**Question.** Is the last hour a reversion window?  Does the closing auction systematically
push the print toward or away from the day's direction?  This is the bridge between the
13:00 forecast and the 16:00 print.

**Reversion regressions** — last-hour move on distance from anchor, in prior-ATR units

| cutoff | anchor | beta (pts per ATR) | corr | p |
|---|---|---|---|---|
| 15:00 | VWAP | 10.02 | 0.15 | 0.10 |
| 15:00 | midpoint | 1.78 | 0.03 | 0.73 |
| 15:00 | POC | 11.63 | 0.19 | 0.03 |
| 15:30 | VWAP | 6.10 | 0.14 | 0.11 |
| 15:30 | midpoint | 3.72 | 0.10 | 0.24 |
| 15:30 | POC | 5.51 | 0.14 | 0.12 |

**Extreme rules at 15:00 / 15:30**

| cutoff | rule | n | mean | median | hit | CI lo | CI hi | t p |
|---|---|---|---|---|---|---|---|---|
| 15:00 | short top 20% | 27 | 6.35 | 4.78 | 0.63 | 0.44 | 0.78 | 0.21 |
| 15:00 | long bottom 20% | 26 | -3.05 | 3.00 | 0.54 | 0.35 | 0.71 | 0.50 |
| 15:00 | middle 60% | 74 | -1.10 | -0.95 | 0.47 | 0.36 | 0.59 | 0.42 |
| 15:30 | short top 20% | 29 | 5.51 | 4.15 | 0.76 | 0.58 | 0.88 | 0.00 |
| 15:30 | long bottom 20% | 22 | -2.50 | -0.37 | 0.50 | 0.31 | 0.69 | 0.45 |
| 15:30 | middle 60% | 76 | -0.18 | 0.12 | 0.51 | 0.40 | 0.62 | 0.90 |

**Closing auction and last 5 minutes (1-minute, n=65)**

| window | n | mean | median | sd | CI lo | CI hi | P(up) |
|---|---|---|---|---|---|---|---|
| closing auction (15:59→16:00) | 65 | -0.22 | -0.23 | 3.17 | -1.02 | 0.55 | 0.42 |
| last 5 minutes (15:55→16:00) | 65 | -1.16 | -0.60 | 6.00 | -2.70 | 0.29 | 0.43 |

**Auction by day direction**

| period | n | auction_mean | auction_p_up |
|---|---|---|---|
| up days | 30 | -0.63 | 0.40 |
| down days | 35 | 0.12 | 0.43 |

### What this says

* The last-hour slopes are **positive**, i.e. slightly *momentum*, not reversion: if price
  is above VWAP at 15:00 it tends to keep drifting up.  The correlations are 0.12–0.17 and
  economically small (a 1-ATR stretch is worth ~6–12 points).
* The 15:00 "short the top 20%" rule makes +6.3 points
  with a hit rate of 63%; the bottom does not mirror it
  (-3.0 points).  The late-day fade is therefore a
  **final-minutes** effect (E06), not a last-hour law.
* The closing auction itself is small: mean **-0.22 points**, sd 3.2,
  with a negative correlation to the day's move (-0.15).  On up days the auction is
  -0.63 points on average; on down days +0.12.  That is the
  "fade the day into the close" effect, but it is only a fraction of a point on average.
* The last 5 minutes are more interesting: mean -1.16, sd 6.0, and a
  **positive** correlation with the day (+0.32) — momentum, not reversion, at the 5-minute
  scale.  The sign flips only in the final auction print.

**Verdict.** Rejected as a last-hour reversion mechanism.  The end-of-day structure is:
slight momentum over 30–60 minutes, a noisy last 5 minutes, and a tiny mean-reverting
auction print.  None of it is strong enough to move the point forecast.

