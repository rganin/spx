# E02 — Level magnets

**Question.** The user's method is to "line up certain areas" on the 5-minute chart.
Does any computable level — VWAP, market-profile POC, day midpoint, opening range, prior
day, a round strike — beat the current price as a forecast of the close?

**Method.** At each cutoff we compute 24 causal levels and score them against the official
close.  ΔMAE < 0 means the level beats the current price.  Paired bootstrap over sessions,
BH-adjusted q across all level×cutoff tests.

| cutoff | anchor / forecast | MAE | median AE | ±10 | ±20 | ΔMAE vs price | P(closer than price) | BH q |
|---|---|---|---|---|---|---|---|---|
| 13:00 | current price | 17.36 | 10.84 | 0.47 | 0.69 |  |  |  |
| 13:00 | VWAP last 30m | 17.43 | 11.37 | 0.46 | 0.71 | 0.07 | 0.51 | 0.88 |
| 13:00 | nearest 5 | 17.46 | 11.07 | 0.45 | 0.69 | 0.11 | 0.49 | 0.50 |
| 13:00 | nearest 10 | 17.47 | 11.06 | 0.45 | 0.69 | 0.11 | 0.50 | 0.70 |
| 13:00 | POC last 30m | 17.63 | 11.39 | 0.45 | 0.71 | 0.27 | 0.50 | 0.64 |
| 13:00 | VWAP last 60m | 18.41 | 12.58 | 0.44 | 0.70 | 1.05 | 0.42 | 0.09 |
| 13:00 | nearest 25 | 18.45 | 13.64 | 0.38 | 0.69 | 1.09 | 0.46 | 0.13 |
| 13:00 | POC last 60m | 18.80 | 12.40 | 0.42 | 0.69 | 1.44 | 0.44 | 0.06 |
| 13:00 | EMA20 5m | 18.90 | 11.75 | 0.41 | 0.69 | 1.54 | 0.43 | 0.03 |
| 13:00 | EMA50 5m | 21.20 | 16.45 | 0.35 | 0.64 | 3.84 | 0.35 | 0.01 |
| 13:00 | VWAP (open→T) | 21.81 | 16.28 | 0.35 | 0.60 | 4.45 | 0.36 | 0.01 |
| 13:00 | nearest 50 | 22.16 | 18.53 | 0.30 | 0.55 | 4.80 | 0.36 | 0.00 |
| 13:00 | POC (open→T) | 23.46 | 17.74 | 0.34 | 0.54 | 6.10 | 0.34 | 0.00 |
| 13:00 | day midpoint | 24.07 | 16.24 | 0.35 | 0.57 | 6.71 | 0.33 | 0.00 |
| 13:00 | morning midpoint | 25.32 | 16.24 | 0.35 | 0.56 | 7.96 | 0.33 | 0.00 |
| 13:00 | IB midpoint | 29.25 | 20.88 | 0.26 | 0.48 | 11.89 | 0.31 | 0.00 |
| 13:00 | nearest 100 | 31.33 | 27.21 | 0.17 | 0.37 | 13.97 | 0.27 | 0.00 |
| 13:00 | IB low | 33.75 | 26.43 | 0.19 | 0.39 | 16.39 | 0.31 | 0.00 |
| 13:00 | day open | 35.13 | 27.59 | 0.25 | 0.39 | 17.77 | 0.25 | 0.00 |
| 13:00 | IB high | 35.21 | 22.99 | 0.19 | 0.44 | 17.85 | 0.20 | 0.00 |
| 13:00 | prior close | 49.51 | 37.16 | 0.11 | 0.25 | 32.15 | 0.22 | 0.00 |
| 13:00 | prior midpoint | 51.89 | 41.12 | 0.15 | 0.23 | 34.53 | 0.20 | 0.00 |
| 13:00 | prior low | 58.94 | 45.19 | 0.14 | 0.25 | 41.58 | 0.22 | 0.00 |
| 13:00 | prior high | 60.50 | 47.73 | 0.10 | 0.25 | 43.14 | 0.10 | 0.00 |
| 14:00 | VWAP last 30m | 13.52 | 7.74 | 0.59 | 0.81 | -0.23 | 0.49 | 0.60 |
| 14:00 | nearest 5 | 13.56 | 8.64 | 0.55 | 0.83 | -0.19 | 0.55 | 0.16 |
| 14:00 | POC last 30m | 13.63 | 7.74 | 0.60 | 0.80 | -0.11 | 0.51 | 0.82 |
| 14:00 | current price | 13.75 | 8.95 | 0.54 | 0.82 |  |  |  |
| 14:00 | nearest 10 | 13.79 | 9.12 | 0.54 | 0.82 | 0.04 | 0.51 | 0.88 |
| 14:00 | VWAP last 60m | 14.13 | 7.93 | 0.57 | 0.80 | 0.38 | 0.50 | 0.61 |
| 14:00 | EMA20 5m | 14.77 | 10.34 | 0.49 | 0.80 | 1.02 | 0.41 | 0.15 |
| 14:00 | POC last 60m | 14.92 | 9.11 | 0.54 | 0.78 | 1.17 | 0.50 | 0.23 |
| 14:00 | nearest 25 | 15.40 | 11.14 | 0.47 | 0.77 | 1.65 | 0.38 | 0.01 |
| 14:00 | EMA50 5m | 17.54 | 12.53 | 0.42 | 0.70 | 3.79 | 0.39 | 0.00 |
| 14:00 | nearest 50 | 18.12 | 14.24 | 0.39 | 0.64 | 4.37 | 0.33 | 0.00 |
| 14:00 | VWAP (open→T) | 19.43 | 14.44 | 0.39 | 0.66 | 5.68 | 0.38 | 0.00 |
| 14:00 | POC (open→T) | 20.73 | 14.22 | 0.42 | 0.64 | 6.98 | 0.33 | 0.00 |
| 14:00 | day midpoint | 22.13 | 15.41 | 0.35 | 0.63 | 8.38 | 0.34 | 0.00 |
| 14:00 | morning midpoint | 25.32 | 16.24 | 0.35 | 0.56 | 11.57 | 0.33 | 0.00 |
| 14:00 | IB midpoint | 29.25 | 20.88 | 0.26 | 0.48 | 15.51 | 0.26 | 0.00 |
| 14:00 | nearest 100 | 29.68 | 26.53 | 0.18 | 0.38 | 15.94 | 0.21 | 0.00 |
| 14:00 | IB low | 33.75 | 26.43 | 0.19 | 0.39 | 20.00 | 0.24 | 0.00 |
| 14:00 | day open | 35.13 | 27.59 | 0.25 | 0.39 | 21.38 | 0.23 | 0.00 |
| 14:00 | IB high | 35.21 | 22.99 | 0.19 | 0.44 | 21.46 | 0.14 | 0.00 |
| 14:00 | prior close | 49.51 | 37.16 | 0.11 | 0.25 | 35.76 | 0.17 | 0.00 |
| 14:00 | prior midpoint | 51.89 | 41.12 | 0.15 | 0.23 | 38.14 | 0.17 | 0.00 |
| 14:00 | prior low | 58.94 | 45.19 | 0.14 | 0.25 | 45.19 | 0.16 | 0.00 |
| 14:00 | prior high | 60.50 | 47.73 | 0.10 | 0.25 | 46.75 | 0.08 | 0.00 |

**At 13:00 ET the best independent level is VWAP last 30m**: MAE 17.4 vs
17.4 for the current price; ΔMAE +0.1 points
(95% CI -0.7 to +0.8, q=0.88).  Every independent level is
worse; the only rows that match the current price are round-number proxies (nearest 5/10)
that are, by construction, within a few points of it.  The recent 60-minute VWAP and POC
come closest, which is consistent with the chart "feeling" meaningful, but the current price
still wins.

**The oracle is sobering.**  Even the *full-day* POC — computed with the afternoon data
that did not exist at 13:00 — has MAE 14.4, only 2.9 points better than the
13:00 price.  There is no single level on the chart that encodes the close.

**What is true.**  The close remains inside the range that has already printed at 13:00
73.2% of the time (E01).  That is a *range* statement, not a point forecast, and it is the useful
part of the "levels" intuition.

**Verdict.** Rejected as a point-forecast mechanism.  VWAP/POC/midpoint are not magnets that
pull the close to them; they are lagging descriptions of where price has already been.

