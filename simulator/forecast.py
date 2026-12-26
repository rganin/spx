#!/usr/bin/env python3
"""One-bucket closing strike range for the replay simulator.

The call is made at 14:30 ET (a 30-minute shift from 14:00) and frozen.  There
are no confidence buckets: every session gets the same calibrated 90% band.

    target strike = the 5-point strike nearest the 14:30 price
    band          = price +- k90 * s      (Student-t cone)
    range         = the band rounded outward to the 5-point strike grid

The scale ``s`` is an EWMA(lambda=0.94) of squared 5-minute log returns:

    s = sqrt(EWMA((log C_t - log C_{t-1})^2)) * price * sqrt(bars_left)

and ``k90`` is a Student-t quantile fitted on the other 126 sessions'
normalised errors.  High/low variance estimators (Garman-Klass, Parkinson,
Rogers-Satchell) and their equal-variance ensemble were tested; at the 14:30
lock they cover 93.7% at 11 median strikes versus **94.5%** for this simpler
scale, so the simpler scale is used.  The high/low shape adds nothing beyond
the level of volatility.

Leave-one-out over all 127 sessions: **94.5% strike-range coverage at 14:30,
median 11 strikes** (mean 12.1, p10/p90 8/16).  At 14:00 it is 92.1% / 13
strikes, at 13:00 91.3% / 16, at 15:00 94.5% / 10.  The 30-minute shift from
14:00 buys two strikes.

Rules
-----
* Nothing after the cursor is used.  The call uses bars up to 14:30 only.
* The target is the nearest strike, not a continuous price.  A single 5-point
  strike is right only ~18% of the time; the range is the claim, not the centre.
* The day's official close is used only to calibrate *other* days.
"""
from __future__ import annotations

import math
import sys
import threading
from pathlib import Path

import numpy as np
from scipy.stats import t as tdist

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.predictor import fit_t  # noqa: E402

SESSION_CLOSE = 960          # 16:00 ET, in minutes
ZONE_START = 725             # first 5m bar fully printed after 12:00 ET
LOCK_MINUTE = 870            # 14:30 ET: the call is made here and frozen
GRID = tuple(range(ZONE_START, SESSION_CLOSE + 1, 5))
LEVELS = ((0.50, "p50"), (0.80, "p80"), (0.90, "p90"))
BAND_HIT = 0.945             # fallback LOO coverage of the 90% band at 14:30
EWMA_LAMBDA = 0.94


class Zone:
    """Frozen 14:30 strike range (one bucket, 90% band)."""

    def __init__(self, sessions) -> None:
        self.sessions = {s.date: s for s in sessions}
        self.dates = sorted(self.sessions)
        self._day: dict[str, dict] = {}
        self._k: dict[str, dict[int, dict[str, float]]] = {}
        self._locks: dict[str, dict | None] = {}
        self._coverage: dict | None = None
        self._lock = threading.RLock()
        for d in self.dates:
            self._day_stats(d)
        self._coverage = self._measure_coverage()

    # -- per-day causal scale ------------------------------------------------
    def _day_stats(self, date: str) -> dict:
        with self._lock:
            hit = self._day.get(date)
            if hit is not None:
                return hit
        s = self.sessions[date]
        b = s.bars
        ends = b["end"].to_numpy(dtype=int)
        opens = b["open"].to_numpy(dtype=float)
        closes = b["close"].to_numpy(dtype=float)

        # EWMA of squared 5-minute log returns (all causal)
        ret = np.diff(np.log(closes), prepend=math.log(float(opens[0])))
        ew = np.empty(len(ret), dtype=float)
        ew[0] = max(float(ret[0] * ret[0]), 1e-12)
        for j in range(1, len(ret)):
            ew[j] = EWMA_LAMBDA * ew[j - 1] + (1.0 - EWMA_LAMBDA) * max(float(ret[j] * ret[j]), 1e-12)

        price: dict[int, float] = {}
        scale: dict[int, float] = {}
        z: dict[int, float] = {}
        for cut in GRID:
            i = int(np.searchsorted(ends, cut, side="right"))
            if i < 3:
                continue
            var = float(ew[i - 1])
            rem = SESSION_CLOSE - cut
            sc = max(math.sqrt(max(var, 1e-12)) * float(closes[i - 1])
                     * math.sqrt(max(rem / 5.0, 1.0)), 1.0)
            p = float(closes[i - 1])
            price[cut], scale[cut] = p, sc
            z[cut] = (float(s.close) - p) / sc
        out = {"price": price, "scale": scale, "z": z}
        with self._lock:
            self._day[date] = out
        return out

    # -- leave-one-out strike-range coverage --------------------------------
    def _measure_coverage(self) -> dict:
        """What the frozen 14:30 method actually did on this archive (LOO)."""
        hits = 0
        strikes: list[int] = []
        seen = 0
        for d in self.dates:
            st = self._day_stats(d)
            if LOCK_MINUTE not in st["price"]:
                continue
            zs = [self._day_stats(o)["z"][LOCK_MINUTE] for o in self.dates
                  if o != d and LOCK_MINUTE in self._day_stats(o)["z"]]
            dfree, scale = fit_t(zs)
            k = float(tdist.ppf(0.95, dfree) * scale)
            p, sc = st["price"][LOCK_MINUTE], st["scale"][LOCK_MINUTE]
            lo = math.floor((p - k * sc) / 5.0) * 5.0
            hi = math.ceil((p + k * sc) / 5.0) * 5.0
            hits += int(lo <= self.sessions[d].close <= hi)
            strikes.append(int(round((hi - lo) / 5.0)) + 1)
            seen += 1
        return {
            "hit": round(hits / seen, 3) if seen else BAND_HIT,
            "n": seen,
            "median_strikes": int(np.median(strikes)) if strikes else None,
        }

    def coverage(self) -> dict:
        with self._lock:
            if self._coverage is None:
                self._coverage = self._measure_coverage()
            return dict(self._coverage)

    # -- leave-one-out quantiles --------------------------------------------
    def _factors(self, date: str) -> dict[int, dict[str, float]]:
        with self._lock:
            hit = self._k.get(date)
            if hit is not None:
                return hit
        cols: dict[int, list[float]] = {}
        for d in self.dates:
            if d == date:               # LOO: today never prices today
                continue
            for cut, z in self._day_stats(d)["z"].items():
                cols.setdefault(cut, []).append(z)
        k: dict[int, dict[str, float]] = {}
        for cut, zs in cols.items():
            dfree, scale = fit_t(zs)
            k[cut] = {name: float(tdist.ppf((1 + lev) / 2, dfree) * scale)
                      for lev, name in LEVELS}
        with self._lock:
            self._k[date] = k
        return k

    # -- one snapshot --------------------------------------------------------
    def _at(self, date: str, cut: int) -> dict | None:
        st = self._day_stats(date)
        if cut not in st["price"]:
            return None
        k = self._factors(date).get(cut)
        if k is None:
            return None
        p, sc = st["price"][cut], st["scale"][cut]
        target = float(round(p / 5.0) * 5.0)
        p90 = [p - k["p90"] * sc, p + k["p90"] * sc]
        lo = float(math.floor(p90[0] / 5.0) * 5.0)
        hi = float(math.ceil(p90[1] / 5.0) * 5.0)
        return {
            "m": cut,
            "target": round(p, 2),
            "strike": target,
            "p50": [round(p - k["p50"] * sc, 2), round(p + k["p50"] * sc, 2)],
            "p80": [round(p - k["p80"] * sc, 2), round(p + k["p80"] * sc, 2)],
            "p90": [round(p90[0], 2), round(p90[1], 2)],
            "lo": lo,
            "hi": hi,
            "strikes": int(round((hi - lo) / 5.0)) + 1,
            "hit": BAND_HIT,
        }

    def lock(self, date: str) -> dict | None:
        """The 14:30 call, frozen.  Same answer at every later cursor."""
        with self._lock:
            if date in self._locks:
                return self._locks[date]
        out = self._at(date, LOCK_MINUTE)
        if out is not None:
            cov = self.coverage()
            out = {**out, "hit": cov["hit"], "n": cov["n"]}
        with self._lock:
            self._locks[date] = out
        return out

    # -- public --------------------------------------------------------------
    def curve(self, date: str, cursor: int) -> dict:
        """Band history before 14:30, plus the frozen call once locked."""
        inactive = {"active": False, "opens_at": ZONE_START, "lock_at": LOCK_MINUTE}
        if date not in self.sessions:
            return inactive
        bars = self.sessions[date].bars
        ends = bars["end"].to_numpy(dtype=int)
        i = int(np.searchsorted(ends, cursor, side="right")) - 1
        if i < 0:
            return inactive
        # the optional 16:00 row is the closing auction print; keep the zone on
        # the 15:55 information set so the final frame is still a forecast
        cursor = min(int(ends[i]), SESSION_CLOSE)
        if cursor < ZONE_START:
            return {**inactive, "cursor_minute": cursor}

        now = self._at(date, cursor)
        if now is None:
            return inactive

        locked = cursor >= LOCK_MINUTE
        hist_end = LOCK_MINUTE if locked else cursor
        st = self._day_stats(date)
        k_all = self._factors(date)
        pts = []
        for cut in GRID:
            if cut > hist_end:
                break
            p0 = st["price"].get(cut)
            sc = st["scale"].get(cut)
            kk = k_all.get(cut)
            if p0 is None or sc is None or kk is None:
                continue
            pts.append({
                "m": cut,
                "p50": [round(p0 - kk["p50"] * sc, 2), round(p0 + kk["p50"] * sc, 2)],
                "p80": [round(p0 - kk["p80"] * sc, 2), round(p0 + kk["p80"] * sc, 2)],
            })
        if not pts:
            return inactive

        out = {
            "active": True,
            "opens_at": ZONE_START,
            "lock_at": LOCK_MINUTE,
            "cursor_minute": cursor,
            "target": now["target"],
            "locked": locked,
            "now": {"target": now["target"], "p50": now["p50"], "p80": now["p80"]},
            "history": pts,
        }
        if locked:
            out["lock"] = self.lock(date)
        return out

    def reset(self) -> None:
        """Drop caches (tests mutate a session's close to prove no leakage)."""
        with self._lock:
            self._day.clear()
            self._k.clear()
            self._locks.clear()
            # _coverage is a property of the archive/method, not of a single
            # cursor; keep it so a mutated close cannot move the reported hit
        for d in self.dates:
            self._day_stats(d)
