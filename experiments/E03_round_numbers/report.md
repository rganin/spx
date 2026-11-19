# E03 — Round-number / strike pinning

**Question.** Is the user's 7340 butterfly a round-number magnet, or a good call?
If SPX closes preferentially on multiples of 5/10/25/50/100, the mod-k distribution is not
uniform and the nearest strike is a better forecast than the current price.

**Test 1 — distribution of the official close modulo k.**  Under no pinning, close mod k is
uniform on [0,k).  KS test; distance to the nearest multiple has expectation k/4.

| k | n | mean dist | expected | CI lo | CI hi | within 1pt | expected 1pt | CI lo | CI hi | KS stat | KS p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 127 | 1.26 | 1.25 | 1.1458228884719488 | 1.3776441198634348 | 0.35 | 0.40 | 0.27653790300368086 | 0.44067741689457773 | 0.06 | 0.70 |
| 10 | 127 | 2.48 | 2.50 | 2.2425017109067418 | 2.726248961921752 | 0.20 | 0.20 | 0.137040400556687 | 0.27446175166401354 | 0.09 | 0.23 |
| 25 | 127 | 6.36 | 6.25 | 5.73472304456816 | 6.993394554318405 | 0.07 | 0.08 | 0.037727631027679204 | 0.12920398705097466 | 0.04 | 0.97 |
| 50 | 127 | 12.31 | 12.50 | 11.084587613804135 | 13.535658468411663 | 0.05 | 0.04 | 0.021829492501269893 | 0.09924515042575026 | 0.08 | 0.37 |
| 100 | 127 | 25.74 | 25.00 | 23.161897145669293 | 28.246474955401084 | 0.03 | 0.02 | 0.012314800861092427 | 0.07818852529817191 | 0.05 | 0.82 |

**Test 2 — nearest round strike as a forecast at 13:00 ET.**

| cutoff | k | MAE | median AE | ±5 | ±10 | ±10 lo | ±10 hi | ΔMAE vs price | P(closer than price) |
|---|---|---|---|---|---|---|---|---|---|
| 13:00 | 5 | 17.46 | 11.07 | 0.26 | 0.45 | 0.37 | 0.54 | 0.11 | 0.49 |
| 13:00 | 10 | 17.47 | 11.06 | 0.26 | 0.45 | 0.37 | 0.54 | 0.11 | 0.50 |
| 13:00 | 25 | 18.45 | 13.64 | 0.18 | 0.38 | 0.30 | 0.46 | 1.09 | 0.46 |
| 13:00 | 50 | 22.16 | 18.53 | 0.14 | 0.30 | 0.23 | 0.38 | 4.80 | 0.36 |
| 13:00 | 100 | 31.33 | 27.21 | 0.07 | 0.17 | 0.12 | 0.25 | 13.97 | 0.27 |

**Test 3 — how rare is an exact call?**  At 13:00 ET, the chance that the close lands within
0.5 / 1 / 2 / 5 points of the *current price* (the best available forecast):

| cutoff | band (pts) | n | hits | rate | CI lo | CI hi |
|---|---|---|---|---|---|---|
| 13:00 | 0.50 | 127 | 2 | 0.02 | 0.00 | 0.06 |
| 13:00 | 1.00 | 127 | 6 | 0.05 | 0.02 | 0.10 |
| 13:00 | 2.00 | 127 | 12 | 0.09 | 0.05 | 0.16 |
| 13:00 | 5.00 | 127 | 34 | 0.27 | 0.20 | 0.35 |
| 13:00 | 10.00 | 127 | 60 | 0.47 | 0.39 | 0.56 |

### What this says

* There is **no excess mass** at multiples of 5 or 10.  Observed mean distance is
  1.26 vs 1.25 expected for k=5; the mod-5 KS p-value is
  0.70.  Multiples of 25/50/100 are if anything slightly *less* populated than chance.
* A round strike is not a better point forecast than the current price; it is the current
  price plus rounding noise.
* A call that lands within 0.5 points at 13:00 has a base rate of only
  2% (95% CI
  0–6%).
  Landing within 5 points has a base rate of
  27%.  One perfect 7340 call is a good
  day, not evidence of a round-number law.

**Verdict.** Rejected.  Round numbers are not a mechanism.  If a strike matters, it must be
because of option positioning (tested in E11), not because the integer is round.

