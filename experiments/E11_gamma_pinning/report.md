# E11 — 0DTE gamma / OI pinning

**Question.** The user's "7340 butterfly" suggests the close is pinned by option
positioning.  Does the highest-gamma strike, the call/put wall, max OI, max pain, or the
gamma-weighted center beat spot as a forecast of the close?

**Data.** 0DTE GEX snapshots from CBOE delayed quotes, 2026-08-13 to 2026-11-17.  For each
cutoff, use the latest snapshot at or before it (≤90 minutes old).  Profile strikes are
5-point increments within ±2% of spot.  "Near" means within ±0.5% of spot.

**At 13:00 ET** (n=34)

| anchor | n | MAE | median AE | ±5 | ±10 | ±10 lo | ±10 hi | closer than spot | ΔMAE | BH q |
|---|---|---|---|---|---|---|---|---|---|---|
| spot | 34 | 18.34 | 12.26 | 0.29 | 0.44 | 0.29 | 0.61 | 0.00 |  |  |
| peak | 34 | 24.83 | 18.73 | 0.06 | 0.29 | 0.17 | 0.46 | 0.29 | 6.49 | 0.00 |
| call | 34 | 24.28 | 17.63 | 0.18 | 0.35 | 0.21 | 0.52 | 0.26 | 5.94 | 0.01 |
| put | 34 | 20.04 | 15.02 | 0.12 | 0.38 | 0.24 | 0.55 | 0.44 | 1.70 | 0.58 |
| maxoi_all | 34 | 82.28 | 85.46 | 0.00 | 0.03 | 0.01 | 0.15 | 0.06 | 63.94 | 0.00 |
| maxoi_near | 34 | 26.59 | 23.00 | 0.06 | 0.21 | 0.10 | 0.37 | 0.21 | 8.25 | 0.00 |
| maxcoi | 34 | 104.20 | 114.96 | 0.00 | 0.06 | 0.02 | 0.19 | 0.03 | 85.86 | 0.00 |
| maxpoi | 34 | 98.17 | 107.48 | 0.00 | 0.00 | 0.00 | 0.10 | 0.06 | 79.83 | 0.00 |
| maxpain_all | 34 | 40.36 | 36.24 | 0.09 | 0.18 | 0.08 | 0.34 | 0.21 | 22.02 | 0.00 |
| maxpain_near | 34 | 26.67 | 21.85 | 0.03 | 0.12 | 0.05 | 0.27 | 0.26 | 8.33 | 0.00 |
| gcenter | 34 | 44.51 | 33.15 | 0.03 | 0.12 | 0.05 | 0.27 | 0.09 | 26.17 | 0.00 |

**Attraction slope** — regress `close − spot` on `anchor − spot` at the cutoff.  A slope of
1 means the close moves all the way to the anchor; 0 means no attraction.

| cutoff | anchor | beta | ci_lo | ci_hi | n |
|---|---|---|---|---|---|
| 13:00 | peak | -0.32 | -0.74 | 0.50 | 34 |
| 13:00 | maxoi_near | 0.00 | -0.42 | 0.41 | 34 |
| 13:00 | maxpain_near | 0.03 | -0.40 | 0.60 | 34 |
| 13:00 | gcenter | -0.02 | -0.34 | 0.39 | 33 |
| 13:00 | put | 0.35 | -0.31 | 0.85 | 34 |
| 13:00 | call | 0.06 | -0.89 | 1.12 | 34 |
| 14:00 | peak | -0.07 | -0.55 | 0.26 | 54 |
| 14:00 | maxoi_near | 0.13 | -0.07 | 0.36 | 54 |
| 14:00 | maxpain_near | 0.12 | -0.09 | 0.39 | 54 |
| 14:00 | gcenter | 0.12 | -0.07 | 0.33 | 51 |
| 14:00 | put | 0.44 | -0.10 | 0.90 | 54 |
| 14:00 | call | -0.06 | -0.64 | 0.18 | 54 |
| 15:00 | peak | 0.03 | -1.04 | 0.60 | 57 |
| 15:00 | maxoi_near | -0.01 | -0.25 | 0.25 | 57 |
| 15:00 | maxpain_near | 0.23 | -0.03 | 0.49 | 57 |
| 15:00 | gcenter | 0.12 | -0.06 | 0.31 | 53 |
| 15:00 | put | 0.51 | -0.01 | 0.97 | 57 |
| 15:00 | call | -0.44 | -0.70 | 0.32 | 57 |

**Conditional on how close spot already is to the peak-gamma strike**

| dist_bin | n | peak MAE | spot MAE | peak within5 | cutoff |
|---|---|---|---|---|---|
| <0.25% | 28.00 | 19.27 | 16.11 | 0.07 | 13:00 |
| 0.25-0.5% | 4.00 | 26.88 | 21.21 | 0.00 | 13:00 |
| >0.5% | 2.00 | 98.62 | 43.77 | 0.00 | 13:00 |
| <0.25% | 46.00 | 17.54 | 14.45 | 0.09 | 14:00 |
| 0.25-0.5% | 7.00 | 22.61 | 8.90 | 0.00 | 14:00 |
| >0.5% | 1.00 | 40.73 | 10.84 | 0.00 | 14:00 |
| <0.25% | 52.00 | 16.00 | 13.22 | 0.19 | 15:00 |
| 0.25-0.5% | 4.00 | 18.49 | 8.08 | 0.00 | 15:00 |
| >0.5% | 1.00 | 6.27 | 54.69 | 0.00 | 15:00 |

**2026-11-17 (the "7340" day)**

| date | cutoff | snapshot | close | spot | peak γ strike | call wall | put wall | max pain (near) | γ center |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-17 | 15:00 | 15:00 | 7340.53 | 7325.35 | 7350.00 | 7355.00 | 7300.00 | 7355.00 | 7355.18 |

Top gamma strikes in the 15:00 profile (the close was 7340.53):

| strike | call γ | put γ | net γ | call OI | put OI |
|---|---|---|---|---|---|
| 7350.00 | 53113414 | -1868435261 | -1815321846 | 101 | 3553 |
| 7300.00 | 12234652 | -1657285560 | -1645050908 | 24 | 3251 |
| 7325.00 | 32647203 | -1047221812 | -1014574610 | 39 | 1251 |
| 7340.00 | 53424647 | -1017177156 | -963752509 | 76 | 1447 |
| 7295.00 | 1271760 | -803328319 | -802056559 | 3 | 1895 |
| 7320.00 | 46491677 | -812380888 | -765889211 | 57 | 996 |
| 7290.00 | 2790359 | -750955423 | -748165064 | 8 | 2153 |
| 7345.00 | 43814006 | -723856742 | -680042737 | 71 | 1173 |

### What this says

* **Spot is the best anchor.**  At 13:00 it has MAE
  18.3; the peak-gamma strike has
  24.8, and it is closer than spot on only
  29% of days.  Max pain and max OI are far
  worse — their strikes sit far from spot because open interest is concentrated in far
  wings, not at the money.
* The attraction slopes are small (peak -0.32 at 13:00,
  95% CI -0.74 to +0.50) and
  the confidence intervals include zero.  There is no reliable pull to the gamma strike.
* On 2026-11-17 the 15:00 snapshot had spot 7325, peak 7350, close 7340.5.  The close landed
  between them; the peak was 9.5 points away, spot 15.2.  That is one day, not a law.
* A 5-point pin rate of 6% for the peak strike is not
  better than the base rate of being within 5 points of the current price
  (29%).

**Verdict.** Rejected as a point-forecast mechanism.  Gamma positioning may affect *intraday*
path and volatility, but this archive does not show a reliable close-pinning edge.  The
butterfly story is better explained by the current price being close to a round strike that
the user selected with judgment.

