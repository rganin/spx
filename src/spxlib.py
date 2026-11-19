"""
spxlib.py — shared data, feature, statistics and reporting utilities for the
SPX 0DTE closing-price experiments.

Design rules
------------
1. No look-ahead.  Everything in `features_at()` uses only bars up to and
   including the cutoff bar, and daily context is shifted one session.
2. The target is always the official daily close from features/daily.csv,
   not the last 5m bar.  (5m files before 2026-08-13 end at 15:55.)
3. Reports are generated, not hand-written, so every number is reproducible.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "repo"
OUT = ROOT / "output"
FIG = OUT / "figures"

TRAIN_END = "2026-08-31"
TEST_START = "2026-09-01"
SESSION_OPEN = 9 * 60 + 30
SESSION_CLOSE = 16 * 60

# ----------------------------------------------------------------------------
# data
# ----------------------------------------------------------------------------
_DAILY = pd.read_csv(REPO / "features" / "daily.csv", parse_dates=["date"]).set_index("date")
_GEX = pd.read_csv(REPO / "gex" / "summary.csv", parse_dates=["date"])
_DATES = sorted(p.stem for p in (REPO / "spx-5m").glob("*.csv"))


def dates() -> list[str]:
    return list(_DATES)


def daily_row(date: str) -> pd.Series:
    return _DAILY.loc[pd.Timestamp(date)]


def prev_daily_row(date: str) -> pd.Series:
    """Previous session's row. Shifted so today's high/low/close/ATR/VIX are not leaked."""
    i = _DAILY.index.get_loc(pd.Timestamp(date))
    if i == 0:
        return pd.Series(dtype=float)
    return _DAILY.iloc[i - 1]


def minute_of(t: str) -> int:
    return int(t[:2]) * 60 + int(t[3:5])


@dataclass
class Session:
    date: str
    bars: pd.DataFrame
    close: float
    bars1m: pd.DataFrame | None = None
    step: int = 5

    @property
    def open(self) -> float:
        return float(self.bars.open.iloc[0])

    def until(self, cutoff: str) -> pd.DataFrame:
        # A bar stamped 13:00 covers 13:00-13:05.  It is only known at 13:05.
        return self.bars[self.bars.end <= minute_of(cutoff)]

    def until1m(self, cutoff: str) -> pd.DataFrame | None:
        if self.bars1m is None:
            return None
        return self.bars1m[self.bars1m.end <= minute_of(cutoff)]


def _read_bars(path: Path, step: int = 5) -> pd.DataFrame:
    b = pd.read_csv(path)
    b["time"] = b["time"].astype(str)
    b["minute"] = b["time"].map(minute_of)
    b["end"] = b["minute"] + step
    return b


def load_session(date: str, with_1m: bool = False) -> Session:
    b = _read_bars(REPO / "spx-5m" / f"{date}.csv", step=5)
    b1 = None
    p1 = REPO / "spx-1m" / f"{date}.csv"
    if with_1m and p1.exists():
        b1 = _read_bars(p1, step=1)
    return Session(date=date, bars=b, close=float(daily_row(date)["close"]), bars1m=b1)


def load_sessions(with_1m: bool = False, min_date: str | None = None) -> list[Session]:
    ds = [d for d in _DATES if (min_date is None or d >= min_date)]
    return [load_session(d, with_1m=with_1m) for d in ds]


# ----------------------------------------------------------------------------
# intraday features (all causal at cutoff)
# ----------------------------------------------------------------------------
def poc(bars: pd.DataFrame, bin_width: float = 2.5) -> float:
    """Market-profile point of control: most-touched price bucket."""
    if bars.empty:
        return np.nan
    counts: dict[float, int] = {}
    lows = bars.low.to_numpy()
    highs = bars.high.to_numpy()
    for lo, hi in zip(lows, highs):
        a = math.floor(lo / bin_width) * bin_width
        z = math.floor(hi / bin_width) * bin_width
        p = a
        while p <= z + 1e-9:
            k = round(p, 4)
            counts[k] = counts.get(k, 0) + 1
            p += bin_width
    if not counts:
        return np.nan
    return max(counts, key=counts.get) + bin_width / 2.0


def value_area(bars: pd.DataFrame, bin_width: float = 2.5, frac: float = 0.70):
    """Return (VAL, VAH) containing `frac` of TPO touches around the POC."""
    if bars.empty:
        return np.nan, np.nan
    counts: dict[float, int] = {}
    for lo, hi in zip(bars.low.to_numpy(), bars.high.to_numpy()):
        p = math.floor(lo / bin_width) * bin_width
        while p <= math.floor(hi / bin_width) * bin_width + 1e-9:
            counts[round(p, 4)] = counts.get(round(p, 4), 0) + 1
            p += bin_width
    keys = sorted(counts)
    poc_k = max(counts, key=counts.get)
    total = sum(counts.values())
    chosen = {poc_k}
    acc = counts[poc_k]
    left = keys.index(poc_k) - 1
    right = keys.index(poc_k) + 1
    while acc < frac * total and (left >= 0 or right < len(keys)):
        lv = counts[keys[left]] if left >= 0 else -1
        rv = counts[keys[right]] if right < len(keys) else -1
        if rv >= lv:
            chosen.add(keys[right]); acc += rv; right += 1
        else:
            chosen.add(keys[left]); acc += lv; left -= 1
    return min(chosen), max(chosen) + bin_width


def features_at(s: Session, cutoff: str) -> dict:
    """Causal feature vector at `cutoff` (bar timestamp, ET)."""
    x = s.until(cutoff)
    if x.empty:
        return {}
    p = float(x.close.iloc[-1])
    o = float(x.open.iloc[0])
    h = float(x.high.max())
    l = float(x.low.min())
    rng = h - l
    prev = prev_daily_row(s.date)

    tp = (x.high + x.low + x.close) / 3.0
    vwap = float(tp.mean())
    vwap60 = float(tp.iloc[-12:].mean()) if len(x) >= 12 else vwap
    vwap30 = float(tp.iloc[-6:].mean()) if len(x) >= 6 else vwap
    mid = (h + l) / 2.0
    p_poc = poc(x)
    p_poc60 = poc(x.iloc[-12:]) if len(x) >= 12 else p_poc
    path = float(np.abs(np.diff(x.close.to_numpy())).sum()) if len(x) > 1 else 0.0
    rets = x.close.diff().dropna()
    rv = float(rets.std(ddof=1)) if len(rets) > 2 else 0.0
    rv60 = float(rets.iloc[-12:].std(ddof=1)) if len(rets) >= 12 else rv

    # opening range / initial balance
    ib = x[x.end <= SESSION_OPEN + 60]
    ib_hi = float(ib.high.max())
    ib_lo = float(ib.low.min())
    ib_status = 1 if p > ib_hi else (-1 if p < ib_lo else 0)

    # morning high/low
    am = x[x.end <= 12 * 60]
    am_hi = float(am.high.max()) if len(am) else h
    am_lo = float(am.low.min()) if len(am) else l

    atr = float(prev.get("atr14", np.nan)) if len(prev) else np.nan
    vix = float(prev.get("vix", np.nan)) if len(prev) else np.nan
    vix9d = float(prev.get("vix9d", np.nan)) if len(prev) else np.nan
    prev_close = float(prev.get("close", np.nan)) if len(prev) else np.nan
    prev_hi = float(prev.get("high", np.nan)) if len(prev) else np.nan
    prev_lo = float(prev.get("low", np.nan)) if len(prev) else np.nan
    rem = SESSION_CLOSE - minute_of(cutoff)
    bars_rem = max(rem / 5.0, 1.0)

    up_frac = float((x.close.diff() > 0).mean())
    above_vwap = float((x.close > tp).mean())
    n_cross = int(((x.close > tp).astype(int).diff().abs() == 1).sum())

    def dist(k: float) -> float:
        return p - round(p / k) * k

    return dict(
        date=s.date, cutoff=cutoff, minute=minute_of(cutoff),
        P=p, O=o, H=h, L=l, M=mid, rng=rng, V=vwap, V60=vwap60, V30=vwap30,
        POC=p_poc, POC60=p_poc60, path=path, eff=(abs(p - o) / path if path > 0 else 0.0),
        rv=rv, rv60=rv60, pos=(p - l) / rng if rng > 0 else 0.5,
        ret_open=p / o - 1.0, ret_prev=p / prev_close - 1.0 if prev_close == prev_close else np.nan,
        dv=(p - vwap) / atr if atr == atr and atr > 0 else np.nan,
        dm=(p - mid) / atr if atr == atr and atr > 0 else np.nan,
        dp=(p - p_poc) / atr if atr == atr and atr > 0 else np.nan,
        dv60=(p - vwap60) / atr if atr == atr and atr > 0 else np.nan,
        dv30=(p - vwap30) / atr if atr == atr and atr > 0 else np.nan,
        rng_atr=rng / atr if atr == atr and atr > 0 else np.nan,
        atr=atr, atr_pct=atr / p if atr == atr else np.nan,
        vix=vix, vix9d=vix9d, vix_ratio=(vix9d / vix if vix == vix and vix > 0 else np.nan),
        prev_close=prev_close, prev_hi=prev_hi, prev_lo=prev_lo,
        gap=o - prev_close if prev_close == prev_close else np.nan,
        gap_pct=o / prev_close - 1.0 if prev_close == prev_close else np.nan,
        ib_hi=ib_hi, ib_lo=ib_lo, ib_status=ib_status,
        am_hi=am_hi, am_lo=am_lo,
        ret30=p / x.close.iloc[-7] - 1.0 if len(x) >= 7 else 0.0,
        ret60=p / x.close.iloc[-13] - 1.0 if len(x) >= 13 else 0.0,
        up_frac=up_frac, above_vwap=above_vwap, n_cross=n_cross,
        d5=dist(5), d10=dist(10), d25=dist(25), d50=dist(50), d100=dist(100),
        rem=rem, bars_rem=bars_rem,
        rng_sqrt_rem=rng / math.sqrt(bars_rem) if bars_rem > 0 else np.nan,
        rv_sqrt_rem=rv * math.sqrt(bars_rem),
        rv60_sqrt_rem=rv60 * math.sqrt(bars_rem),
        atr_sqrt_rem=atr * math.sqrt(bars_rem / 78.0) if atr == atr else np.nan,
        vix_sqrt_rem=(vix / 100.0 / math.sqrt(252.0) * p * math.sqrt(rem / 390.0)) if vix == vix else np.nan,
    )


def snapshot_frame(cutoffs: Iterable[str], with_1m: bool = False) -> pd.DataFrame:
    rows = []
    for s in load_sessions(with_1m=with_1m):
        for c in cutoffs:
            f = features_at(s, c)
            if f:
                f["C"] = s.close
                f["move"] = s.close - f["P"]
                rows.append(f)
    return pd.DataFrame(rows)


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    return df[df.date <= TRAIN_END].copy(), df[df.date >= TEST_START].copy()


# ----------------------------------------------------------------------------
# statistics
# ----------------------------------------------------------------------------
def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    ph = k / n
    den = 1 + z * z / n
    centre = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def boot_ci(x: np.ndarray, stat=np.mean, n_boot: int = 5000, seed: int = 7) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    vals = np.array([stat(rng.choice(x, size=len(x), replace=True)) for _ in range(n_boot)])
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def paired_boot_diff(a: np.ndarray, b: np.ndarray, n_boot: int = 5000, seed: int = 7) -> tuple[float, float, float]:
    """Bootstrap CI and two-sided p for mean(a)-mean(b), paired."""
    a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
    d = a - b
    d = d[np.isfinite(d)]
    if len(d) == 0:
        return (np.nan, np.nan, np.nan)
    rng = np.random.default_rng(seed)
    vals = np.array([rng.choice(d, size=len(d), replace=True).mean() for _ in range(n_boot)])
    lo, hi = np.quantile(vals, [0.025, 0.975])
    # two-sided bootstrap p: fraction of resampled means on the other side of 0
    p = 2 * min((vals <= 0).mean(), (vals >= 0).mean())
    return float(lo), float(hi), float(min(1.0, p))


def bh_qvalues(p: Iterable[float]) -> np.ndarray:
    p = np.asarray(list(p), dtype=float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank in range(n - 1, -1, -1):
        i = order[rank]
        val = min(prev, p[i] * n / (rank + 1))
        q[i] = val
        prev = val
    return q


def point_metrics(y: np.ndarray, pred: np.ndarray, bands=(5, 10, 15, 20, 30)) -> dict:
    y = np.asarray(y, float); pred = np.asarray(pred, float)
    e = np.abs(y - pred)
    out = dict(n=len(y), mae=float(np.mean(e)), medae=float(np.median(e)),
               rmse=float(np.sqrt(np.mean((y - pred) ** 2))), bias=float(np.mean(pred - y)))
    for b in bands:
        out[f"w{b}"] = float(np.mean(e <= b))
    out["dir"] = float(np.mean(np.sign(y) == np.sign(pred))) if len(y) else np.nan
    return out


def interval_metrics(y: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> dict:
    y = np.asarray(y, float); lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    inside = (y >= lo) & (y <= hi)
    return dict(n=len(y), coverage=float(inside.mean()),
                width=float(np.mean(hi - lo)), median_width=float(np.median(hi - lo)),
                below=float(np.mean(y < lo)), above=float(np.mean(y > hi)))


def quantile_loss(y: np.ndarray, q: np.ndarray, tau: float) -> float:
    d = np.asarray(y, float) - np.asarray(q, float)
    return float(np.mean(np.maximum(tau * d, (tau - 1) * d)))


# ----------------------------------------------------------------------------
# reporting
# ----------------------------------------------------------------------------
def md_table(df: pd.DataFrame, floatfmt: str = ".2f", index: bool = False) -> str:
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else format(v, floatfmt))
    if index:
        d = d.reset_index()
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |",
             "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, row in d.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.tolist()) + " |")
    return "\n".join(lines)


def write_report(exp_dir: Path, title: str, body: str, results: pd.DataFrame | None = None):
    exp_dir.mkdir(parents=True, exist_ok=True)
    (exp_dir / "report.md").write_text(f"# {title}\n\n{body}\n")
    if results is not None:
        results.to_csv(exp_dir / "results.csv", index=False)


def fig_path(exp: str, name: str) -> Path:
    FIG.mkdir(parents=True, exist_ok=True)
    return FIG / f"{exp}_{name}.png"


def setup_mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 130, "savefig.dpi": 130, "font.size": 9,
        "axes.grid": True, "grid.alpha": 0.25, "axes.spines.top": False,
        "axes.spines.right": False,
    })
    return plt
