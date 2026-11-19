#!/usr/bin/env python3
"""Long-butterfly fair-value calculator.

Historical example:
    python3 -m src.butterfly --date 2026-11-17 --cutoff 14:00 --width 20 --debit 5

What-if (once you have a live price):
    python3 -m src.butterfly --price 7340 --cutoff 14:00 --width 20 --debit 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.spxlib import boot_ci, load_session, load_sessions, prev_daily_row


def strike(x, step=5):
    return float(np.floor(x / step + 0.5) * step)


def history(cutoff, width, rng_atr=None, ib_state=None):
    rows = []
    for s in load_sessions():
        x = s.until(cutoff)
        if x.empty:
            continue
        p = float(x.close.iloc[-1])
        h, l = float(x.high.max()), float(x.low.min())
        prev = prev_daily_row(s.date)
        atr = float(prev["atr14"])
        ib = x[x.end <= 630]
        state = "above" if p > float(ib.high.max()) else ("below" if p < float(ib.low.min()) else "inside")
        k = strike(p)
        rows.append(dict(date=s.date, P=p, K=k, C=s.close,
                         pay=max(0.0, width - abs(s.close - k)),
                         rng_atr=(h - l) / atr if atr else np.nan,
                         state=state, dist=abs(s.close - k)))
    df = __import__("pandas").DataFrame(rows)
    if ib_state:
        df = df[df.state == ib_state]
    if rng_atr is not None:
        edges = np.quantile(df.rng_atr.dropna(), [1 / 3, 2 / 3])
        df = df[np.digitize(df.rng_atr, edges) == np.digitize([rng_atr], edges)[0]]
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--cutoff", default="14:00")
    ap.add_argument("--width", type=int, default=20,
                    help="distance from center to each wing (strikes K-W, K, K+W); total span 2W")
    ap.add_argument("--debit", type=float)
    ap.add_argument("--price", type=float)
    ap.add_argument("--rng-atr", type=float, help="current range / prior ATR, optional")
    ap.add_argument("--ib-state", choices=["above", "inside", "below"], help="60m IB state")
    ap.add_argument("--fair", type=float, help="override historical fair debit")
    args = ap.parse_args()

    hist = history(args.cutoff, args.width, args.rng_atr, args.ib_state)
    if hist.empty:
        print("no history for that filter", file=sys.stderr)
        sys.exit(1)

    if args.date:
        s = load_session(args.date)
        x = s.until(args.cutoff)
        price = float(x.close.iloc[-1])
        ib = x[x.end <= 630]
        state = "above" if price > float(ib.high.max()) else ("below" if price < float(ib.low.min()) else "inside")
        actual = s.close
    else:
        if args.price is None:
            ap.error("provide --date or --price")
        price = args.price
        actual = None
        state = args.ib_state

    center = strike(price)
    F = args.fair if args.fair is not None else float(hist.pay.mean())
    lo, hi = boot_ci(hist.pay.to_numpy())
    out = dict(
        date=args.date, cutoff=args.cutoff, width=args.width,
        price=round(price, 2), center_strike=center,
        fair_debit=round(F, 2), fair_ci=[round(lo, 2), round(hi, 2)],
        n=len(hist), ib_state=state,
        p_any_payoff=round(float((hist.pay > 0).mean()), 3),
        p_close_within={str(b): round(float((hist.dist <= b).mean()), 3)
                        for b in (2.5, 5, 10, 15, 20)},
        multiplier=100,
        fair_debit_usd=round(F * 100, 2),
        debit_scenarios=[],
    )
    debits = [args.debit] if args.debit is not None else [2, 5, 8, 10]
    for d in debits:
        k = int((hist.pay > d).sum())
        out["debit_scenarios"].append(dict(
            debit=d,
            p_profit=round(k / len(hist), 3),
            ev=round(F - d, 2),
            max_payoff=round(args.width - d, 2),
            max_payoff_usd=round((args.width - d) * 100, 2),
            ev_usd=round((F - d) * 100, 2),
            debit_usd=round(d * 100, 2),
            roi_at_max=round((args.width - d) / d, 2) if d else None,
            expected_roi=round((F - d) / d, 2) if d else None,
        ))
    if actual is not None:
        payoff = max(0.0, args.width - abs(actual - center))
        out["actual_close"] = round(actual, 2)
        out["actual_payoff"] = round(payoff, 2)
        if args.debit is not None:
            out["actual_pnl"] = round(payoff - args.debit, 2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
