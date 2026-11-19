# E18 — Long butterflies: center, fair debit, probability of profit

**Question.** The goal is a **long butterfly** held to expiration: buy a small debit,
get paid if SPX closes near the center strike.  Where exactly should the center be, what is
the butterfly worth, and what debit is too expensive?

**Payoff.**  For strikes `K−W, K, K+W`, where **W is the distance from the center to each
wing** (adjacent strikes are W apart; total span is 2W):

`payoff = max(0, W − |close − K|)`

Max loss = debit `D`; max payoff = `W − D` at close = `K`.  The **fair debit** is
`F = E[payoff]`.  Buy only if `D < F`.  Because these are European cash-settled SPX options,
**the path does not matter for a hold-to-expiration butterfly — only the official close**.
That is why this is the cleanest use of the close distribution in the archive.

*Terminology:* `W=20` here means strikes `K−20 / K / K+20` (a 40-point total span); what a
broker may call a “20-wide” butterfly is often `K−10 / K / K+10`, i.e. `W=10` in this table.
A long butterfly is a **debit** trade; it does not receive a credit.  What the
user calls “credit on settlement” is the expiration payoff `W − D` at the pin.  One SPX point
is **$100 per contract**, so a 2-point debit costs $200 and an 18-point payoff is $1,800.

---

### 1. The exact center: nearest 5-point strike to the current price

At 14:00 ET, W=20, compare candidates by fair debit:

| center candidate | n | fair debit | median payoff | P(any payoff) | P(payoff > 5) |
|---|---|---|---|---|---|
| P5 (nearest 5) | 127 | 10.07 | 11.36 | 0.83 | 0.68 |
| P10 (nearest 10) | 127 | 9.88 | 10.88 | 0.82 | 0.70 |
| one strike below | 127 | 9.68 | 10.30 | 0.81 | 0.72 |
| one strike above | 127 | 9.21 | 9.64 | 0.75 | 0.66 |
| P25 (nearest 25) | 127 | 8.71 | 8.86 | 0.77 | 0.64 |
| POC rounded | 127 | 7.39 | 6.98 | 0.64 | 0.54 |
| VWAP rounded | 127 | 7.35 | 6.03 | 0.67 | 0.54 |
| IB midpoint | 127 | 5.17 | 0.00 | 0.49 | 0.40 |
| prior close | 127 | 2.57 | 0.00 | 0.27 | 0.17 |

**The nearest 5-point strike wins.**  Rounding to 10 is essentially tied (often the same
strike); 25 is worse; VWAP/POC/IB/prior-close are clearly worse.  Offsets of ±5 are also
worse (13:00 fair 8.25/7.87 vs 8.54; 14:00 9.68/9.21 vs 10.07; 15:00 10.94/10.00 vs 11.02).
There is no systematic “fade” or “extrapolate” adjustment.

**Exact rule:** at the cutoff, take the last completed 5m close `P`; set
`K = floor(P/5 + 0.5) × 5`.  If `P` is exactly halfway between two strikes, choose the lower
strike (ties are rare; the choice is immaterial on average).

---

### 2. What the butterfly is worth: fair debit by width and cutoff

| cutoff | wing W | n | fair debit | CI lo | CI hi | median payoff | P(any payoff) | train fair | test fair | max debit for 80% win | P(profit at fair) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13:00 | 10 | 127 | 2.51 | 1.93 | 3.09 | 0.00 | 0.45 | 2.08 | 3.07 | 0.00 | 0.38 |
| 13:00 | 15 | 127 | 5.26 | 4.35 | 6.18 | 3.93 | 0.60 | 4.56 | 6.17 | 0.00 | 0.45 |
| 13:00 | 20 | 127 | 8.54 | 7.30 | 9.79 | 8.93 | 0.69 | 7.58 | 9.79 | 0.00 | 0.54 |
| 13:00 | 30 | 127 | 16.29 | 14.53 | 18.05 | 18.93 | 0.83 | 14.93 | 18.07 | 3.68 | 0.60 |
| 14:00 | 10 | 127 | 3.09 | 2.51 | 3.73 | 1.36 | 0.55 | 2.99 | 3.22 | 0.00 | 0.43 |
| 14:00 | 15 | 127 | 6.24 | 5.32 | 7.22 | 6.36 | 0.68 | 6.18 | 6.33 | 0.00 | 0.50 |
| 14:00 | 20 | 127 | 10.07 | 8.91 | 11.28 | 11.36 | 0.83 | 10.06 | 10.08 | 1.40 | 0.54 |
| 14:00 | 30 | 127 | 18.87 | 17.32 | 20.44 | 21.36 | 0.90 | 18.76 | 19.01 | 11.40 | 0.61 |
| 15:00 | 10 | 127 | 3.05 | 2.50 | 3.63 | 2.37 | 0.61 | 2.94 | 3.20 | 0.00 | 0.43 |
| 15:00 | 15 | 127 | 6.75 | 5.91 | 7.59 | 7.37 | 0.80 | 6.61 | 6.92 | 0.64 | 0.52 |
| 15:00 | 20 | 127 | 11.02 | 9.98 | 12.04 | 12.37 | 0.89 | 10.90 | 11.17 | 5.64 | 0.57 |
| 15:00 | 30 | 127 | 20.26 | 18.92 | 21.54 | 22.37 | 0.94 | 20.42 | 20.05 | 15.64 | 0.61 |

At 14:00, a ±20 butterfly centered at the nearest 5 strike is worth about **10.1 points**
(95% CI 8.9–11.3), i.e. roughly **$1,010 per contract** (SPX multiplier $100).  The ±10
version is worth about 3.1 ($310); the ±30 about 18.9 ($1,890).  The rule is
stable out of sample: train 10.06 / test 10.08 at 14:00.  The 13:00 version is less stable
(train 7.58 / test 9.79), which is another reason to prefer 14:00.  A 2-point debit is $200
with an 18-point ($1,800) max payoff; if a broker quotes $200 for this butterfly, the market
is implying a much lower pin distribution than the archive — check liquidity, skew and
whether the quote is real before treating it as an edge.

---

### 3. Probability of profit at a given debit

For a ±20 butterfly at the nearest strike, “profit” means `payoff > D`, i.e. the close is
within `20 − D` points of the center.

| cutoff | debit D | n | P(profit) | CI lo | CI hi | EV (F−D) | max payoff | ROI at max | expected ROI |
|---|---|---|---|---|---|---|---|---|---|
| 13:00 | 1 | 127 | 0.68 | 0.59 | 0.75 | 7.54 | 19 | 19.00 | 7.54 |
| 13:00 | 2 | 127 | 0.66 | 0.58 | 0.74 | 6.54 | 18 | 9.00 | 3.27 |
| 13:00 | 3 | 127 | 0.66 | 0.58 | 0.74 | 5.54 | 17 | 5.67 | 1.85 |
| 13:00 | 5 | 127 | 0.60 | 0.51 | 0.68 | 3.54 | 15 | 3.00 | 0.71 |
| 13:00 | 8 | 127 | 0.56 | 0.47 | 0.64 | 0.54 | 12 | 1.50 | 0.07 |
| 13:00 | 10 | 127 | 0.45 | 0.37 | 0.54 | -1.46 | 10 | 1.00 | -0.15 |
| 14:00 | 1 | 127 | 0.81 | 0.73 | 0.87 | 9.07 | 19 | 19.00 | 9.07 |
| 14:00 | 2 | 127 | 0.79 | 0.71 | 0.85 | 8.07 | 18 | 9.00 | 4.04 |
| 14:00 | 3 | 127 | 0.76 | 0.68 | 0.83 | 7.07 | 17 | 5.67 | 2.36 |
| 14:00 | 5 | 127 | 0.68 | 0.59 | 0.75 | 5.07 | 15 | 3.00 | 1.01 |
| 14:00 | 8 | 127 | 0.61 | 0.53 | 0.69 | 2.07 | 12 | 1.50 | 0.26 |
| 14:00 | 10 | 127 | 0.55 | 0.46 | 0.63 | 0.07 | 10 | 1.00 | 0.01 |
| 15:00 | 1 | 127 | 0.88 | 0.81 | 0.93 | 10.02 | 19 | 19.00 | 10.02 |
| 15:00 | 2 | 127 | 0.87 | 0.80 | 0.91 | 9.02 | 18 | 9.00 | 4.51 |
| 15:00 | 3 | 127 | 0.85 | 0.78 | 0.90 | 8.02 | 17 | 5.67 | 2.67 |
| 15:00 | 5 | 127 | 0.80 | 0.73 | 0.86 | 6.02 | 15 | 3.00 | 1.20 |
| 15:00 | 8 | 127 | 0.74 | 0.66 | 0.81 | 3.02 | 12 | 1.50 | 0.38 |
| 15:00 | 10 | 127 | 0.61 | 0.53 | 0.69 | 1.02 | 10 | 1.00 | 0.10 |

Read this as a menu: a **2-point debit** at 14:00 has a **78.7%** historical chance of
profiting, +8.1 points expected value, max payoff 18, and 9× return if pinned.  A **5-point
debit** still has a 67.7% chance and +5.1 EV.  A **10-point debit** is roughly fair
(55.1%, EV ≈ 0).  If your broker quotes 2 points for this butterfly, the historical edge is
large; if it quotes 10, there is no edge.  That is the whole decision.

**How close does it have to close?**  At 14:00, around the center strike:

| cutoff | band around center | n | P(close inside) | CI lo | CI hi |
|---|---|---|---|---|---|
| 14:00 | 0.50 | 127 | 0.02 | 0.01 | 0.07 |
| 14:00 | 1.00 | 127 | 0.08 | 0.04 | 0.14 |
| 14:00 | 2.50 | 127 | 0.18 | 0.12 | 0.26 |
| 14:00 | 5.00 | 127 | 0.32 | 0.25 | 0.41 |
| 14:00 | 7.50 | 127 | 0.46 | 0.37 | 0.54 |
| 14:00 | 10.00 | 127 | 0.55 | 0.46 | 0.63 |
| 14:00 | 15.00 | 127 | 0.68 | 0.59 | 0.75 |
| 14:00 | 20.00 | 127 | 0.83 | 0.75 | 0.88 |

A 20-wide butterfly does **not** need an exact pin: it profits anywhere within ±18 of the
center for a 2-point debit.  The probability of closing within 5 points is 32.3%; within 10
is 55.1%; within 20 is 82.7%.  The “exact price” is much less important than the **band**.

**The honest 80% constraint.**  To have an 80% historical win rate, the debit must be below
the 20th percentile of the payoff distribution.  For W=20 that is **0 points at 13:00**
(the any-payoff rate is only 69%), **1.4 points at 14:00**, and **5.6 points at 15:00**.
For W=10 the any-payoff rate is 45–61%, so an 80% win rate is impossible at any positive
debit.  This is the real trade-off: **wider wings and a later cutoff buy you the 80% win
rate; a 10-wide “cheap” butterfly does not.**

**A menu by objective (14:00, nearest 5 strike, historical):**

| objective | structure | debit | P(profit) | max payoff | EV |
|---|---|---:|---:|---:|---:|
| 80% win rate | W=20 | 1.4 | 80% | 18.6 | +8.7 |
| balanced | W=20 | 5 | 68% | 15 | +5.1 |
| cheap lottery | W=10 | 1 | 51% | 9 | +2.1 |

The 80% row requires a deep discount to fair value (F=10.1).  The cheap W=10 lottery is
easier to find but is a coin flip, not an 80% trade.

**And if you pay fair value, your win rate is not 80%.**  At the fair debit, the historical
win rate is only **53.5% at 13:00, 54.3% at 14:00 and 56.7% at 15:00** for W=20.  The 80%+
number is what you get when the debit is *below* the 80%-win threshold, not when you pay the
fair value.  That is the entire edge: buy the tent for less than it is worth, not because the
pin probability is high.

---

### 4. When to demand a cheaper debit: volatility and IB state

At 14:00, W=20, fair debit by regime:

| filter | group | n | fair debit | P(any payoff) |
|---|---|---|---|---|
| vol regime | narrow | 43 | 12.41 | 0.86 |
| vol regime | normal | 42 | 9.03 | 0.83 |
| vol regime | wide | 42 | 8.72 | 0.79 |
| IB state | above | 40 | 11.82 | 0.88 |
| IB state | below | 31 | 7.54 | 0.74 |
| IB state | inside | 56 | 10.22 | 0.84 |

A **wide-range day** has a fair debit of only ~8.7 points vs ~12.4 on a narrow day; a
**below-IB-low** day is ~7.5 vs ~11.8 above.  On those days the same butterfly is worth less,
so either pay less, use wider wings, or skip.  Do not pay the average 10.1 debit on a wide
trend day.

---

### 5. Exact playbook

1. **Time:** 14:00 ET (13:00 CT) is the sweet spot: fair debit is stable out of sample and
   the close distribution is tight enough.  15:00 is also usable if you can still get a
   fill; 13:00 is earlier but less stable.
2. **Center:** last completed 5m close → nearest 5-point strike.  Do not use VWAP/POC/IB
   midpoint/round 25/prior close as the center.
3. **Width:** default **W=20**.  Use W=10 only if the debit is very cheap and you want a
   wider percentage return; use W=30 on wide-range days if the debit is proportionally fair.
4. **Fair debit:** read `F` from the table (or compute it from the historical distribution).
   Buy only if `D < F`; demand a margin (e.g. `D ≤ 0.7F`) because the sample is small.
5. **Risk:** max loss is the debit.  There is no stop for a hold-to-expiration European
   butterfly; the path can touch the wings and still settle inside.  Size so the debit is
   money you can lose.
6. **Exit:** hold to expiration if the edge is the settlement distribution.  If you trade the
   mark before expiry, you are trading volatility/path, not this close distribution.

---

### 6. What would make this fail

* The option market may already charge near the fair debit (likely).  The 80%+ pin
  probability is not an edge unless the debit is below the historical fair value.
* The sample is 127 sessions in one regime.  November’s fair debit at 13:00/14:00 was only
  3.7/5.0 vs the full-sample 8.5/10.1, so **regime matters**.
* SPX options are European and cash-settled, which is ideal for this trade, but fills,
  spreads, fees and pin risk at the strike still matter.
* A long butterfly has a low probability of the *maximum* payoff; most of the EV comes from
  the broad profit tent, not from a perfect pin.

**Verdict.**  The exact center is the nearest 5-point strike to the current 5m close.  The
fair debit of a ±20 butterfly is ~10 points at 14:00; buy only below that, preferably with a
margin.  The 80%+ number is the probability of being inside the tent, not a guarantee of the
center.

