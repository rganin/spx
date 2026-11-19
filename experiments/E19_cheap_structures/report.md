# E19 — Cheap butterflies and condors: the probability/price frontier

**Question.** A butterfly 7335/7340/7345 bought for **0.35** pays **4.65** if SPX
settles at 7340 — a 13x.  Can a rule produce that with a *high* probability, and how do you
choose the target and the structure?  This experiment turns the gut feel into arithmetic.

**Short answer.** There is an exact law.  For any structure with historical fair value `F`
bought for debit `D`:

`P(win) × (average winner multiple) = F / D`

At fair value (`D = F`) the product is **1** and the trade has **zero edge**; the structure's
shape only decides whether you sit at *high probability / low multiple* or *low probability /
high multiple*.  A 13x payoff therefore implies a **~14% win rate** regardless of how good the
chart looks.  High probability and high multiple cannot coexist at a fair price.

---

### 1. The law, measured: every structure at its own fair value

At 14:00, buying each structure at exactly its fair debit:

| structure | fair F | P(win) at fair | avg winner | winner / F | P x R | P(max payoff) | max payoff |
|---|---|---|---|---|---|---|---|
| butterfly W=5 | 0.87 | 0.25 | 3.34 | 3.84 | 0.97 | 0.00 | 5 |
| butterfly W=10 | 2.98 | 0.39 | 6.97 | 2.34 | 0.92 | 0.00 | 10 |
| butterfly W=15 | 6.13 | 0.49 | 11.02 | 1.80 | 0.88 | 0.00 | 15 |
| butterfly W=20 | 9.93 | 0.54 | 15.49 | 1.56 | 0.85 | 0.00 | 20 |
| butterfly W=25 | 14.25 | 0.56 | 20.32 | 1.43 | 0.80 | 0.00 | 25 |
| butterfly W=30 | 18.72 | 0.58 | 25.07 | 1.34 | 0.78 | 0.00 | 30 |
| condor 5/10 M=5 | 2.11 | 0.43 | 4.57 | 2.17 | 0.94 | 0.31 | 5 |
| condor 10/15 M=5 | 3.15 | 0.61 | 4.89 | 1.56 | 0.94 | 0.54 | 5 |
| condor 10/20 M=10 | 6.95 | 0.65 | 9.74 | 1.40 | 0.92 | 0.54 | 10 |
| condor 15/20 M=5 | 3.80 | 0.73 | 4.97 | 1.31 | 0.96 | 0.69 | 5 |
| condor 20/25 M=5 | 4.32 | 0.83 | 5.00 | 1.16 | 0.96 | 0.82 | 5 |
| condor 20/30 M=10 | 8.79 | 0.85 | 9.97 | 1.14 | 0.97 | 0.82 | 10 |
| condor 25/30 M=5 | 4.47 | 0.89 | 5.00 | 1.12 | 1.00 | 0.89 | 5 |
| condor 35/40 M=5 | 4.62 | 0.92 | 5.00 | 1.08 | 1.00 | 0.92 | 5 |
| condor 40/45 M=5 | 4.65 | 0.93 | 5.00 | 1.08 | 1.00 | 0.93 | 5 |
| condor 45/50 M=5 | 4.66 | 0.93 | 5.00 | 1.07 | 1.00 | 0.93 | 5 |

Read the `P × R` column: it is **≈ 1.0 for every row** (slightly below for butterflies
because a "loss" still pays a partial amount near the wings, while for wide condors the loss is
almost always a full zero).  That is the law.  At fair value:

* a **W=5 butterfly** wins 25% of the time and pays 3.8x on a win;
* a **W=30 butterfly** wins 58% and pays 1.34x;
* a **±35/±40 condor** wins **92%** and pays **1.08x** — you risk 4.62 to make 0.38.

All three are zero-EV.  The only difference is the shape of the distribution of outcomes.

---

### 2. What a 0.35 quote actually buys

For each cutoff, the best structure whose fair value is within ±25% of the quote — i.e. what
the market would *fairly* sell you for that price:

| cutoff | quote D | fairly-priced structure | fair F | P(win) | avg winner mult | max payoff | max mult |
|---|---|---|---|---|---|---|---|
| 13:00 | 0.25 | butterfly W=5 off=-20 | 0.28 | 0.10 | 10.81 | 5 | 19.00 |
| 13:00 | 0.35 | butterfly W=5 off=-10 | 0.44 | 0.16 | 7.86 | 5 | 13.29 |
| 13:00 | 0.50 | butterfly W=5 off=+5 | 0.62 | 0.24 | 5.07 | 5 | 9.00 |
| 13:00 | 0.75 | butterfly W=5 off=+0 | 0.71 | 0.25 | 3.71 | 5 | 5.67 |
| 13:00 | 1.00 | butterfly W=10 off=-20 | 1.17 | 0.21 | 5.42 | 10 | 9.00 |
| 13:00 | 2.00 | butterfly W=10 off=+5 | 2.39 | 0.39 | 3.02 | 10 | 4.00 |
| 13:00 | 3.00 | butterfly W=15 off=+10 | 3.72 | 0.39 | 3.06 | 15 | 4.00 |
| 14:00 | 0.25 | butterfly W=5 off=+15 | 0.28 | 0.12 | 9.28 | 5 | 19.00 |
| 14:00 | 0.35 | butterfly W=5 off=-15 | 0.38 | 0.14 | 7.68 | 5 | 13.29 |
| 14:00 | 0.50 | butterfly W=5 off=+5 | 0.62 | 0.24 | 5.05 | 5 | 9.00 |
| 14:00 | 0.75 | butterfly W=5 off=+0 | 0.87 | 0.27 | 4.26 | 5 | 5.67 |
| 14:00 | 1.00 | butterfly W=5 off=+0 | 0.87 | 0.24 | 3.42 | 5 | 4.00 |
| 14:00 | 2.00 | butterfly W=10 off=-10 | 1.98 | 0.32 | 2.93 | 10 | 4.00 |
| 14:00 | 3.00 | butterfly W=10 off=-5 | 2.59 | 0.39 | 2.08 | 10 | 2.33 |
| 15:00 | 0.25 | butterfly W=5 off=-15 | 0.31 | 0.13 | 9.22 | 5 | 19.00 |
| 15:00 | 0.35 | butterfly W=5 off=-15 | 0.31 | 0.13 | 6.94 | 5 | 13.29 |
| 15:00 | 0.50 | butterfly W=5 off=+10 | 0.52 | 0.20 | 5.24 | 5 | 9.00 |
| 15:00 | 0.75 | butterfly W=5 off=-10 | 0.85 | 0.28 | 4.04 | 5 | 5.67 |
| 15:00 | 1.00 | butterfly W=5 off=-10 | 0.85 | 0.26 | 3.16 | 5 | 4.00 |
| 15:00 | 2.00 | butterfly W=10 off=+10 | 2.13 | 0.35 | 2.96 | 10 | 4.00 |
| 15:00 | 3.00 | butterfly W=10 off=-5 | 3.27 | 0.45 | 2.24 | 10 | 2.33 |

A fairly-priced **0.35** at 14:00 is a W=5 butterfly about **15 points from spot**, with a
**14%** win rate, a **7.7x** average winner and a **13x** maximum.  Your 2026-11-17 ticket
(W=5, 10 points above a 7329.44 spot) was worth **0.55** and won **18.1%** of the time, so
0.35 was a genuine 36% discount — but the 4.65 payoff was the 18% branch, not the base case.

---

### 2b. How "visible" is the close? (this is what makes the trade possible)

The butterfly only works if the close lands inside the tent.  Historical half-widths of
`close - price`, and the probability of finishing within a band:

| cutoff | range regime | n | median abs move | 80% half-width | 90% half-width | P(<=10) | P(<=15) | P(<=20) |
|---|---|---|---|---|---|---|---|---|
| 13:00 | all | 127 | 10.84 | 26.84 | 37.58 | 0.47 | 0.61 | 0.69 |
| 13:00 | narrow | 43 | 8.15 | 21.79 | 36.13 | 0.58 | 0.74 | 0.77 |
| 13:00 | normal | 42 | 11.84 | 26.96 | 31.80 | 0.43 | 0.60 | 0.69 |
| 13:00 | wide | 42 | 15.79 | 30.55 | 47.96 | 0.40 | 0.50 | 0.62 |
| 14:00 | all | 127 | 8.95 | 18.88 | 29.46 | 0.54 | 0.69 | 0.82 |
| 14:00 | narrow | 43 | 5.96 | 11.94 | 22.31 | 0.72 | 0.81 | 0.86 |
| 14:00 | normal | 42 | 11.86 | 18.47 | 22.09 | 0.45 | 0.62 | 0.81 |
| 14:00 | wide | 42 | 11.21 | 20.57 | 51.09 | 0.45 | 0.62 | 0.79 |
| 15:00 | all | 127 | 7.68 | 14.11 | 19.84 | 0.64 | 0.80 | 0.90 |
| 15:00 | narrow | 43 | 6.02 | 10.53 | 14.97 | 0.77 | 0.88 | 0.95 |
| 15:00 | normal | 42 | 7.60 | 12.44 | 15.54 | 0.67 | 0.86 | 0.98 |
| 15:00 | wide | 42 | 10.39 | 21.99 | 34.17 | 0.48 | 0.67 | 0.76 |

This is the honest version of "I can tell where it will close by noon".  At 14:00 the median
absolute error is **9 points** and the 80% half-width is **19 points** on an average day — but
only **12 points** on a narrow-range day and **21** on a wide one (with a 90% half-width of
51 on wide days).  By 15:00 those shrink to 7.7 / 14 / 20.  So the *same* butterfly is a much
better bet on a narrow, positive-gamma day, and that is exactly where the fair-value
multipliers in section 6 come from.

**Practical consequence:** before choosing strikes, look at today's range/ATR.  If the day has
already printed more than ~1.5 ATR by 14:00, expect a wide close distribution and either use
wider wings or demand a bigger discount.

### 3. Where the cheap structures live: the fair-value surface

Fair debit of a butterfly at **14:00**, by center offset and wing width:

| offset | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| -30 | 0.04 | 0.26 | 0.87 | 1.85 | 3.38 | 5.59 |
| -25 | 0.10 | 0.61 | 1.57 | 3.05 | 5.14 | 8.15 |
| -20 | 0.37 | 1.21 | 2.59 | 4.66 | 7.63 | 11.21 |
| -15 | 0.38 | 1.62 | 3.57 | 6.44 | 10.00 | 14.14 |
| -10 | 0.49 | 1.98 | 4.70 | 8.15 | 12.19 | 16.57 |
| -5 | 0.62 | 2.59 | 5.57 | 9.47 | 13.74 | 18.20 |
| 0 | 0.87 | 2.98 | 6.13 | 9.93 | 14.25 | 18.72 |
| 5 | 0.62 | 2.67 | 5.60 | 9.17 | 13.17 | 17.56 |
| 10 | 0.55 | 1.99 | 4.46 | 7.59 | 11.23 | 15.27 |
| 15 | 0.28 | 1.25 | 2.89 | 5.43 | 8.60 | 12.26 |
| 20 | 0.15 | 0.62 | 1.67 | 3.35 | 5.90 | 9.09 |
| 25 | 0.05 | 0.27 | 0.78 | 1.84 | 3.54 | 6.14 |
| 30 | 0.02 | 0.11 | 0.35 | 0.88 | 1.98 | 3.74 |

The tent is worth most at the money and decays fast as the center moves away.  A cheap ticket
is therefore *always* an off-center or narrow structure: you are buying the tail of the close
distribution, and the archive prices that tail explicitly.  There is no cheap ATM butterfly.

---

### 4. The frontier: 30% below fair at 14:00

Buying at `0.7 × F` is the realistic "good fill" case.  Every structure then lands on the same
hyperbola (`P × R = 1.43`), but at a different point:

| structure | fair F | debit 0.7F | P(win) | CI lo | CI hi | avg winner | max payoff | EV | EV % |
|---|---|---|---|---|---|---|---|---|---|
| butterfly W=5 | 0.87 | 0.61 | 0.28 | 0.21 | 0.36 | 3.12 | 5 | 0.26 | 0.43 |
| butterfly W=10 | 2.98 | 2.09 | 0.44 | 0.36 | 0.53 | 6.50 | 10 | 0.89 | 0.43 |
| butterfly W=15 | 6.13 | 4.29 | 0.56 | 0.47 | 0.64 | 10.32 | 15 | 1.84 | 0.43 |
| butterfly W=20 | 9.93 | 6.95 | 0.65 | 0.57 | 0.73 | 14.31 | 20 | 2.98 | 0.43 |
| butterfly W=25 | 14.25 | 9.98 | 0.69 | 0.61 | 0.77 | 18.84 | 25 | 4.28 | 0.43 |
| butterfly W=30 | 18.72 | 13.10 | 0.76 | 0.67 | 0.82 | 23.02 | 30 | 5.62 | 0.43 |
| condor 5/10 M=5 | 2.11 | 1.48 | 0.46 | 0.37 | 0.54 | 4.43 | 5 | 0.63 | 0.43 |
| condor 10/15 M=5 | 3.15 | 2.20 | 0.65 | 0.56 | 0.72 | 4.78 | 5 | 0.94 | 0.43 |
| condor 10/20 M=10 | 6.95 | 4.87 | 0.70 | 0.62 | 0.77 | 9.49 | 10 | 2.09 | 0.43 |
| condor 15/20 M=5 | 3.80 | 2.66 | 0.76 | 0.67 | 0.82 | 4.91 | 5 | 1.14 | 0.43 |
| condor 20/25 M=5 | 4.32 | 3.02 | 0.86 | 0.79 | 0.91 | 4.96 | 5 | 1.30 | 0.43 |
| condor 20/30 M=10 | 8.79 | 6.15 | 0.89 | 0.82 | 0.93 | 9.86 | 10 | 2.64 | 0.43 |
| condor 25/30 M=5 | 4.47 | 3.13 | 0.89 | 0.82 | 0.93 | 5.00 | 5 | 1.34 | 0.43 |
| condor 35/40 M=5 | 4.62 | 3.24 | 0.92 | 0.86 | 0.96 | 5.00 | 5 | 1.39 | 0.43 |
| condor 40/45 M=5 | 4.65 | 3.25 | 0.93 | 0.87 | 0.96 | 5.00 | 5 | 1.39 | 0.43 |
| condor 45/50 M=5 | 4.66 | 3.26 | 0.93 | 0.87 | 0.96 | 5.00 | 5 | 1.40 | 0.43 |

The same at **15:00**.  Fair values are **larger**, not smaller: with less time left the close
has less opportunity to travel away from the centre, so the tent is worth more and the win
rates improve:

| structure | fair F | debit 0.7F | P(win) | CI lo | CI hi | avg winner | max payoff | EV | EV % |
|---|---|---|---|---|---|---|---|---|---|
| butterfly W=5 | 0.70 | 0.49 | 0.24 | 0.17 | 0.32 | 2.89 | 5 | 0.21 | 0.43 |
| butterfly W=10 | 3.06 | 2.14 | 0.52 | 0.43 | 0.60 | 5.65 | 10 | 0.92 | 0.43 |
| butterfly W=15 | 6.80 | 4.76 | 0.65 | 0.57 | 0.73 | 9.68 | 15 | 2.04 | 0.43 |
| butterfly W=20 | 11.13 | 7.79 | 0.75 | 0.67 | 0.82 | 13.96 | 20 | 3.34 | 0.43 |
| butterfly W=25 | 15.72 | 11.00 | 0.80 | 0.72 | 0.86 | 18.54 | 25 | 4.71 | 0.43 |
| butterfly W=30 | 20.42 | 14.29 | 0.84 | 0.77 | 0.90 | 23.05 | 30 | 6.12 | 0.43 |
| condor 5/10 M=5 | 2.37 | 1.66 | 0.54 | 0.46 | 0.63 | 4.21 | 5 | 0.71 | 0.43 |
| condor 10/15 M=5 | 3.74 | 2.62 | 0.76 | 0.67 | 0.82 | 4.84 | 5 | 1.12 | 0.43 |
| condor 10/20 M=10 | 8.07 | 5.65 | 0.80 | 0.73 | 0.86 | 9.65 | 10 | 2.42 | 0.43 |
| condor 15/20 M=5 | 4.33 | 3.03 | 0.87 | 0.80 | 0.91 | 4.94 | 5 | 1.30 | 0.43 |
| condor 20/25 M=5 | 4.58 | 3.21 | 0.91 | 0.85 | 0.95 | 4.99 | 5 | 1.37 | 0.43 |
| condor 20/30 M=10 | 9.28 | 6.50 | 0.92 | 0.86 | 0.96 | 9.97 | 10 | 2.78 | 0.43 |
| condor 25/30 M=5 | 4.70 | 3.29 | 0.94 | 0.88 | 0.97 | 4.99 | 5 | 1.41 | 0.43 |
| condor 35/40 M=5 | 4.84 | 3.38 | 0.97 | 0.92 | 0.99 | 4.99 | 5 | 1.45 | 0.43 |
| condor 40/45 M=5 | 4.86 | 3.40 | 0.97 | 0.92 | 0.99 | 5.00 | 5 | 1.46 | 0.43 |
| condor 45/50 M=5 | 4.88 | 3.42 | 0.98 | 0.93 | 0.99 | 5.00 | 5 | 1.46 | 0.43 |

**This is the menu.**  Choose the row that matches the probability you need:

* **85–92% win** → wide condor (`±20/±25` to `±35/±40`, flat top 5).  Debit ~3, payoff 5,
  ~1.5x.  This is the highest-probability positive-EV structure in the archive.
* **65–76% win** → W=20…W=30 butterfly.  Debit 7–13, payoff 20–30, ~2x.
* **25–45% win** → W=5…W=10 butterfly.  Debit 0.6–2, payoff 5–10, ~4–9x.

> **Read the 90% rows carefully.**  A 92–98% win rate with a 1.5x payoff is a *short-tail*
> trade: you collect a small premium almost every time and lose the whole debit when the close
> leaves the plateau.  In 127 sessions that tail is only 3–10 observations, so the true loss
> frequency is uncertain and probably understated.  Size these as if the loss probability were
> 10–15%, not 3%.

---

### 5. The single-shot answer: the Pareto frontier at 14:00

Everything above collapses into one table.  Buy at `0.7 × fair`, sort by win rate, and keep the
best payoff at each probability level:

| structure | debit (0.7F) | P(win) | CI lo | CI hi | max payoff | max return | EV % |
|---|---|---|---|---|---|---|---|
| condor 40/45 M=5 | 3.25 | 0.93 | 0.87 | 0.96 | 5 | 0.54 | 0.43 |
| condor 35/40 M=5 | 3.24 | 0.92 | 0.86 | 0.96 | 5 | 0.54 | 0.43 |
| condor 20/30 M=10 | 6.15 | 0.89 | 0.82 | 0.93 | 10 | 0.63 | 0.43 |
| condor 20/25 M=5 | 3.02 | 0.86 | 0.79 | 0.91 | 5 | 0.65 | 0.43 |
| butterfly W=30 | 13.10 | 0.76 | 0.67 | 0.82 | 30 | 1.29 | 0.43 |
| butterfly W=25 | 9.98 | 0.69 | 0.61 | 0.77 | 25 | 1.51 | 0.43 |
| butterfly W=20 | 6.95 | 0.65 | 0.57 | 0.73 | 20 | 1.88 | 0.43 |
| butterfly W=15 | 4.29 | 0.56 | 0.47 | 0.64 | 15 | 2.50 | 0.43 |
| butterfly W=10 | 2.09 | 0.44 | 0.36 | 0.53 | 10 | 3.79 | 0.43 |
| butterfly W=5 | 0.61 | 0.28 | 0.21 | 0.36 | 5 | 7.20 | 0.43 |

This is the whole menu, and it is the answer to "what is the best probability I can get":

* **92% win → +54% return** (condor ±35/±40, flat top 5).  You risk 3.24 to make 5.
* **76% win → +129% return** (W=30 butterfly).  You risk 13.1 to make 30.
* **65% win → +188% return** (W=20 butterfly).
* **28% win → +720% return** (W=5 butterfly).  The 0.35 / 13x ticket class.

Every row has the **same +43% expected value** — because they are all bought at the same 30%
discount.  That is the law again: the discount sets the EV, the structure only sets the
win-rate/multiple mix.  **There is no structure that gives you 90% win *and* a 5x payoff.**
Above ~80% win the payoff is capped near 1.5–2x.

If you need an 80%+ *positive-EV* trade, the only realistic candidate in the archive is the
**W=30 butterfly bought at ~0.59F** (11.1 points vs 18.7 fair) or a **wide condor at 0.7F**.
Narrow butterflies (W≤15) cannot reach 80% at any positive debit: they settle at zero more
than 20% of the time by construction.

The same frontier at **15:00** (fair values are larger because less time is left, so the win
rates at a given structure improve):

| structure | debit (0.7F) | P(win) | CI lo | CI hi | max payoff | max return | EV % |
|---|---|---|---|---|---|---|---|
| condor 45/50 M=5 | 3.42 | 0.98 | 0.93 | 0.99 | 5 | 0.46 | 0.43 |
| condor 35/40 M=5 | 3.38 | 0.97 | 0.92 | 0.99 | 5 | 0.48 | 0.43 |
| condor 25/30 M=5 | 3.29 | 0.94 | 0.88 | 0.97 | 5 | 0.52 | 0.43 |
| condor 20/30 M=10 | 6.50 | 0.92 | 0.86 | 0.96 | 10 | 0.54 | 0.43 |
| condor 20/25 M=5 | 3.21 | 0.91 | 0.85 | 0.95 | 5 | 0.56 | 0.43 |
| condor 15/20 M=5 | 3.03 | 0.87 | 0.80 | 0.91 | 5 | 0.65 | 0.43 |
| butterfly W=30 | 14.29 | 0.84 | 0.77 | 0.90 | 30 | 1.10 | 0.43 |
| butterfly W=25 | 11.00 | 0.80 | 0.72 | 0.86 | 25 | 1.27 | 0.43 |
| butterfly W=20 | 7.79 | 0.75 | 0.67 | 0.82 | 20 | 1.57 | 0.43 |
| butterfly W=15 | 4.76 | 0.65 | 0.57 | 0.73 | 15 | 2.15 | 0.43 |
| butterfly W=10 | 2.14 | 0.52 | 0.43 | 0.60 | 10 | 3.66 | 0.43 |
| butterfly W=5 | 0.49 | 0.24 | 0.17 | 0.32 | 5 | 9.27 | 0.43 |

### 6. When is a quote genuinely cheap? Conditional fair value

`F` is not constant.  At 14:00, multipliers relative to the average W=10 butterfly:

| filter | group | n | fair debit (W=10) | x baseline |
|---|---|---|---|---|
| range regime | narrow | 43 | 4.08 | 1.37 |
| range regime | normal | 42 | 2.61 | 0.88 |
| range regime | wide | 42 | 2.23 | 0.75 |
| IB state | above | 40 | 4.07 | 1.37 |
| IB state | below | 31 | 1.84 | 0.62 |
| IB state | inside | 56 | 2.83 | 0.95 |

Gamma regime (54 sessions with a 14:00 snapshot):

| net gamma | n | mean abs(close - 14:00) | sd |
|---|---|---|---|
| negative | 29 | 13.98 | 13.53 |
| positive | 25 | 8.87 | 11.28 |

Positive net gamma → the remaining move is about a third smaller (8.9 vs 14.0 points), so
**fair values are lower on positive-gamma days**: a quote that looks cheap is probably not.
On negative-gamma days the tails are fatter, so off-center tickets are worth more.  This is
the one honest "signal-processing" improvement: condition the *width* of the close
distribution on realized range and gamma, not the *center*.

*What did not work:* ARIMA/Kalman/analog/ML point forecasts all lose to "current price" (E09,
E10); offsets toward the trend direction (IB state, intraday range position) do not survive
sample splits; VWAP/POC/IB-mid centers are all worse than the nearest 5 strike (E18).  With
127 sessions the binding constraint is sample size, not model class, so there is no
quantum-style shortcut.

---

### 6b. What about "signal processing" or "quantum" methods?

Every claimed signal was tested for information about the *remaining* move (`close - price`).
Correlation with the **absolute** move is what would improve the fair value; correlation with
the **signed** move is what would improve the centre:

| cutoff | causal signal | corr with abs move | corr with signed move |
|---|---|---|---|
| 13:00 | realized vol so far / ATR | 0.42 | 0.18 |
| 13:00 | range so far / ATR | 0.35 | 0.13 |
| 13:00 | range so far (points) | 0.36 | 0.13 |
| 13:00 | price position in range | -0.23 | -0.00 |
| 14:00 | realized vol so far / ATR | 0.32 | 0.04 |
| 14:00 | range so far / ATR | 0.26 | 0.04 |
| 14:00 | range so far (points) | 0.27 | 0.04 |
| 14:00 | price position in range | -0.20 | -0.02 |
| 15:00 | realized vol so far / ATR | 0.42 | -0.12 |
| 15:00 | range so far / ATR | 0.39 | -0.19 |
| 15:00 | range so far (points) | 0.40 | -0.20 |
| 15:00 | price position in range | -0.11 | -0.08 |

* **Realized vol / range so far** carries real information about the *width* (r ≈ 0.35–0.42).
  That is why the fair-value multipliers by range regime work, and it is the only robust
  improvement available.  It says nothing about direction.
* **Position in the day's range** and **gamma** carry weak information about width; the sign is
  not stable enough to move the centre.
* **Directional** signals are essentially absent: every ARIMA / Kalman / analog / ridge /
  random-forest / gradient-boosting point forecast loses to "current price" out of sample
  (E09, E10), and no signed correlation above is larger than noise.

So the honest architecture is: **centre = current price; width = f(realized range, gamma);
edge = quote vs fair value.**  There is no quantum or spectral trick that creates information
that is not in 127 sessions of 5-minute bars — the binding constraint is sample size, not
model class.  A more useful investment of effort is a *better volatility forecast* (e.g.
intraday realized variance extrapolated to 16:00), because that is the one term that genuinely
moves `F`.

---

### 7. The single-shot procedure

**At 14:00 ET (13:00 CT):**

1. Read the last completed 5m close `P` (the 13:55 bar if your feed is start-stamped).
2. Compute today's range/ATR and the 60-min IB state; apply the conditional multiplier.
3. Build the fair-value table for `K = P` and offsets ±5…±30, wings 5–30, and condors at
   `±15/±20`, `±20/±25`, `±30/±35`.
4. Get the broker quote for each.  Keep only structures with **quote ≤ 0.7 × fair**.
5. Among those, choose by objective:
   * **max probability** → widest condor;
   * **balance** → W=20 butterfly;
   * **max multiple** → W=5 butterfly 10–15 points off center (accept 15–20% win rate).
6. Hold to expiration.  Max loss is the debit; there is no stop.

**The one number that decides everything is `quote / fair`.**  Above ~0.9 there is no trade;
0.7 is a good fill; 0.5 is exceptional.  If the market prices everything at fair, the correct
action is to trade nothing.

---

### 8. Honest limits

* The archive has **no option prices**.  `F` is a *historical* fair value; the market prices
  a *risk-neutral* value with a volatility risk premium and a put skew that usually makes
  wings **rich**, not cheap.  A quote below `F` is therefore a real anomaly — verify it is a
  live, tradeable quote and not a stale or wide market, and confirm the fill.
* 127 sessions, one regime.  Win rates near 90% carry ±5–8% confidence bands, and the
  November sample alone had much lower fair values than the full sample.
* A 0.35 debit that pays 4.65 has ~14–18% win probability.  Judging the method on one winner
  is the classic small-sample trap: at a 36% discount the EV is positive, but you should
  expect roughly 5–6 losers per winner.
* This is research, not investment advice.

**Verdict.**  Cheap and high-probability are mutually exclusive at a fair price; the exact law
is `P(win) × multiple = F / D`.  Buy the structure whose **quote is furthest below its
historical fair value**, then pick the point on the curve you can tolerate: wide condor for
~85–92% win and ~1.5x, W=20 butterfly for ~65% and ~2x, narrow off-center butterfly for
~15–25% and ~5–13x.

