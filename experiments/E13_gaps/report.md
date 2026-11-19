# E13 — Gaps, prior-day levels and fill probabilities

**Question.** Do opening gaps fill?  Does the close stay on the gap side?  Are prior-day
high/low/close meaningful "areas" for the close?

**Method.** Gap = today's open − prior close.  A gap is "filled" if price touches the prior
close at any time.  We also measure fill by 13:00 and whether the official close finishes on
the gap side.  127 sessions.

**Gap events**

| gap | event | n | hits | rate | CI lo | CI hi | p vs 50% |
|---|---|---|---|---|---|---|---|
| up | touched prior close at any time | 73 | 39 | 0.53 | 0.42 | 0.64 | 0.64 |
| up | touched prior close by 13:00 | 73 | 34 | 0.47 | 0.36 | 0.58 | 0.64 |
| up | close stays on gap side of prior close | 73 | 54 | 0.74 | 0.63 | 0.83 | 0.00 |
| down | touched prior close at any time | 54 | 21 | 0.39 | 0.27 | 0.52 | 0.13 |
| down | touched prior close by 13:00 | 54 | 19 | 0.35 | 0.24 | 0.49 | 0.04 |
| down | close stays on gap side of prior close | 54 | 46 | 0.85 | 0.73 | 0.92 | 0.00 |

**By gap size**

| gap_bin | n | fill rate | fill by 13:00 | mean gap % |
|---|---|---|---|---|
| <0.10% | 24.00 | 0.79 | 0.75 | 0.01 |
| 0.10–0.30% | 42.00 | 0.55 | 0.45 | 0.03 |
| 0.30–0.60% | 39.00 | 0.36 | 0.31 | 0.07 |
| >0.60% | 22.00 | 0.18 | 0.18 | 0.04 |

**Prior-day level events**

| event | n | hits | rate | ci_lo | ci_hi |
|---|---|---|---|---|---|
| close above prior high | 127 | 39 | 0.31 | 0.23 | 0.39 |
| close below prior low | 127 | 35 | 0.28 | 0.21 | 0.36 |
| close inside prior range | 127 | 53 | 0.42 | 0.34 | 0.50 |

**Gap direction vs close side** — Fisher exact p=0.188.

### What this says

* Gaps do **not** reliably fill — only 53% of up-gaps and
  39% of down-gaps touch the prior close at any point.  The up-gap
  rate is indistinguishable from 50% (p=0.64);
  the down-gap rate is below 50% (p=0.13).  About
  47% / 35% have filled by 13:00, so the
  "fill" is mostly an afternoon event when it happens at all.
* The close stays on the gap side far more often than it fills: an up-gap closes above the
  prior close 74% of the time, a down-gap closes below
  85%.  Gap direction is a weak trend signal for the day,
  not a magnet.
* Prior-day high/low are not close magnets: only 42% of
  closes finish inside yesterday's range; the rest break out.
* Larger gaps are **less** likely to fill, not more: fill rates fall from
  79% for gaps under 0.10% to 18% for gaps over 0.60%.
  The common "big gap must fill" rule is not supported.

**Verdict.** Rejected as a "gap fill" law and as a close forecast.  Gaps fill only about
half the time (less for big gaps), while the close usually stays on the gap side; prior-day
levels do not pull the close to them.

