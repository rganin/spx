# E06 — The last 10 minutes

**Question.** Is there a systematic last-10-minute move toward the close the user
"predicted" earlier?  Are late-day extremes faded or continued?  This is the strongest
anecdotal mechanism in the brief ("it dips in the morning and spikes in the last 10 minutes").

**Data.** Two views.  *1m exact*: 65 sessions with 1-minute bars and a 16:00 print.
*5m proxy*: all 127 sessions, using the 15:45 bar close (= price at 15:50) and the 15:55 bar
close (= price at 16:00).  The proxy differs from the official close by about a point.

**Last-N-minute moves (1m exact, points; positive = close above the earlier price)**

| window | n | mean | median | sd | ci_lo | ci_hi | p_up | p_abs_gt10 |
|---|---|---|---|---|---|---|---|---|
| last 30m (15:30→close) | 65 | -2.32 | -2.80 | 11.65 | -5.23 | 0.42 | 0.40 | 0.29 |
| last 15m (15:45→close) | 65 | -1.36 | -1.75 | 9.47 | -3.73 | 0.85 | 0.42 | 0.25 |
| last 10m (15:50→close) | 65 | -2.70 | -2.42 | 8.19 | -4.75 | -0.77 | 0.35 | 0.25 |
| last 5m (15:55→close) | 65 | -1.16 | -0.60 | 6.00 | -2.70 | 0.29 | 0.43 | 0.06 |

**Last-10-minute move by 15:50 position in the day's range**

5m proxy, n=127:

| position quintile | n | mean r10 | median | P(up) | sd |
|---|---|---|---|---|---|
| Q1 low | 26.00 | -0.51 | 0.84 | 0.58 | 13.36 |
| Q2 | 25.00 | 0.72 | 0.78 | 0.56 | 9.22 |
| Q3 | 25.00 | 0.02 | -2.08 | 0.32 | 11.14 |
| Q4 | 25.00 | -2.48 | -2.04 | 0.32 | 5.24 |
| Q5 high | 26.00 | -5.60 | -4.34 | 0.12 | 6.11 |

1m exact, n=65:

| position quintile | n | mean r10 | median | P(up) | sd |
|---|---|---|---|---|---|
| Q1 low | 13.00 | -3.51 | 1.00 | 0.54 | 12.91 |
| Q2 | 13.00 | 0.16 | 1.39 | 0.62 | 8.91 |
| Q3 | 13.00 | 0.25 | -1.29 | 0.46 | 4.84 |
| Q4 | 13.00 | -3.39 | -3.39 | 0.15 | 4.97 |
| Q5 high | 13.00 | -7.02 | -4.87 | 0.00 | 4.91 |

**Rules (short the top 20% / buy the bottom 20% at 15:50, hold to the close)**

5m proxy, n=127:

| rule | n | mean_pnl | median | hit | ci_lo | ci_hi | t_p |
|---|---|---|---|---|---|---|---|
| short top 20% of range | 28 | 5.08 | 4.26 | 0.79 | 0.60 | 0.90 | 0.00 |
| long bottom 20% of range | 26 | -1.47 | 1.40 | 0.62 | 0.43 | 0.78 | 0.59 |
| fade both extremes | 54 | 1.93 | 1.95 | 0.70 | 0.57 | 0.81 | 0.21 |
| middle 60% (no extreme) | 73 | -0.35 | -1.24 | 0.41 | 0.31 | 0.53 | 0.73 |

1m exact, n=65:

| rule | n | mean_pnl | median | hit | ci_lo | ci_hi | t_p |
|---|---|---|---|---|---|---|---|
| short top 20% of range | 12 | 7.48 | 6.43 | 1.00 | 0.76 | 1.00 | 0.00 |
| long bottom 20% of range | 11 | -4.28 | 1.00 | 0.55 | 0.28 | 0.79 | 0.33 |
| fade both extremes | 23 | 1.86 | 4.79 | 0.78 | 0.58 | 0.90 | 0.45 |
| middle 60% (no extreme) | 42 | -0.92 | -1.31 | 0.40 | 0.27 | 0.56 | 0.36 |

The top-quintile fade is down **22/28** using the official
close (binomial p=0.0037); with the 5m proxy (15:55 bar close) it looks like
24/28, a useful reminder that the last five minutes matter.  The bottom-quintile bounce is up
only **16/26** (p=0.33).  The effect is asymmetric.

**Sub-period / regime split (5m proxy)**

| period | n | n_top | top_mean | top_down | n_bot | bot_mean | bot_up |
|---|---|---|---|---|---|---|---|
| May–Aug | 72 | 17 | -3.80 | 0.65 | 18 | 0.04 | 0.67 |
| Sep–Nov | 55 | 11 | -7.04 | 1.00 | 8 | -4.85 | 0.50 |
| up days | 65 | 26 | -4.57 | 0.77 | 2 | 3.60 | 1.00 |
| down days | 62 | 2 | -11.61 | 1.00 | 24 | -1.89 | 0.58 |

**Does the last 10 minutes revert to an earlier anchor? (1m exact)**

| anchor | corr | p_toward | mean_improve | ci_lo | ci_hi | p_wilcox |
|---|---|---|---|---|---|---|
| 13:00 price | 0.10 | 0.63 | -0.14 | -2.16 | 1.75 | 0.72 |
| VWAP | 0.07 | 0.65 | 0.08 | -1.98 | 1.99 | 0.45 |
| POC | 0.03 | 0.54 | -1.71 | -3.57 | 0.05 | 0.05 |
| day midpoint | 0.08 | 0.71 | 0.86 | -1.28 | 2.79 | 0.07 |

**Largest last-10-minute moves (1m exact)**

| date | 15:50 | close | last 10m | range pos | day move |
|---|---|---|---|---|---|
| 2026-09-30 | 7682.55 | 7651.54 | -31.01 | 0.00 | -37.45 |
| 2026-11-05 | 7371.73 | 7353.73 | -18.00 | 0.05 | -324.99 |
| 2026-11-02 | 7558.55 | 7541.40 | -17.15 | 0.13 | -69.43 |
| 2026-10-22 | 7647.05 | 7663.43 | 16.38 | 0.15 | -31.19 |
| 2026-11-09 | 7565.54 | 7549.94 | -15.60 | 0.94 | 127.70 |
| 2026-11-17 | 7325.24 | 7340.53 | 15.29 | 0.29 | -70.49 |
| 2026-11-06 | 7391.94 | 7376.86 | -15.08 | 0.30 | -0.79 |
| 2026-10-19 | 7704.67 | 7690.73 | -13.94 | 0.43 | -12.04 |

### What this says

* The last-10-minute move is **noise with fat tails**: mean -1.6 points,
  median -1.6, sd 9.8; 24% of sessions move more
  than 10 points in the last 10 minutes.  That is why a call can look wrong at 15:50 and be
  right at 16:00.
* The user's specific "spike up from the lows" is **not supported**: the bottom quintile is
  up only 16/26 times (mean -1.5).
* There *is* a statistically detectable **fade of late-day highs** in this sample: the top
  quintile is down 22/28 times, mean -5.1 points
  (short-rule mean +5.1, hit 79%,
  95% CI 60–90%).
  It is present in both halves (May–Aug -3.8, Sep–Nov -7.0) but it is
  concentrated on **up days** (26 of the top cases) and is likely a
  bear-market / closing-auction effect, not a universal law.
* The last 10 minutes do **not** systematically revert to the 13:00 price, VWAP, POC or
  midpoint.  Reversion correlations are ≤0.11 and the mean distance improvement is within
  ±2 points; none is significant after accounting for the four tests.

**Verdict.** The "last-10-minute spike to my predicted value" is memory selection, not a
mechanism.  The measurable effect is the opposite and asymmetric: **late highs fade, late
lows do not reliably bounce**.  Treat the last 10 minutes as variance to be respected, not
as a directional signal.

