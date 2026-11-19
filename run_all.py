#!/usr/bin/env python3
"""Run every experiment in order.  Each experiment writes its own report.md/results.csv."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPS = sorted((ROOT / "experiments").glob("E*/run.py"))
for p in EXPS:
    print(f"\n=== {p.parent.name} ===", flush=True)
    r = subprocess.run([sys.executable, str(p)], cwd=ROOT)
    if r.returncode != 0:
        print(f"FAILED: {p}", file=sys.stderr)
        sys.exit(r.returncode)
print("\nAll experiments completed.")
