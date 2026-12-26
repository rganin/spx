# SPX 5-minute closing-price research

A reproducible research project on the question:

> By 12:00–13:00 CT, can the 5-minute chart tell us where SPX will close?

The short answer is **not exactly, but probabilistically yes**.  This repository contains
19 experiments, each with its own code, report, results CSV and figures, plus a deployable
probability cone.

## Start here

1. **[REPORT.md](REPORT.md)** — the full research report, master results table, and the
   system.
2. **[experiments/](experiments/)** — one folder per experiment, each with `run.py`,
   `report.md`, `results*.csv`.
3. **[output/master_results.csv](output/master_results.csv)** — the machine-readable table.
4. **[output/figures/](output/figures/)** — all charts.

## The headline results

| Question | Result |
|---|---|
| Where is the close at 13:00 ET (12:00 CT)? | Within ±10: **47%**, ±20: **69%**, median error **10.8 pts** |
| At 14:00 ET (13:00 CT)? | Within ±10: **54%**, ±20: **82%** |
| Does any level/ML/GEX model beat the current price? | **No** at 13:00; all lose out of sample |
| Can the distribution be calibrated? | **Yes**: 80% cone covers 88% at 13:00, 78% at 15:00 |
| What is the strongest directional signal? | Opening-range state: above 60m IB high → **72%** close above; below IB low → **82%** below |
| Does the last 10 minutes spike from lows? | **No**; late *highs* fade (79% down, n=28), asymmetric and regime-dependent |
| Do 0DTE gamma strikes pin the close? | **No**; GEX peak within ±5 is 6%, vs 29% for spot |
| Do gaps fill? | **Not reliably**: up 53%, down 39%; big gaps fill less |
| How much of the day is already printed by 13:00? | **96% of the full-day range**; 71% of highs and 70% of lows are already set |
| How do you use the 80%+ numbers? | For expiry structures use **P(close inside)**; for no-touch structures use **P(path never touches)**; for directional trades the IB event is already priced |
| What is a ±20-wing long butterfly worth at 14:00? | **~10.1 points** fair debit (95% CI 8.9–11.3); at a 2-pt debit, 79% historical profit probability |
| Can a 0.35 butterfly that pays 13x win often? | **No — 14%** of the time. `P(win) × multiple = fair / debit` |
| What is the highest win rate available? | A wide condor (e.g. ±35/±40, flat top 5): **92%** win, ~1.5x max return — but zero EV at fair price |
| What debit gives a genuine 80% win? | W=30 butterfly at **~0.59 × fair**; narrow wings cannot reach 80% at any positive debit |

## Interactive simulator

A browser sandbox for the butterfly/condor strategy: pick an archived day, replay the 5m
chart bar by bar, price a structure, buy it, and advance to the close to settle.  At
14:30 ET one calibrated **90% band** locks the centre strike (nearest 5 to the 14:30
price) and its strike range: **94.5% leave-one-out coverage, median 11 strikes**
(mean 12.1, p90 16), all days, no confidence buckets.  The scale is an EWMA of squared
5-minute returns.  High/low variance estimators (Garman-Klass, Parkinson, Rogers-Satchell)
were tested too: they give 93.7% at the same median, so the shape of the day's high/low
adds nothing beyond the level of volatility.  A single 5-point strike is only right 18%;
the range is the claim.  At 14:00 the same method needs 13 strikes and covers 92.1%; the
30-minute shift buys two strikes.  A 58-model walk-forward search (E20 plus the broader
bake-off) found none beats the current price, so the app predicts the range, not a false
point.

```bash
source .venv/bin/activate               # numpy, pandas, scipy
python3 simulator/server.py --open      # http://127.0.0.1:8787
python3 simulator/test_sim.py           # backend tests
```

The HTTP server is stdlib; the data layer needs the project's numpy/pandas/scipy venv.
See
[simulator/README.md](simulator/README.md) for how the synthetic quotes are generated and
what the leakage rules are.

## Reproduce

```bash
cd /home/rganin/spx_analyze
python3 run_all.py        # runs all 19 experiments, writes reports/results
python3 build_master.py   # builds output/master_results.csv and REPORT.md
```

Requirements: Python 3.12, `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`.

## Use the system

Historical:

```bash
python3 -m src.predictor --date 2026-11-17 --cutoff 13:00
```

What-if / live values:

```bash
python3 -m src.predictor --price 7340 --high 7415 --low 7288 \
    --cutoff 13:00 --rv 6.0 --ib-high 7414 --ib-low 7394

# long butterfly fair value / P(profit)
python3 -m src.butterfly --date 2026-11-17 --cutoff 14:00 --width 20 --debit 5
python3 -m src.butterfly --price 7340 --cutoff 14:00 --width 20 --debit 2

# the whole butterfly/condor menu with fair values (paste your quotes next to it)
python3 -m src.ticket --price 7340 --cutoff 14:00 --scan

# audit one ticket you were quoted
python3 -m src.ticket --price 7340 --cutoff 14:00 --butterfly --width 5 --offset 10 --quote 0.35
python3 -m src.ticket --price 7340 --cutoff 14:00 --condor 35 40 --quote 2.50
```

Output: point estimate (current price), 50/80/90% bands, P(within ±5/10/20/30), and the
opening-range scenario probability.

## Layout

```
├── repo/                       # the cloned archive (data; git-ignored if you re-clone)
├── src/
│   ├── spxlib.py               # data loading, causal features, stats, reporting
│   └── predictor.py            # CLI for the final probability system
├── experiments/
│   ├── E01_information_clock/  # each folder: run.py, report.md, results.csv, ...
│   ├── ...
│   ├── E16_spike_timing/
│   ├── E17_applied/
│   ├── E18_butterfly/
│   └── E19_cheap_structures/
├── output/
│   ├── master_results.csv
│   └── figures/
├── run_all.py
├── build_master.py
├── REPORT.md
└── README.md
```

## Data notes

* 127 sessions, 2026-05-19 → 2026-11-17, 5-minute bars; 65 with 1-minute bars and a 16:00
  official print; 0DTE GEX snapshots for ~57 sessions.
* Bars are **start-stamped**: a 5m bar labelled 13:00 closes at 13:05.  The code only uses
  bars whose end is ≤ the information cutoff.
* The target is the official daily close from `repo/features/daily.csv`, not the last 5m bar.
* Daily ATR/VIX are lagged one session; no same-day close/high/low is used as a feature.
* CT = ET − 1 (the market close is 15:00 CT).

## Caveats

* Seven months of a single regime (a 2026 decline).  The late-day fade and the negative
  drift are likely regime-dependent.
* SPX is an index, not a tradeable quote; no volume, fills, or costs.
* GEX quotes are delayed ~15 minutes and the sample is small (~57 sessions).
* This is research, not investment advice.
