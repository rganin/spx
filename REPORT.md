# SPX closing-price research — what actually predicts the 16:00 print?

**Dataset:** 127 sessions, 2026-05-19 → 2026-11-17, 5-minute bars; 65 sessions with
1-minute bars and a 16:00 official print; 0DTE GEX snapshots for ~57 sessions.
Target: official daily close from `features/daily.csv`.  All features are causal at the
cutoff; daily ATR/VIX are lagged one session.  *CT = ET − 1.*

**Scope.** 19 experiment families and **more than 500 scored variants**: 72 five-minute
cutoffs, 24 candidate levels, 11 signals, 9 volatility scales, 7 point models, 16 analog
configurations, 11 GEX anchors, three opening-range definitions, and the full 1-minute
last-10-minutes grid.  Every result is in a per-experiment `results.csv`; the master table
below is the short list.

---

## The answer in one page

1. **The close is not knowable exactly at 12:00–13:00 CT.**  At **13:00 ET (12:00 CT)** the
   median error of “close = current price” is **10.8 points**, the MAE is
   **17.4**, only **47%** of closes are within ±10, and
   **69%** are within ±20.  At **14:00 ET (13:00 CT)** it is
   **54% / 82%.**
2. **A perfect-looking call is rare.**  At 13:00, only **1.6%** of closes are within 0.5
   points of the current price, **4.7%** within 1 point, and **26.8%** within 5.  The
   2026-11-17 7340 call (close 7340.53, price 7333.99 at 13:00) was a good day, not a
   repeatable law.
3. **No point forecast beats the current price.**  VWAP, POC, midpoint, opening range, prior
   day, round strikes, GEX peak, ridge/lasso/RF/GBM/kNN and chart analogs all lose out of
   sample at 13:00.  The best ML model is **14.3 MAE vs 13.8** for naive
   (skill -3.9%).
4. **The distribution is predictable.**  A volatility-scaled Student-t cone covers the close
   **88%** of the time at 13:00 and **78%** at 15:00 for a nominal
   80% band.  The 80% half-width falls from about **26 points at
   13:00** to **15 at 15:00**.
5. **Opening-range persistence is the one strong directional fact.**  At 13:00, if price is
   above the 60-minute IB high, the close is above it **72%** of
   the time; if below the IB low, it is below **82%**.
6. **The last 10 minutes are noise, not a magnet.**  There is no reliable “spike up from the
   lows” (**62%** of bottom-quintile days close up).  The measurable effect is
   the opposite and asymmetric: late highs fade (**79%** of top-quintile days
   close down, mean −5.1 pts), concentrated on up days and likely regime-dependent.
7. **Gaps do not reliably fill** (up **53%**, down **39%**), and **GEX peak strikes do not
   beat spot** (within ±5: **6%** vs **29%**).
8. **A cheap structure's win rate is fixed by arithmetic, not by the chart.**  For any
   butterfly or condor, `P(win) × average winner multiple = fair / debit`.  A fairly-priced
   0.35 ticket that pays 13x wins **~14%** of the time; to get **80–92%** you must buy a wide
   condor or a W=30 butterfly, and the payoff is then only **1.5–2.3x**.  The edge is buying
   **below fair**, never the pin probability by itself (E19).

> Your gut is reading the *shape of the distribution* correctly — by 13:00 CT the close is
> usually in a ±20–30 point neighborhood of the current price.  It is not reading an exact
> level.  The system below makes that neighborhood explicit and calibrated.

---

## Master results table

`hit rate` is the event named in the rule; `OOS skill` is 1 − MAE_model/MAE_naive on
held-out data.  CIs are Wilson 95% for hit rates.

| exp | experiment | pattern type | rule / event | n | hit rate | 95% CI | baseline | verdict |
|---|---|---|---|---|---|---|---|---|
| E01 | information clock 13:00 | time-of-day decay | P(|close − price at 13:00| ≤ 20) | 127 | 69.3% | 61–77% | coin flip | Accepted |
| E01 | information clock 14:00 | time-of-day decay | P(|close − price at 14:00| ≤ 20) | 127 | 81.9% | 74–88% | 13:00 rate | Accepted |
| E01 | information clock 15:00 | time-of-day decay | P(|close − price at 15:00| ≤ 10) | 127 | 63.8% | 55–72% | 13:00 rate | Accepted |
| E01 | information clock 15:50 | time-of-day decay | P(|close − price at 15:50| ≤ 10) | 127 | 76.4% | 68–83% | 13:00 rate | Accepted |
| E02 | recent VWAP at 13:00 | level magnet | P(|close − recent VWAP| ≤ 10) | 127 | 46.5% | 38–55% | current price 47.2% | Rejected (worse than price) |
| E02 | session POC at 13:00 | level magnet | P(|close − session POC| ≤ 10) | 127 | 33.9% | 26–42% | current price 47.2% | Rejected (worse than price) |
| E02 | day midpoint at 13:00 | level magnet | P(|close − day midpoint| ≤ 10) | 127 | 35.4% | 28–44% | current price 47.2% | Rejected (worse than price) |
| E03 | exact-call base rate | round strike / exactness | P(|close − 13:00 price| ≤ 5) | 127 | 26.8% | 20–35% | within ±20 = 69.3% | Rare; a 7340 call is a good day, not a law |
| E03 | close mod 5 | round-number pinning | KS test vs uniform (p=0.70) | 127 | p=0.70 | — | uniform | Rejected |
| E04 | best reversion/momentum rule | mean reversion vs momentum | dv30: close = price + b·signal | 55 | +1.2% | — | 0% (current price) | No economic edge |
| E05 | best day-type switch | trend vs range conditioning | V when efficiency ≤ 0.035 | 55 | -6.0% | — | 0% (current price) | Rejected (negative skill) |
| E09 | best point model (rf) | ML / regression point forecast | walk-forward, 24 causal features | 57 | -3.9% | — | MAE 13.79 | Rejected at 13:00 |
| E10 | best analog matcher | chart-shape analog | path + context, k=40 | 67 | -1.5% | — | MAE 13.67 | Rejected |
| E06 | fade the late high | last-10-minute extreme | short when 15:50 price is in top 20% of day range | 28 | 78.6% | 60–90% | coin flip 50% | Accepted, regime-dependent |
| E06 | buy the late low | last-10-minute extreme | long when 15:50 price is in bottom 20% of day range | 26 | 61.5% | 43–78% | coin flip 50% | Rejected (no bounce) |
| E07 | fade the last-30m high | last-hour extreme | short at 15:30 when price is in top 20% of range | 29 | 75.9% | 58–88% | coin flip 50% | Weak / unstable |
| E14 | 80% cone at 13:00 | volatility cone | P(close inside 80% Student-t cone) | 67 | 88.1% | 78–94% | nominal 80% | Accepted (conservative) |
| E14 | 80% cone at 15:00 | volatility cone | P(close inside 80% Student-t cone) | 67 | 77.6% | 66–86% | nominal 80% | Accepted (approx.) |
| E14 | 80% cone at 15:30 | volatility cone | P(close inside 80% Student-t cone) | 67 | 70.1% | 58–80% | nominal 80% | Weak / under-covers |
| E08 | 90% cone at 13:00 | volatility cone | P(close inside 90% Student-t cone) | 67 | 91.0% | 82–96% | nominal 90% | Accepted (conservative) |
| E14 | band probability at 13:00 | probability calibration | predicted vs realised P(|close−price|≤10) | 67 | 55.2% | 43–67% | mean predicted 46% | Approximate / slightly under-confident |
| E11 | peak-gamma strike | 0DTE gamma pinning | P(|close − peak-gamma strike| ≤ 5) | 34 | 5.9% | 2–19% | spot 29.4% | Rejected |
| E11 | spot | 0DTE gamma pinning | P(|close − spot| ≤ 5) | 34 | 29.4% | 17–46% | — | Benchmark |
| E12 | IB state above | opening-range persistence | P(close above the 60m IB | state at 13:00) | 39 | 71.8% | 56–83% | base rate 28.3%/29.9% | Accepted |
| E12 | IB state below | opening-range persistence | P(close below the 60m IB | state at 13:00) | 28 | 82.1% | 64–92% | base rate 28.3%/29.9% | Accepted |
| E13 | gap up fills | gap fill | P(touch prior close at any time) | 73 | 53.4% | 42–64% | coin flip 50% | Rejected as a law |
| E13 | gap down fills | gap fill | P(touch prior close at any time) | 54 | 38.9% | 27–52% | coin flip 50% | Rejected as a law |
| E16 | range completion at 13:00 | spike timing / range | median % of full-day range already printed | 127 | 96.1% | — | 58.7% at 10:30 | Descriptive support |
| E16 | morning spike timing | spike timing / range | share of first >95th-pct 5m move in 09:30–10:30 | 127 | 85.0% | — | uniform 1/6 | Spikes are a morning phenomenon |
| E17 | close vs path probability | applied probability | P(close inside ±20) = 82%, P(never touch) = 57% | 127 | 81.9% | 74–88% | never touch 57% | Use close probability only for expiry structures |
| E17 | IB event is not a trade | applied probability | above 60m IB high at 13:00: P(close above) vs P(13:00→close up) | 39 | 48.7% | — | event probability 71.8% | Classifier, not entry |
| E18 | long butterfly fair debit | butterfly / long premium | ±20-wing butterfly at nearest 5 strike, 14:00 | 127 | 10.1 pts | 8.9–11.3 | P(any payoff) 83% | 10.1 pts fair debit |
| E18 | long butterfly at 2-pt debit | butterfly / long premium | P(payoff > 2) for ±20-wing at 14:00 | 127 | 78.7% | 71–85% | EV +8.1 pts | 79% profit probability |
| E19 | W=20 butterfly at 0.7F | butterfly / condor frontier | P(win) buying at 0.7 x fair, butterfly W=20 | 127 | 65.4% | 57–73% | debit 6.95, max return 188% | 65% win, 188% max return |
| E19 | W=5 butterfly at 0.7F | butterfly / condor frontier | P(win) buying at 0.7 x fair, butterfly W=5 | 127 | 27.6% | 21–36% | debit 0.61, max return 720% | 28% win, 720% max return |
| E19 | ±35/±40 condor at 0.7F | butterfly / condor frontier | P(win) buying at 0.7 x fair, condor 35/40 M=5 | 127 | 92.1% | 86–96% | debit 3.24, max return 54% | 92% win, 54% max return |
| E15 | multiple-testing audit | robustness | BH correction across headline claims | 17 | 29.4% | — | 17 claims | 5/17 survive 5% BH |

---

## What works, what doesn't

### Accepted (with caveats)

| Finding | Evidence | Why it matters |
|---|---|---|
| **Information clock** | at 13:00 ±20 = 69%; at 14:00 = 82%; at 15:00 ±10 = 64%; at 15:50 ±10 = 76% | the cone narrows broadly with time; this is the backbone of the system |
| **Volatility cone** | 80% coverage 88% at 13:00, 78% at 15:00; 90% coverage 91% | forecast the distribution, not the point |
| **Opening-range persistence** | above IB high → 72% close above; below IB low → 82% close below; stable in both halves | the best “area on the chart” signal |
| **Late-high fade** | top 20% of range at 15:50: 79% close down, mean −5.1 pts (n=28) | real in this sample, but asymmetric and regime-dependent |
| **Morning range completion** | median **96%** of the full-day range is printed by 13:00; 71% of highs and 70% of lows are already set | the 13:00 chart contains the day's shape, not its close |
| **Long-butterfly fair debit** | ±20 at nearest 5 strike: **10.1 pts** at 14:00; 2-pt debit → 79% profit probability | the practical bridge from probabilities to a butterfly trade |

### Rejected

| Hypothesis | Result |
|---|---|
| “The close is determined at 12:00–13:00 CT” | ±10 only 47% / ±20 69% at 13:00 ET; a ±20 call is respectable, a ±5 call is not |
| VWAP / POC / midpoint is a magnet | recent VWAP is close (+0.07 pts MAE), but session POC and midpoint are +6 to +7 points worse; BH q ≈ 1 |
| Round strikes / 7340 butterfly | close mod 5 is uniform (KS p=0.70); exact 0.5-pt calls 1.6% |
| GEX peak / max pain / max OI pin | GEX peak within ±5 6% vs spot 29%; max pain 8+ points worse |
| Last-10-minute spike from lows | bottom quintile up only 62%; no reversion to 13:00 price/VWAP/POC |
| ML / regression / analog point forecasts | all negative or insignificant OOS at 13:00; best +2% at 14:00 with q≈0.9 |
| Gap fill law | up gaps 53%, down gaps 39%; bigger gaps fill *less* |
| Prior-day high/low as magnets | close inside prior range only 42% |

---

## Hypothesis scorecard (the user's claims)

| Claim | Verdict | Number |
|---|---|---|
| “Most days I can determine the close by 12:00–13:00 CT.” | **Partially true** | At 13:00 ET: ±20 **69%**, ±10 **47%**; at 14:00 ET: ±20 **82%**, ±10 **54%**.  Exact (±0.5) is 1.6%. |
| “Morning dip, then a last-10-minute spike to my predicted value.” | **Mostly false** | Bottom-quintile last-10m up rate **62%**; no reversion to 13:00/VWAP/POC.  The 2026-11-17 +15-pt last-10m move was large (~1.9σ), but not unprecedented. |
| “A butterfly at 7340 pinned the close.” | **One good day** | Close within ±0.5 of the 13:00 price: **1.6%**; within ±5: **26.8%**.  GEX peak within ±5: **6%**, spot **29%**. |
| “There is a certain period that tells precisely where it will close.” | **Yes, but late** | At 15:50, ±10 **76%**; at 15:00, ±10 **64%**.  At 13:00 the useful statement is a ±20–26-point cone, not a level. |
| “I see areas on the chart that act as magnets.” | **Only the opening range** | Above 60m IB high at 13:00 → **72%** close above; below → **82%** below.  VWAP/POC/prior-day/round strikes do not attract the close. |
| “I want a small debit and an 80%+ win on a butterfly.” | **Only at a deep discount** | For a ±20-wing butterfly, an 80% historical win rate requires debit **<1.4 pts at 14:00** or **<5.6 at 15:00**; at fair value (~10.1) the win rate is only **54%**; at 13:00 the any-payoff rate is 69%, so 80% is impossible. |
| “A 0.35 butterfly that pays 13x can win often.” | **No — 14%** | `P(win) x multiple = F/D`. A fairly-priced 0.35 ticket at 14:00 is a W=5 butterfly ~15 pts OTM: **14% win**, **7.7x** average winner. High probability and high multiple cannot coexist at fair value (E19). |

---

## Applying the 80%+ numbers

The important distinction is **what you are paid on**.  A high probability of the close being
inside a band is not the same as a high probability of the path never touching it, and neither
is the same as a profitable directional trade after entry price and costs.

| 80%+ finding | Probability | Correct use | Wrong use |
|---|---:|---|---|
| 14:00 ET, close within ±20 | **82%** | expiry-only butterfly / pin structure; choose strikes outside the band | short strangle with a stop: path never touches only **57%** |
| 15:00 ET, close within ±20 | **90%** | late pin / expiry structure; never-touch **76%** | assuming 90% means “will not move 20 points” |
| Above 60m IB high at 13:00 | **71.8%** close above IB | regime filter / butterfly center selection | buying at 13:00: mean move **-4.0 pts**, P(up) **49%** |
| Below 60m IB low at 13:00 | **82.1%** close below IB | regime filter / stay short-biased | shorting at 13:00: mean move **-4.2 pts**, P(up) **43%** |
| Top 20% of range at 15:50 | **79%** close down | small tactical fade, stop 10, target close | holding without a stop; bottom-quintile bounce has no edge |
| ±20 long butterfly at 14:00 | **83%** any payoff | buy only below fair debit **10.1 pts** | paying more than fair and calling it an 82% win rate |

**Why the IB event is not a trade.**  Above the IB high, the close is above the high 71.8% of
the time, but the price is already **14.7 points above** the high on average; the mean move
from 13:00 to the close is **−4.0 points** and the chance of finishing above the 13:00 price
is only **48.7%**.  The event is real; the edge is already in the price.

**Long-butterfly math.**  A butterfly is a tent, not a binary bet: its expiration value is
`max(0, W − |close − K|)`, so its fair value is `F = E[payoff]`, not `W·(1−p)`.  At 14:00 a
±20 butterfly centered at the nearest 5 strike is worth **10.1 points**
(95% CI 8.9–11.3); buy only below that, preferably with a margin.
At a **2-point debit**, the historical profit probability is **79%**
with EV **+8.1 points**; at 5 points it is **68%** and EV
**+5.1**.  The 82% is not an edge by itself; the edge is the gap between the quoted
debit and `F`.

**The late-high fade, honestly.**  Using the official close, the top 20% rule is
**22/28 = 79%** with mean **+5.1 points**, median +4.3, worst **−7.9**, profit factor 7.5.
With the 15:55 bar proxy it looks like 24/28 (86%) — a useful reminder that the last five
minutes decide whether the trade worked.  The effect was negative in May and had a −7.9 loser
in July; it is a small, regime-dependent tactical rule, not a law.

**The one-sentence application:** use **P(close inside)** for expiry structures, **P(never
touched)** for anything with a stop, and treat the IB probability as a **classifier** because
the entry price has already moved past the level.  The late-high fade is the only 80%-ish
tactical rule that survives costs, and only with a stop and small size.

---

## If your goal is a long butterfly: the exact decision card

**Your trade:** buy a long SPX butterfly, hold to expiration, profit if the official close is
near the center.  **W is the distance from center to each wing**: `W=20` means strikes
`K−20 / K / K+20` (40-point total span); a broker’s “20-wide” butterfly is often
`K−10 / K / K+10` (W=10 here).  For European cash-settled SPX options, **path doesn’t matter** — only the
close.  The correct decision variable is the **fair debit** `F = E[max(0, W − |close − K|)]`.

**Step 1 — Center.**  At 14:00 ET, take the last completed 5m close `P`; set
`K = floor(P/5 + 0.5) × 5`.  This nearest-5 strike is the best center in the archive: fair
debit **10.1** for W=20, vs 9.9 for nearest-10, 8.7 for nearest-25, 7.4 for VWAP, 5.2 for
IB midpoint, 2.6 for prior close.

**Step 2 — Fair debit.**  For `K−W, K, K+W`, W=20:

| cutoff ET (CT) | fair debit F | P(any payoff) | P(profit at D=2) | EV at D=2 | max payoff at D=2 | P(close within ±5) | ±10 | ±20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 13:00 (12:00) | **8.5** | 69% | 66% | +6.5 | 18 | 26% | 45% | 69% |
| **14:00 (13:00)** | **10.1** | **83%** | **79%** | **+8.1** | **18** | **32%** | **55%** | **83%** |
| 15:00 (14:00) | **11.0** | 89% | 87% | +9.0 | 18 | 30% | 61% | 89% |

**Step 3 — Buy only if the debit is below F.**  Demand a margin, e.g. `D ≤ 0.7F`, because the
sample is small.  At 14:00 that means paying **≤ ~7 points** for a ±20 butterfly with a fair
value of 10.1.  The honest 80% constraint: to have an **80% historical win rate** the debit
must be below the 20th percentile of payoff — **0 pts at 13:00, 1.4 pts at 14:00, 5.6 pts at
15:00** for W=20.  At a 2-point debit the 14:00 win rate is **79%** and EV +8.1; at fair value
(~10.1) it is only ~54%.  **Do not assume a 2-point quote exists** — the option market usually
prices near F.  The edge is the gap, not the hit rate.

**Step 4 — Width.**  Default W=20.  W=10 is cheaper (fair 3.1 at 14:00) but has a narrower
tent; W=30 is worth 18.9 but costs more and needs a bigger move tolerance.  Match width to the
debit you can lose and to the day’s range.

**Step 5 — Filters.**  At 14:00, a wide-range day has fair debit **8.7**
(vs 10.1 average), and a below-IB-low day **7.5** (vs 11.8 above).  On
those days demand a cheaper debit, use wider wings, or skip.  The average 10.1 is not the
right price on a wide trend day.

**Step 6 — No stop for a hold-to-expiration butterfly.**  The path can touch the wings and
still settle inside.  Max loss is the debit.  If you cannot hold to expiration, you are
trading the mark, which is a different (path/vol) trade from this analysis.

**Exactness reality:** at 14:00 the chance of closing within ±2.5 of the center strike is only
**18%**; within ±5 it is
**32%**, within ±10 **55%**, within ±20 **83%**.  The
20-wide butterfly is a **band** trade, not an exact-pin trade.  If you need a perfect pin to
profit, the probability is too low; the fair-debit calculation is what makes the trade
investable.

---

## If your goal is a *cheap* ticket: the probability you are actually buying

This is the part that decides the whole strategy.  For any structure with historical fair
value `F` bought for debit `D`:

`P(win) × (average winner multiple) = F / D`

At fair value the product is **1** and the edge is **zero**.  Structure choice does not create
edge — it only chooses where you sit on the curve.  Buying below fair is the *only* edge.

**The single-shot menu at 14:00 ET, buying at 0.7 × fair:**

| structure | debit | P(win) | 95% CI | max payoff | max return | EV |
|---|---:|---:|---|---:|---:|---:|
| condor ±35/±40 (flat top 5) | 3.24 | **92%** | 86–96% | 5 | +54% | +43% |
| condor ±20/±25 (flat top 5) | 3.02 | **86%** | 79–91% | 5 | +65% | +43% |
| butterfly W=30 | 13.10 | **76%** | 67–82% | 30 | +129% | +43% |
| butterfly W=20 | 6.95 | **65%** | 57–73% | 20 | +188% | +43% |
| butterfly W=10 | 2.09 | **44%** | 36–53% | 10 | +379% | +43% |
| butterfly W=5 | 0.61 | **28%** | 21–36% | 5 | +720% | +43% |

Every row has the **same expected value** because every row is bought at the same 30%
discount.  The row you pick is purely a probability/payoff preference:

* **90%+ win** → wide condor, ~1.5x max return.
* **~75% win** → W=30 butterfly, ~2.3x.
* **~65% win** → W=20 butterfly, ~2.9x.
* **~25% win** → W=5 butterfly, ~8x.  This is the “0.35 for 4.65” class.

**Your 2026-11-17 trade, audited.**  A fairly-priced 0.35 at 14:00 is a W=5 butterfly about 15
points from spot: **14%** win rate, 7.7x average
winner, 13x maximum.  Yours was worth ~0.55, so 0.35 was a real 36%
discount and the 4.65 payoff was the ~18% branch — a good trade, not a repeatable 80% trade.

**How visible is the close?**  At 14:00 the median absolute error is **9
points** and the 80% half-width is **19 points** (82% of closes
land within ±20).  By 15:00 that narrows to 8
points median / 14
points for 80%.  On narrow-range days it is roughly half that; on wide days roughly double.

**The procedure.**  At 14:00 ET take the last completed 5m close, center at the nearest 5
strike, price the candidate structures with `src/ticket.py`, and **trade only what quotes at
≤ 0.7 × fair**.  If nothing does, there is no trade — that is the discipline that turns a gut
feel into a positive-expectancy system.

---

## What to do tomorrow

* **At 13:00 ET (12:00 CT):** write down the current price, the 80% band (±≈26 points in
  this sample), and the IB state.  A useful call is “close = 7334 ± 26, 69% chance within
  ±20”, not “close = 7340.”
* **At 14:00 ET (13:00 CT):** the band is tighter (±≈19; ±20 hit rate 82%).  This is the
  best compromise between timing and precision.
* **At 15:00–15:30 ET:** the cone is ±≈15/±13; only now can a ±5–10 point call be taken
  seriously.
* **Direction:** use the 60-minute IB state at 13:00.  Above the IB high, the close is above
  it 72% of the time; below the IB low, 82% below.  Do not use VWAP/POC/round strikes.
* **Last 10 minutes:** do not expect a rescue.  If you are at 15:50 and the print is at the
  top 20% of the day’s range, history says it fades (79%, n=28), but that is a small,
  regime-dependent effect; if you are at the bottom, there is no reliable bounce.
* **If you trade butterflies/condors:** at 14:00 centre on the nearest 5 strike, price the
  candidate structures with `src/ticket.py`, and buy only what quotes at **≤ 0.7 × fair**.
  Choose the row by desired probability: wide condor ≈ 90% win / 1.5x, W=20 butterfly ≈ 65% /
  2x, W=5 off-centre ≈ 25% / 8x.  A cheap ticket that pays 10x cannot also win 80% of the time.
* **Keep a prediction log.**  Record timestamp, price, your point call, your interval, and
  the IB state.  After 20–30 days, compare your Brier score and interval coverage with the
  E14 system.  That is the only way to test whether your gut adds information beyond the
  cone.

---

## The system (E14)

At any cutoff:

1. **Point estimate = the current price.**  Not a model output.  This is the honest result of
   E02/E04/E09/E10.
2. **Cone = Student-t fit to `z = (close − price)/s`**, where
   `s = 0.25 · today's range + 0.75 · (5m realized vol × √bars remaining)`.
   The t-distribution is fit only on prior sessions (walk-forward).
3. **Probabilities** from the same t: P(|close−price| ≤ 5/10/20/30), P(inside the current
   range), and opening-range scenario probabilities from E12.

**Out-of-sample performance (67 sessions per cutoff):**

| cutoff ET (CT) | point | 80% half-width | 80% coverage | 90% coverage | P(±10) predicted → realised |
|---|---|---|---|---|---|
| 12:00 (11:00) | price | ±33 | 82% | 91% | 37% → 37% |
| **13:00 (12:00)** | price | **±26** | **88%** | **91%** | **46% → 55%** |
| 14:00 (13:00) | price | ±19 | 85% | 93% | 59% → 61% |
| 15:00 (14:00) | price | ±15 | 78% | 93% | 67% → 66% |
| 15:30 (14:30) | price | ±13 | 70% | 84% | 73% → 69% |

**How to read a call:** “At 13:00 ET the close will be 7334 ± 26 points (80%), with about a
46% chance of being within ±10 and a 73% chance of being within ±20.”  If price is above the
60-minute IB high, add “and it is likely to stay above the IB high” (72%); below the IB low,
“likely to stay below” (82%).

---

## The experiments

| # | folder | question | verdict |
|---|---|---|---|
| E01 | `experiments/E01_information_clock` | how fast does the close become knowable? | accepted: strong information clock |
| E02 | `experiments/E02_level_magnets` | do VWAP/POC/midpoint/prior levels attract the close? | rejected as point forecasts |
| E03 | `experiments/E03_round_numbers` | do round strikes pin the close? | rejected |
| E04 | `experiments/E04_reversion_momentum` | reversion or momentum? | no economic edge |
| E05 | `experiments/E05_day_type` | does trend/range classification help? | not for the center; helps width |
| E06 | `experiments/E06_last_10_minutes` | last-10-minute spike / fade? | no bounce; late-high fade survives |
| E07 | `experiments/E07_last_hour` | last-hour reversion / closing auction? | no reversion; auction is small |
| E08 | `experiments/E08_volatility_cone` | can the cone be calibrated? | accepted with caveats |
| E09 | `experiments/E09_point_models` | can ML beat the current price? | rejected |
| E10 | `experiments/E10_analog` | do chart analogs help? | rejected |
| E11 | `experiments/E11_gamma_pinning` | does 0DTE gamma pin the close? | rejected |
| E12 | `experiments/E12_opening_range` | does the opening range persist? | accepted |
| E13 | `experiments/E13_gaps` | do gaps fill? | rejected as a law |
| E14 | `experiments/E14_system` | build the deployable system | accepted |
| E15 | `experiments/E15_robustness` | what survives multiple testing? | 5/17 claims survive |
| E16 | `experiments/E16_spike_timing` | when do spikes happen; how much of the day is printed by 13:00? | 96% of range, but not the direction |
| E17 | `experiments/E17_applied` | which 80%+ probabilities are actually usable? | close vs touch vs trade; butterfly breakeven |
| E18 | `experiments/E18_butterfly` | long butterfly: exact center, fair debit, P(profit) | nearest 5 strike; fair debit ~10 pts at 14:00 |
| E19 | `experiments/E19_cheap_structures` | cheap butterflies/condors: the win-rate vs multiple frontier | `P(win) x multiple = F / D`; wide condor for 90% win |

Each folder contains `run.py`, `report.md`, `results*.csv` (and some raw session files).
Figures are in `output/figures/`.

---

## Figures

**The information clock** — error of “close = current price” through the session.

![E01 information clock](output/figures/E01_information_clock_error_clock.png)

**Cone calibration** — nominal vs realised coverage, and the PIT histogram at 13:00.

![E14 calibration](output/figures/E14_system_calibration.png)

**Opening-range persistence** — where the close lands given the 13:00 IB state.

![E12 IB persistence](output/figures/E12_opening_range_ib_persistence.png)

**2026-11-17** — the 13:00 cone contained the close; the 15:00 cone missed by 0.16 points.

![E14 example](output/figures/E14_system_example_1117.png)

**Long-butterfly fair debit** — ±20-wing butterfly at the nearest 5 strike; the band is the
bootstrap CI.

![E18 fair debit](output/figures/E18_butterfly_fair_debit.png)

**The win-rate / multiple frontier (E19)** — every structure sits on the same hyperbola; the
discount to fair value moves the whole curve up.

![E19 frontier](output/figures/E19_cheap_structures_frontier.png)

---

## Methodology and caveats

* **No look-ahead.**  A 5m bar stamped 13:00 covers 13:00–13:05; the code only uses bars whose
  *end* ≤ the cutoff.  Daily ATR/VIX are shifted one session.  The target is the official
  daily close, not the last 5m bar.
* **Chronological split.**  Most model experiments fit on May–Aug and test on Sep–Nov; the
  final system is walk-forward (each session predicted from prior sessions only).  The
  full-sample 13:00 MAE is 17.4 points (E01); the walk-forward E14 MAE is 13.7 because the
  held-out period was calmer at 13:00.  Both are correct for their samples; do not mix them.
* **Multiple testing.**  Hundreds of variants were tested.  E15 applies Benjamini-Hochberg:
  only 5 of 17 headline claims survive at 5%.  Treat the rest as exploratory.
* **Sample.**  Seven months of one regime (a 2026 decline from ~7800 to ~7340).  The
  late-day fade and the negative drift are likely regime-dependent.  Re-run after a bull
  period before trusting them.
* **Index data.**  SPX is an index, not a tradeable quote; no volume, no fills, no costs.
  GEX quotes are delayed ~15 minutes and cover only ~57 sessions.
* **The 16:00 print.**  5m files before 2026-08-13 end at the 15:55 bar; the official close is
  taken from `features/daily.csv` so the target is consistent.

## Reproduce

```bash
cd /home/rganin/spx_analyze
python3 run_all.py            # runs E01…E19, writes every report
python3 build_master.py       # builds output/master_results.csv and REPORT.md
```

Requires `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`.

---

## Bottom line

Your observation is **half right, and the right half is the useful one**.  The close is not
written on the chart at 12:00–13:00 CT, and no level, pattern, gamma strike or ML model will
tell you the exact print.  But the *probability distribution* of the close is highly
predictable: by 13:00 ET you know the 80% neighborhood to about ±26 points, by 15:00 to about
±15, and the opening-range state tells you which side of a known level the close will likely
finish.  The last 10 minutes can rescue or ruin a call, but they are variance, not signal.

For the **long butterfly**, the practical version is: at **14:00 ET**, center on the nearest
5-point strike to the current 5m close.  A ±20-wing butterfly is worth about **10.1 points**
($1,010 per contract); buy only below that, with a margin.  If you require an **80% historical
win rate**, the debit must be below **1.4 points at 14:00** or **5.6 points at 15:00** for
±20 wings; at 13:00 the any-payoff rate is only 69%, so an 80% win rate is not available
there.  The 80%+ number is the probability of being inside the tent, not a guarantee of the
center.
