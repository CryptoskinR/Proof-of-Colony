"""Backward-compatibility check: legacy configurations must reproduce golden_baseline.json.
Run from the repo root:  python tests/test_regression.py
"""
import json
import math
import os
import sys
from dataclasses import replace

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from colony_sim import Params, simulate  # noqa: E402


def main(tol=1e-12):
    g = json.load(open(os.path.join(ROOT, "golden_baseline.json")))
    bad = 0
    for c in g["configs"]:
        r = simulate(replace(Params(), seed=c["seed"], **c["over"]))
        for k, want in c["result"].items():
            got = r[k]
            if want is None:
                ok = isinstance(got, float) and math.isnan(got)
            else:
                ok = abs(float(got) - want) <= tol
            if not ok:
                bad += 1
                print(f"MISMATCH {c['name']}.{k}: got {got!r}, golden {want!r}")
    print("REGRESSION", "FAILED" if bad else "OK", f"({len(g['configs'])} configs)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
