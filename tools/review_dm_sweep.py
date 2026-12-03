"""Reviewer's sweep of the manager deposit D_m (see docs/REVIEW.md, addendum).

Setting: arch=hier_cross, in-subtree managers, ring fills whole subtrees (clustered, density 1.0), q=1,
re-check a=0.2, N=600, M=20, 1000 rounds, D=10, everything else default; seeds 200-207.
Writes results/review_dm_sweep.csv (mean and standard error over the 8 seeds). Run from the repo root:
    python tools/review_dm_sweep.py
"""
import csv
import os
import sys
from dataclasses import replace
from statistics import mean, stdev

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from colony_sim import Params, simulate  # noqa: E402

BASE = Params(N=600, M=20, rounds=1000, f_att=0.10, q=1.0, a=0.2, D=10.0,
              placement="clustered", density=1.0, arch="hier_cross")
SEEDS = list(range(200, 208))
DM = (50.0, 25.0, 10.0)
PS = (0.0998, 0.11, 0.12, 0.13, 0.16)


def mse(xs):
    return mean(xs), (stdev(xs) / len(xs) ** 0.5 if len(xs) > 1 else float("nan"))


def main():
    rows = []
    for dm in DM:
        for p in PS:
            runs = [simulate(replace(BASE, p=p, D_m=dm, seed=s)) for s in SEEDS]
            adv, adv_se = mse([r["advantage"] for r in runs])
            det, det_se = mse([r["detect"] for r in runs])
            bad, bad_se = mse([r["bad_per_1000"] for r in runs])
            rep, _ = mse([r["mgr_replacements"] for r in runs])
            rows.append(dict(D_m=dm, p=p, seeds=len(SEEDS), advantage=round(adv, 4), advantage_se=round(adv_se, 4),
                             detect=round(det, 4), detect_se=round(det_se, 4),
                             bad_per_1000=round(bad, 2), bad_per_1000_se=round(bad_se, 2),
                             mgr_replacements=round(rep, 1)))
    out = os.path.join(ROOT, "results", "review_dm_sweep.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
