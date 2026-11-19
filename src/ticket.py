#!/usr/bin/env python3
"""Ticket pricer — historical fair value and win probability for butterflies and condors.

Examples
--------
Scan the whole menu at a cutoff (paste your broker quotes next to the fair values):

    python3 -m src.ticket --price 7340 --cutoff 14:00 --scan

Check one butterfly you were quoted (W = distance center -> wing):

    python3 -m src.ticket --date 2026-11-17 --cutoff 14:00 \
        --butterfly --width 5 --offset 10 --quote 0.35

Check a condor quoted at 2.50 (strikes K-40, K-35, K+35, K+40):

    python3 -m src.ticket --price 7340 --cutoff 14:00 \
        --condor 35 40 --quote 2.50 --range-atr 1.1 --ib-state below

The rule: trade only when quote / fair <= 0.7.  `P(win) x multiple = fair / quote`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.spxlib import boot_ci, load_session, load_sessions, prev_daily_row, wilson_ci

WIDTHS = [5, 10, 15, 20, 25, 30]
OFFSETS = [-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30]
CONDORS = [(a, b) for a, b in
           [(10, 5), (15, 10), (20, 10), (20, 15), (25, 20), (30, 20), (30, 25),
            (35, 30), (40, 35), (45, 40), (50, 45)] if a > b]


def strike(x, step=5):
    return float(np.floor(x / step + 0.5) * step)


def bf_pay(C, K, W):
    return max(0.0, W - abs(C - K))


def cd_pay(C, K, a, b):
    M = a - b
    return max(0.0, min(M, C - (K - a))) - max(0.0, min(M, C - (K + b)))


def build_history(cutoff):
    rows = []
    for s in load_sessions():
        x = s.until(cutoff)
        if x.empty:
            continue
        p = float(x.close.iloc[-1])
        h, l = float(x.high.max()), float(x.low.min())
        ib = x[x.end <= 630]
        atr = float(prev_daily_row(s.date)["atr14"])
        rows.append(dict(date=s.date, P=p, C=s.close,
                         rng_atr=(h - l) / atr if atr else np.nan,
                         ib_state=("above" if p > float(ib.high.max())
                                   else "below" if p < float(ib.low.min()) else "inside")))
    return pd.DataFrame(rows)


def subset(hist, cutoff, rng_atr=None, ib_state=None, min_n=25):
    """Conditional sample.  A filter is applied only if it leaves >= min_n sessions."""
    h = hist
    if ib_state:
        cand = h[h.ib_state == ib_state]
        if len(cand) >= min_n:
            h = cand
    if rng_atr is not None:
        edges = np.quantile(h.rng_atr.dropna(), [1 / 3, 2 / 3])
        bin_id = int(np.digitize([rng_atr], edges)[0])
        cand = h[np.digitize(h.rng_atr, edges) == bin_id]
        if len(cand) >= min_n:
            h = cand
    return h


def stats(pay, quote):
    pay = np.asarray(pay, float)
    F = float(pay.mean())
    lo, hi = boot_ci(pay)
    win = pay > quote
    k = int(win.sum()); n = len(pay)
    wlo, whi = wilson_ci(k, n)
    return dict(n=n, fair=round(F, 3), fair_ci=[round(lo, 3), round(hi, 3)],
                p_any=round(float((pay > 0).mean()), 3),
                quote=quote, ratio=round(quote / F, 3) if F > 0 else None,
                p_win=round(k / n, 3), p_win_ci=[round(wlo, 3), round(whi, 3)],
                avg_win_multiple=round(float(pay[win].mean() / quote), 2) if win.any() else None,
                ev=round(F - quote, 3),
                ev_pct=round((F - quote) / quote, 3) if quote else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--price", type=float)
    ap.add_argument("--cutoff", default="14:00")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--butterfly", action="store_true")
    ap.add_argument("--width", type=int)
    ap.add_argument("--offset", type=float, default=0.0,
                    help="center offset from current price in points")
    ap.add_argument("--condor", nargs=2, type=float, metavar=("B", "A"),
                    help="condor plateau half-width B and wing half-width A")
    ap.add_argument("--quote", type=float)
    ap.add_argument("--rng-atr", type=float, help="today's range / prior ATR")
    ap.add_argument("--ib-state", choices=["above", "inside", "below"])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    hist = build_history(args.cutoff)

    if args.date:
        s = load_session(args.date)
        x = s.until(args.cutoff)
        price = float(x.close.iloc[-1])
        ib = x[x.end <= 630]
        state = ("above" if price > float(ib.high.max())
                 else "below" if price < float(ib.low.min()) else "inside")
        rng_atr = float((x.high.max() - x.low.min()) / prev_daily_row(args.date)["atr14"])
        actual_close = s.close
    elif args.price is not None:
        price = args.price
        state, rng_atr, actual_close = args.ib_state, args.rng_atr, None
    else:
        ap.error("provide --date or --price")

    # regime filter is opt-in: it shrinks the sample to ~30-40 sessions
    h = subset(hist, args.cutoff, args.rng_atr, args.ib_state)

    if args.scan:
        out = []
        for off in OFFSETS:
            row = {"offset": off}
            for W in WIDTHS:
                pay = [bf_pay(c, p + off, W) for p, c in zip(h.P, h.C)]
                row[f"W={W}"] = round(float(np.mean(pay)), 2)
            out.append(row)
        bfs = pd.DataFrame(out).set_index("offset")
        cds = []
        for a, b in CONDORS:
            pay = [cd_pay(c, p, a, b) for p, c in zip(h.P, h.C)]
            cds.append({"condor": f"{b}/{a}", "max": a - b,
                        "fair": round(float(np.mean(pay)), 2)})
        if args.json:
            print(json.dumps(dict(cutoff=args.cutoff, price=round(price, 2), center=strike(price),
                                  n=len(h), ib_state=state, rng_atr=rng_atr,
                                  butterflies=bfs.to_dict(), condors=cds), indent=2))
        else:
            print(f"cutoff {args.cutoff}  price {price:.2f}  center {strike(price):.0f}  "
                  f"n={len(h)}  ib={state}  rng/atr={rng_atr}")
            print("\nBUTTERFLY fair debit (rows = center offset from spot, cols = wing W):")
            print(bfs.to_string())
            print("\nCONDOR fair debit (strikes K-A, K-B, K+B, K+A):")
            print(pd.DataFrame(cds).to_string(index=False))
            print("\nTrade only when quote <= 0.7 x fair.")
        return

    if args.butterfly:
        if args.width is None:
            ap.error("--butterfly needs --width")
        W = args.width
        K = strike(price) + args.offset
        pays = [bf_pay(c, k, W) for k, c in zip(h.P + args.offset, h.C)]
        label = f"butterfly W={W} offset={args.offset:+.0f} (strikes {K-W:.0f}/{K:.0f}/{K+W:.0f})"
        max_pay = W
    elif args.condor:
        b, a = args.condor
        K = strike(price) + args.offset
        pays = [cd_pay(c, k, a, b) for k, c in zip(h.P + args.offset, h.C)]
        label = f"condor b={b:.0f} a={a:.0f} (strikes {K-a:.0f}/{K-b:.0f}/{K+b:.0f}/{K+a:.0f})"
        max_pay = a - b
    else:
        ap.error("use --scan, --butterfly or --condor")

    quote = args.quote
    if quote is None:
        quote = float(np.mean(pays))
        print(f"(no --quote given; using fair value {quote:.2f})")

    st = stats(pays, quote)
    st.update(label=label, cutoff=args.cutoff, price=round(price, 2),
              center=K, max_payoff=max_pay, max_return=round((max_pay - quote) / quote, 2))
    if actual_close is not None:
        actual_pay = (bf_pay(actual_close, K, args.width) if args.butterfly
                      else cd_pay(actual_close, K, *args.condor))
        st.update(actual_close=round(actual_close, 2), actual_payoff=round(actual_pay, 2),
                  actual_pnl=round(actual_pay - quote, 2))

    verdict = ("BUY (deep discount)" if st["ratio"] <= 0.5 else
               "buy (good fill)" if st["ratio"] <= 0.7 else
               "marginal" if st["ratio"] <= 0.9 else "skip (at or above fair)")

    if args.json:
        print(json.dumps(dict(st, verdict=verdict), indent=2))
    else:
        print(f"{label}\ncutoff {args.cutoff}  price {price:.2f}  regime ib={state}  "
              f"rng/atr={rng_atr if rng_atr is not None else float('nan'):.2f}  n={len(h)}")
        print(f"  fair value      {st['fair']:.2f}  (95% CI {st['fair_ci'][0]:.2f}-{st['fair_ci'][1]:.2f})")
        print(f"  your debit      {quote:.2f}   ->  {st['ratio']*100:.0f}% of fair")
        print(f"  P(profit)       {st['p_win']*100:.1f}%  (CI {st['p_win_ci'][0]*100:.0f}-{st['p_win_ci'][1]*100:.0f}%)")
        if st["avg_win_multiple"]:
            print(f"  avg winner      {st['avg_win_multiple']:.2f}x")
        print(f"  max payoff      {max_pay}  ->  +{st['max_return']*100:.0f}% "
              f"({st['max_return']+1:.2f}x the debit) at the pin")
        print(f"  expected value  {st['ev']:+.2f} pts  ({st['ev_pct']*100:+.0f}% of debit)")
        if "actual_payoff" in st:
            print(f"  actual close    {st['actual_close']:.2f}  payoff {st['actual_payoff']:.2f}"
                  f"  P&L {st['actual_pnl']:+.2f}")
        print(f"  verdict         {verdict}")
        if len(h) < 40:
            print(f"  note            conditional sample is only n={len(h)}; treat the win "
                  f"rate as indicative")


if __name__ == "__main__":
    main()
