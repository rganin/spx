# E01 — The information clock

**Question.** If the best point forecast is simply the latest price, how does its
error distribution shrink through the session?  This is the "information clock" and the
upper bound that any smarter model must beat.

**Data.** 127 sessions, 2026-05-19 to 2026-11-17. 5-minute bars; target = official daily
close.  No look-ahead: at cutoff T only bars stamped ≤ T are used.  CT = ET − 1.

**Method.** Point forecast = last 5m close at T.  Error = official close − forecast.
Hit rate = fraction of sessions with |error| ≤ band.  95% intervals are Wilson.

| cutoff ET | cutoff CT | MAE | median AE | ±5 | ±10 | ±10 lo | ±10 hi | ±20 | 80% half-width | 90% half-width | close inside current range | P(close>price) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10:00 | 09:00 | 30.12 | 22.32 | 0.11 | 0.20 | 0.14 | 0.28 | 0.44 | 46.08 | 66.06 | 0.32 | 0.45 |
| 11:00 | 10:00 | 25.05 | 18.58 | 0.17 | 0.31 | 0.24 | 0.40 | 0.52 | 37.81 | 55.53 | 0.49 | 0.48 |
| 12:00 | 11:00 | 22.18 | 15.19 | 0.16 | 0.32 | 0.25 | 0.41 | 0.60 | 34.23 | 46.65 | 0.57 | 0.47 |
| 12:30 | 11:30 | 19.11 | 12.16 | 0.26 | 0.41 | 0.33 | 0.50 | 0.66 | 30.48 | 42.31 | 0.64 | 0.43 |
| 13:00 | 12:00 | 17.36 | 10.84 | 0.27 | 0.47 | 0.39 | 0.56 | 0.69 | 26.84 | 37.58 | 0.72 | 0.44 |
| 13:30 | 12:30 | 14.71 | 8.73 | 0.31 | 0.56 | 0.47 | 0.64 | 0.78 | 23.01 | 35.50 | 0.80 | 0.45 |
| 14:00 | 13:00 | 13.75 | 8.95 | 0.31 | 0.54 | 0.46 | 0.63 | 0.82 | 18.88 | 29.46 | 0.83 | 0.44 |
| 14:30 | 13:30 | 11.99 | 7.82 | 0.33 | 0.57 | 0.48 | 0.65 | 0.83 | 17.16 | 25.99 | 0.84 | 0.41 |
| 15:00 | 14:00 | 11.01 | 7.68 | 0.28 | 0.64 | 0.55 | 0.72 | 0.90 | 14.11 | 19.84 | 0.87 | 0.46 |
| 15:30 | 14:30 | 8.54 | 5.97 | 0.43 | 0.66 | 0.58 | 0.74 | 0.91 | 12.05 | 17.01 | 0.92 | 0.45 |
| 15:45 | 14:45 | 7.46 | 5.49 | 0.46 | 0.73 | 0.65 | 0.80 | 0.94 | 11.68 | 15.73 | 0.93 | 0.39 |
| 15:50 | 14:50 | 7.05 | 4.49 | 0.53 | 0.76 | 0.68 | 0.83 | 0.95 | 11.18 | 15.63 | 0.93 | 0.41 |
| 15:55 | 14:55 | 4.78 | 3.46 | 0.65 | 0.88 | 0.81 | 0.93 | 0.97 | 6.46 | 10.92 | 0.93 | 0.44 |

**Earliest cutoff meeting an accuracy bar**

| event | criterion | earliest cutoff (ET) |
|---|---|---|
| close within ±10 pts | ±10 ≥ 50% | 13:20 |
| close within ±10 pts | ±10 ≥ 60% | 14:25 |
| close within ±10 pts | ±10 ≥ 80% | 15:55 |
| close within ±20 pts | ±20 ≥ 80% | 13:45 |
| close within ±20 pts | ±20 ≥ 90% | 15:05 |
| close within ±30 pts | ±30 ≥ 90% | 13:45 |

### What this says

* The close is **not determined at 13:00 ET**.  At 13:00 ET (12:00 CT) the typical error is
  17.4 points, only 47% of closes are within ±10,
  and the 90% cone is ±38 points.
* The user's window is real but it is a **probability statement**, not an exact one.  By
  14:00 ET (13:00 CT) the ±20 hit rate is 82% and the ±10 rate is
  54%.
* The cone collapses in the last 30 minutes.  At 15:30 ET the ±10 rate is
  66%; at 15:50 it is 76%; at 15:55 it is
  88%.
* A "gut" call made at 13:00 ET deserves credit if it is within ~±25 points, not if it is
  within 1 point.  The last 10 minutes can move the print by more than 20 points, so a
  prediction that looks wrong at 15:50 can still be right at 16:00 (2026-11-17 is exactly
  that case: the 15:50 bar closed at 7320.17 (the 15:55 price), the official close was 7340.53).

**Verdict.** The information clock is strongly statistically real: error falls broadly
with time and the hit-rate curves are tight.  The strong version of the hypothesis ("the
close is knowable by 12:00-13:00 CT") is false in the point-forecast sense.  The useful
version is a calibrated cone, developed in E08/E14.

