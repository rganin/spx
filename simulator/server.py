#!/usr/bin/env python3
"""SPX butterfly / condor replay simulator — backend.

A dependency-free HTTP server (stdlib only) that replays the archived 5-minute
sessions bar by bar and prices a chosen structure against the historical
distribution of closes.

Design rules
------------
1. No look-ahead.  ``/api/day`` only ever returns bars up to ``cursor``; the
   official close is only released once the replay has reached the last bar.
2. The live quote is deterministic for a given (date, structure, minute), so a
   user cannot re-roll a fill by refreshing.
3. Fair value is *leave-one-out*: when pricing day D, day D's own outcome is
   excluded from the reference distribution.

Run:
    python3 simulator/server.py --port 8765
    python3 simulator/server.py --port 8765 --open
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sqlite3
import sys
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.spxlib import load_sessions, prev_daily_row  # noqa: E402
from forecast import Zone  # noqa: E402

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
DB_PATH = HERE / "trades.db"

OPEN_MINUTE = 570      # 09:30
CLOSE_MINUTE = 960     # 16:00
TICK = 0.05


# --------------------------------------------------------------------------- data
class Book:
    """All archived sessions, pre-indexed for fast 'price at minute' lookups."""

    def __init__(self) -> None:
        sessions = load_sessions()
        self.sessions = {s.date: s for s in sessions}
        self.dates = sorted(self.sessions)
        self.ends: dict[str, np.ndarray] = {}
        self.closes: dict[str, np.ndarray] = {}
        self.bars: dict[str, list[dict]] = {}
        self.official: dict[str, float] = {}
        self.prior: dict[str, dict] = {}
        for d, s in self.sessions.items():
            b = s.bars
            self.ends[d] = b["end"].to_numpy(dtype=int)
            self.closes[d] = b["close"].to_numpy(dtype=float)
            self.bars[d] = [
                {"time": str(r.time), "o": float(r.open), "h": float(r.high),
                 "l": float(r.low), "c": float(r.close),
                 "minute": int(r.minute), "end": int(r.end)}
                for r in b.itertuples()
            ]
            self.official[d] = float(s.close)
            try:
                p = prev_daily_row(d)
                self.prior[d] = {"close": float(p["close"]), "atr": float(p["atr14"]),
                                 "vix": float(p.get("vix", float("nan")))}
            except Exception:
                self.prior[d] = {"close": float("nan"), "atr": float("nan"), "vix": float("nan")}
        self.zone = Zone(sessions)

    def price_at(self, date: str, minute: int) -> float | None:
        ends = self.ends[date]
        i = int(np.searchsorted(ends, minute, side="right")) - 1
        if i < 0:
            return None
        return float(self.closes[date][i])

    def index_at(self, date: str, minute: int) -> int:
        ends = self.ends[date]
        return int(np.searchsorted(ends, minute, side="right")) - 1


BOOK = Book()


# --------------------------------------------------------------------------- payoff
def payoff(kind: str, close: float, center: float, w: float, b: float = 0.0) -> float:
    """Expiration payoff.  butterfly: strikes K-W/K/K+W;  condor: K-a/K-b/K+b/K+a
    where w == a (outer wing), b == plateau half-width, max payoff = a-b."""
    if kind == "bf":
        return max(0.0, w - abs(close - center))
    a, bb = w, b
    m = a - bb
    return max(0.0, min(m, close - (center - a))) - max(0.0, min(m, close - (center + bb)))


def structure_id(kind: str, center: float, w: float, b: float) -> str:
    return f"{kind}:{center:.0f}:{w:g}:{b:g}"


def fair_value(date: str, minute: int, kind: str, center: float, w: float, b: float,
               loo: bool = True) -> tuple[float, int]:
    """Mean historical payoff of the same *relative* structure at the same clock time.

    ``center`` is today's absolute strike, so the offset is ``center - spot_today``
    and each historical session is priced with its own spot plus that same offset.
    """
    spot = BOOK.price_at(date, minute)
    if spot is None:
        return float("nan"), 0
    offset = center - spot
    pays = []
    for d in BOOK.dates:
        if loo and d == date:
            continue
        p = BOOK.price_at(d, minute)
        if p is None:
            continue
        pays.append(payoff(kind, BOOK.official[d], p + offset, w, b))
    if not pays:
        return float("nan"), 0
    return float(np.mean(pays)), len(pays)


# --------------------------------------------------------------------------- market
def _seed(*parts) -> random.Random:
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


class Market:
    """Synthetic quote generator.

    ``mode``:
      fair    - quote == fair value (+ half spread)
      random  - one richness draw per day/structure (N(1, 0.18)) plus a slow
                intraday wobble: this is the realistic test case
      cheap   - permanently 0.75 x fair
      rich    - permanently 1.15 x fair
    """

    _daily: dict[str, float] = {}
    _lock = threading.Lock()

    @classmethod
    def day_richness(cls, date: str, sid: str) -> float:
        key = f"{date}|{sid}"
        with cls._lock:
            if key not in cls._daily:
                cls._daily[key] = max(0.45, min(1.9, _seed("rich", key).gauss(1.0, 0.18)))
            return cls._daily[key]

    @classmethod
    def richness(cls, mode: str, date: str, sid: str, minute: int, custom: float) -> float:
        if mode == "fair":
            return 1.0
        if mode == "cheap":
            return 0.75
        if mode == "rich":
            return 1.15
        if mode == "custom":
            return custom
        base = cls.day_richness(date, sid)
        phase = _seed("phase", date, sid).uniform(0, 2 * math.pi)
        wobble = 1.0 + 0.05 * math.sin(2 * math.pi * minute / 140.0 + phase)
        return base * wobble

    @classmethod
    def quote(cls, mode: str, date: str, sid: str, minute: int, fair: float,
              w: float, custom: float, half_spread: float) -> dict:
        if not np.isfinite(fair):
            return {"quote": None, "richness": None, "half_spread": None}
        r = cls.richness(mode, date, sid, minute, custom)
        # a far-OTM tent with (almost) no fair value should not carry a full spread
        hs = min(half_spread, 0.30 * fair + 0.02)
        raw = max(fair * r + hs, TICK)
        q = math.ceil(raw / TICK) * TICK
        return {"quote": round(q, 2), "richness": round(r, 4),
                "half_spread": round(half_spread, 3)}


def default_half_spread(w: float) -> float:
    return round(0.05 + 0.006 * w, 3)


# --------------------------------------------------------------------------- db
class Store:
    def __init__(self, path: Path) -> None:
        self.lock = threading.Lock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created TEXT, date TEXT, entry_minute INTEGER, entry_time TEXT,
                entry_spot REAL, kind TEXT, center REAL, w REAL, b REAL,
                max_payoff REAL, debit REAL, fair REAL, quote REAL, richness REAL,
                status TEXT, exit_close REAL, payoff REAL, pnl REAL, settled_at TEXT
            )
        """)
        self.conn.commit()

    def add(self, **kw) -> int:
        with self.lock:
            cols = ",".join(kw)
            ph = ",".join("?" for _ in kw)
            cur = self.conn.execute(f"INSERT INTO trades ({cols}) VALUES ({ph})",
                                    tuple(kw.values()))
            self.conn.commit()
            return int(cur.lastrowid)

    def settle(self, tid: int, exit_close: float) -> dict | None:
        with self.lock:
            row = self.conn.execute("SELECT * FROM trades WHERE id=?", (tid,)).fetchone()
            if row is None:
                return None
            pay = payoff(row["kind"], exit_close, row["center"], row["w"], row["b"])
            pnl = pay - row["debit"]
            self.conn.execute(
                "UPDATE trades SET status='settled', exit_close=?, payoff=?, pnl=?, settled_at=? "
                "WHERE id=?", (exit_close, round(pay, 4), round(pnl, 4),
                               datetime.now(timezone.utc).isoformat(timespec="seconds"), tid))
            self.conn.commit()
            return self.get(tid)

    def get(self, tid: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM trades WHERE id=?", (tid,)).fetchone()
        return dict(row) if row else None

    def all(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM trades ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def clear(self) -> None:
        with self.lock:
            self.conn.execute("DELETE FROM trades")
            self.conn.commit()


STORE = Store(DB_PATH)


# --------------------------------------------------------------------------- api
def api_days() -> dict:
    out = []
    for d in BOOK.dates:
        p = BOOK.prior.get(d, {})
        out.append({"date": d, "prior_close": p.get("close"), "prior_atr": p.get("atr"),
                    "bars": len(BOOK.bars[d])})
    return {"days": out}


def api_day(q: dict) -> dict:
    date = q.get("date", [BOOK.dates[-1]])[0]
    if date not in BOOK.bars:
        return {"error": f"unknown date {date}"}
    bars = BOOK.bars[date]
    total = len(bars)
    cursor = max(0, min(int(q.get("cursor", ["0"])[0]), total - 1))
    p = BOOK.prior.get(date, {})
    return {
        "date": date,
        "total": total,
        "cursor": cursor,
        "bars": bars[: cursor + 1],
        "prior_close": p.get("close"),
        "prior_atr": p.get("atr"),
        "spot": bars[cursor]["c"],
        "minute": bars[cursor]["end"],
        "done": cursor >= total - 1,
        "presets": {str(m): BOOK.index_at(date, m) for m in (780, 840, 870, 900, 930)},
        "zone": BOOK.zone.curve(date, bars[cursor]["end"]),
    }


def api_quote(q: dict) -> dict:
    date = q["date"][0]
    minute = int(q["minute"][0])
    kind = q.get("kind", ["bf"])[0]
    center = float(q["center"][0])
    w = float(q.get("w", ["10"])[0])
    b = float(q.get("b", ["0"])[0])
    mode = q.get("mode", ["random"])[0]
    custom = float(q.get("richness", ["1"])[0])
    hs = q.get("half_spread", [None])[0]
    fair, n = fair_value(date, minute, kind, center, w, b)
    sid = structure_id(kind, center, w, b)
    hs = float(hs) if hs not in (None, "", "null") else default_half_spread(w)
    mk = Market.quote(mode, date, sid, minute, fair, w, custom, hs)
    spot = BOOK.price_at(date, minute)
    return {"date": date, "minute": minute, "spot": spot, "kind": kind, "center": center,
            "w": w, "b": b, "fair": None if not np.isfinite(fair) else round(fair, 3),
            "n": n, "quote": mk["quote"], "richness": mk["richness"],
            "half_spread": mk["half_spread"], "max_payoff": (w if kind == "bf" else w - b)}


def api_open(body: dict) -> dict:
    date = body["date"]
    minute = int(body["minute"])
    kind = body["kind"]
    center = float(body["center"])
    w = float(body["w"])
    b = float(body.get("b", 0))
    debit = float(body["debit"])
    fair = float(body["fair"]) if body.get("fair") is not None else float("nan")
    spot = BOOK.price_at(date, minute)
    bars = BOOK.bars[date]
    entry_index = BOOK.index_at(date, minute)
    tid = STORE.add(
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        date=date, entry_minute=minute, entry_time=bars[entry_index]["time"],
        entry_spot=spot, kind=kind, center=center, w=w, b=b,
        max_payoff=(w if kind == "bf" else w - b),
        debit=debit, fair=None if not np.isfinite(fair) else round(fair, 4),
        quote=float(body.get("quote", debit)), richness=body.get("richness"),
        status="open", exit_close=None, payoff=None, pnl=None, settled_at=None)
    return {"trade": STORE.get(tid)}


def api_settle_open() -> dict:
    """Settle every open trade at its own session close (used when leaving a day)."""
    out = []
    for row in STORE.all():
        if row["status"] == "open" and row["date"] in BOOK.official:
            out.append(STORE.settle(row["id"], BOOK.official[row["date"]]))
    return {"settled": out}


def api_settle(tid: int, body: dict) -> dict:
    date = body.get("date")
    cursor = int(body.get("cursor", 0))
    if date not in BOOK.bars:
        return {"error": "unknown date"}
    if cursor < len(BOOK.bars[date]) - 1:
        return {"error": "not at the close yet"}
    row = STORE.get(tid)
    if row is None:
        return {"error": "no such trade"}
    if row["status"] == "settled":
        return {"trade": row}
    return {"trade": STORE.settle(tid, BOOK.official[date])}


# --------------------------------------------------------------------------- handler
class Handler(BaseHTTPRequestHandler):
    server_version = "spxsim/1.0"

    def log_message(self, fmt, *args):
        # keep a concise access log; useful when debugging remote access
        try:
            print(f"[{self.address_string()}] {fmt % args}", flush=True)
        except Exception:
            pass

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _file(self, path: Path, ctype: str):
        if not path.exists():
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0))
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/days":
                return self._json(api_days())
            if u.path == "/api/day":
                return self._json(api_day(q))
            if u.path == "/api/quote":
                return self._json(api_quote(q))
            if u.path == "/api/trades":
                return self._json({"trades": STORE.all()})
            if u.path in ("/", "/index.html"):
                return self._file(STATIC / "index.html", "text/html; charset=utf-8")
            if u.path == "/app.js":
                return self._file(STATIC / "app.js", "application/javascript; charset=utf-8")
            if u.path == "/style.css":
                return self._file(STATIC / "style.css", "text/css; charset=utf-8")
            return self.send_error(404)
        except Exception as exc:  # noqa: BLE001
            return self._json({"error": str(exc)}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        body = self._body()
        try:
            if u.path == "/api/trade":
                return self._json(api_open(body))
            if u.path == "/api/trades/settle_open":
                return self._json(api_settle_open())
            if u.path.startswith("/api/trade/") and u.path.endswith("/settle"):
                tid = int(u.path.split("/")[3])
                return self._json(api_settle(tid, body))
            return self.send_error(404)
        except Exception as exc:  # noqa: BLE001
            return self._json({"error": str(exc)}, 500)

    def do_DELETE(self):
        u = urlparse(self.path)
        if u.path == "/api/trades":
            STORE.clear()
            return self._json({"ok": True})
        return self.send_error(404)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()
    url = f"http://{args.host}:{args.port}/"
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"SPX simulator: {url}")
    print(f"  {len(BOOK.dates)} sessions, {BOOK.dates[0]} .. {BOOK.dates[-1]}")
    print("  Ctrl-C to stop")
    if args.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
