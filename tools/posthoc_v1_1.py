"""POST-HOC diagnostics (written after the v1.1 results were seen; they change no registered verdict).

    python tools/posthoc_v1_1.py [results_folder]      # writes posthoc_*.csv there; reuses its cache
"""
import os, sys
import numpy as np
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from dataclasses import replace
import experiments_v1_1 as X
C, E = X.C, X.E
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results_v1_1")


def worst(R, base, strat, crit="mean", select=None):
    def f(p):
        cand = [(R.col(replace(base, p=p, **s), "advantage", select).mean(), n, replace(base, p=p, **s)) for n, s in strat]
        _, name, P = max(cand, key=lambda x: x[0])
        a = R.col(P, "advantage")
        se = a.std(ddof=1) / np.sqrt(len(a))
        bad = (a.mean() > X.ZERO) if crit == "mean" else (a.mean() - 2 * se > X.ZERO)
        return bad, (name, float(a.mean()), float(se))
    if f(1.0)[0]:
        return 1.0, f(1.0)[1]
    lo, hi, info = 0.02, 1.0, ("", np.nan, np.nan)
    while hi - lo > 0.005:
        mid = round((lo + hi) / 2, 5)
        bad, i = f(mid)
        if bad:
            lo, info = mid, i
        else:
            hi = mid
    return hi, info


rows = []
for stack, task in (("sup2_cross", "e13_menu_sup2"), ("hier_cross_x", "e13_menu_hier_cross")):
    R = X.Run(out, task)
    base = E.mk(stack, "spread", 0.2, rounds=1000)
    full = X.menu("cross_subtree")
    no_t = [(n, s) for n, s in full if not s.get("cheat_only_where_manager_corrupt")]
    baseline_p = float(pd.read_csv(os.path.join(out, task + ".csv")).baseline_p.iloc[0])
    for label, strat, crit, sel in (("registered", full, "mean", None), ("without targeted", no_t, "mean", None),
                                    ("advantage > 2 SE", full, "2se", None), ("selected on pilot seeds", full, "mean", X.PILOT)):
        p, (name, adv, se) = worst(R, base, strat, crit, sel)
        rows.append(dict(stack=stack, criterion=label, worst_p=p, premium=p - baseline_p, last_profitable=name,
                         advantage=adv, advantage_se=se))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(out, "posthoc_h12b.csv"), index=False)

diag = []
for stack in ("sup2_in", "hier_cross_in"):
    for D_m in (10.0, 100.0):
        P = E.mk(stack, "spread", 0.2, placement="clustered", density=1.0, mgr_host="cross_subtree", D_m=D_m, p=0.09)
        rs = [C.simulate(replace(P, seed=s)) for s in X.SEEDS]
        diag.append(dict(check="D_m under cross hosting", stack=stack, D_m=D_m,
                         advantage=np.mean([r["advantage"] for r in rs]),
                         seeds_with_manager_replacement=sum(r["mgr_replacements"] > 0 for r in rs)))
    P = E.mk(stack, "spread", 0.0, rounds=1000, p=1.0, placement="clustered", density=1.0, q=1.0,
             cheat_only_where_manager_corrupt=True)
    rs = [C.simulate(replace(P, seed=s)) for s in X.SEEDS]
    diag.append(dict(check="S6 targeted, a1=0, p=1", stack=stack, advantage=np.mean([r["advantage"] for r in rs]),
                     bad_per_1000=np.mean([r["bad_per_1000"] for r in rs])))
pd.DataFrame(diag).to_csv(os.path.join(out, "posthoc_checks.csv"), index=False)
print(pd.DataFrame(diag).to_string(index=False))
