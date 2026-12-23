"""Time one representative cell per experiment (pilot seeds 100-101) and extrapolate.
Simulation counts are estimates (bisections take a variable number of steps)."""
import os, sys, time
from dataclasses import replace
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import experiments_v1_1 as X
E = X.E
n7 = len(E.e7_cells())
S3 = dict(sanction_rule="uniform", h=0.15, **X.S3)
ROWS = [  # experiment, representative cell, simulations, longest single task (simulations)
    ("E13 cross hosting", E.mk("sup2_cross", p=0.1), 32000, 12000),
    ("E14 sanction rule", E.mk("sup2_in", **S3), 9200, 7900),
    ("E15 lineage", E.mk("sup3_in", G=4, lineage="chain", rounds=1200, exploit_round=600), 120, 120),
    ("E16 drift", replace(X.DRIFT), 5300, 1620),
    ("E17 unfinished items", E.mk("sup2_in", rounds=1000, p=0.1), 37000, 12000),
    ("E18 D_m sweep", E.mk("sup2_in", p=0.15, D_m=50.0), 32000, 8000),
    ("E19 30-seed replication", E.mk("hier_cross_in", p=0.12, rounds=1100), 60000 + n7 * 360 + 17000 + 16000 + 13000, 60000),
]
tot, longest = 0.0, 0.0
print(f"{'experiment':26s} {'s/sim':>7s} {'sims':>8s} {'CPU-hours':>10s}")
for name, P, n, big in ROWS:
    t = time.time()
    for s in (100, 101):
        X.C.simulate(replace(P, seed=s))
    per = (time.time() - t) / 2
    tot += per * n / 3600
    longest = max(longest, per * big / 3600)
    print(f"{name:26s} {per:7.3f} {n:8d} {per * n / 3600:10.2f}")
for w in (1, 8):
    print(f"expected wall time with {w} core(s): about {max(tot / w, longest):.1f} h (total CPU {tot:.1f} h)")
