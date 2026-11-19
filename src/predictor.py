#!/usr/bin/env python3
"""A small CLI for the E14 closing-price system.

Historical example:
    python3 -m src.predictor --date 2026-11-17 --cutoff 13:00

Live/What-if example (no session file needed):
    python3 -m src.predictor --price 7340 --high 7415 --low 7288 --cutoff 13:00 --rv 6.0
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t as tdist

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.spxlib import (features_at, load_session, load_sessions, prev_daily_row,
                        snapshot_frame)


def fit_t(z):
    z = np.asarray(z, float)
    try:
        dfree, loc, scale = tdist.fit(z, floc=0)
        if not np.isfinite(dfree) or dfree <= 1 or not np.isfinite(scale) or scale <= 0:
            raise ValueError
        return float(dfree), float(scale)
    except Exception:
        return 8.0, float(np.std(z) + 1e-9)


def probs(dist, s, bands=(5, 10, 20, 30)):
    dfree, scale = dist
    def cdf(x):
        return float(tdist.cdf(x / (s * scale), dfree))
    out = {f"p_within_{b}": cdf(b) - cdf(-b) for b in bands}
    for lev in (0.50, 0.80, 0.90):
        q = tdist.ppf((1 + lev) / 2, dfree) * s * scale
        out[f"lo{int(lev*100)}"] = -q
        out[f"hi{int(lev*100)}"] = q
    return out


def historial_dist(cutoff, exclude=None):
    df = snapshot_frame([cutoff])
    df["y"] = df.C - df.P
    df["s"] = (.25 * df.rng + .75 * df.rv_sqrt_rem).clip(lower=1.0)
    if exclude:
        df = df[df.date != exclude]
    z = (df.y / df.s).to_numpy()
    return fit_t(z), df


def ib_table():
    rows = []
    for s in load_sessions():
        ib = s.bars[s.bars.end <= 630]
        hi, lo = float(ib.high.max()), float(ib.low.min())
        p = float(s.until("13:00").close.iloc[-1])
        st = "above" if p > hi else ("below" if p < lo else "inside")
        rows.append((st, s.close > hi, s.close < lo))
    out = {}
    for st in ("above", "inside", "below"):
        z = [r for r in rows if r[0] == st]
        out[st] = dict(n=len(z),
                       p_close_above=np.mean([r[1] for r in z]) if z else np.nan,
                       p_close_below=np.mean([r[2] for r in z]) if z else np.nan)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="historical session, e.g. 2026-11-17")
    ap.add_argument("--cutoff", default="13:00", help="information cutoff ET, e.g. 13:00")
    ap.add_argument("--price", type=float, help="current price (live/what-if)")
    ap.add_argument("--high", type=float, help="session high so far (live/what-if)")
    ap.add_argument("--low", type=float, help="session low so far (live/what-if)")
    ap.add_argument("--rv", type=float, help="5m realized volatility in points (live/what-if)")
    ap.add_argument("--ib-high", type=float, help="60-minute opening-range high")
    ap.add_argument("--ib-low", type=float, help="60-minute opening-range low")
    args = ap.parse_args()

    dist, hist = historial_dist(args.cutoff, exclude=args.date)

    if args.date:
        s = load_session(args.date)
        f = features_at(s, args.cutoff)
        price, hi, lo = f["P"], f["H"], f["L"]
        rv = f["rv"]
        rem = f["rem"]
        ib_hi, ib_lo = f["ib_hi"], f["ib_lo"]
        target = s.close
    else:
        if args.price is None or args.high is None or args.low is None:
            ap.error("provide --date, or --price/--high/--low for a what-if")
        price, hi, lo = args.price, args.high, args.low
        rv = args.rv if args.rv is not None else float(hist.rv.median())
        rem = 960 - (int(args.cutoff[:2]) * 60 + int(args.cutoff[3:]))
        ib_hi, ib_lo = args.ib_high, args.ib_low
        target = None

    rng = max(hi - lo, 1.0)
    s_scale = max(.25 * rng + .75 * rv * np.sqrt(max(rem / 5, 1)), 1.0)
    p = probs(dist, s_scale)
    state = None
    if ib_hi is not None and ib_lo is not None:
        state = "above" if price > ib_hi else ("below" if price < ib_lo else "inside")

    out = dict(date=args.date, cutoff=args.cutoff, price=price,
               point_estimate=price,
               move_scale_points=round(s_scale, 2),
               bands={k: dict(lo=round(price + p[f"lo{int(k*100)}"], 2),
                              hi=round(price + p[f"hi{int(k*100)}"], 2),
                              width=round(p[f"hi{int(k*100)}"] - p[f"lo{int(k*100)}"], 2))
                      for k in (0.50, 0.80, 0.90)},
               probabilities={f"within_{b}": round(p[f"p_within_{b}"], 3) for b in (5, 10, 20, 30)},
               ib_state=state,
               ib_scenario=ib_table().get(state) if state else None)
    if target is not None:
        out["actual_close"] = round(target, 2)
        out["error_points"] = round(target - price, 2)
        out["inside_80"] = bool(price + p["lo80"] <= target <= price + p["hi80"])

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
