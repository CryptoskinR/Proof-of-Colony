"""Completeness check of a results_v1_1 folder:  python tools/check_results_v1_1.py [folder]"""
import glob, os, sys
import pandas as pd
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "results_v1_1")
ROWS = {"e13_closed": 36, "e13_h12a": 2, "e13_menu_hier_cross": 1, "e13_menu_sup2": 1, "e13_dm_hier_cross": 8,
        "e13_dm_sup2": 8, "e13_cost": 6, "e14_h13a": 2, "e14_h13b_10": 1, "e14_h13b_25": 1, "e14_h13b_50": 1, "e14_s3": 24,
        "e15_h14": 120, "e16_base": 180, "e16_explore": 270, "e16_grid_a0001": 1620, "e16_grid_a0005": 1620,
        "e16_grid_a002": 1620, "e17_catrust": 12, "e17_s6": 2, "e17_oos": 6, "e17_oat": 52, "e18_dm_hier_local": 24,
        "e18_dm_hier_cross": 24, "e18_dm_sup2": 24, "e18_dm_sup3": 24, "verdicts": 13}
bad = []
for name, n in ROWS.items():
    f = os.path.join(out, name + ".csv")
    got = len(pd.read_csv(f)) if os.path.exists(f) else None
    if got != n:
        bad.append(f"{name}.csv: expected {n} rows, got {got}")
for name in ("e3b_min_p", "e7_supervision", "e9_min_p", "e9_threshold", "e10_adaptive", "e12_integrated", "e6_genomes"):
    if not glob.glob(os.path.join(out, "replication30_*", name + ".csv")):
        bad.append(f"replication: {name}.csv missing")
    if not os.path.exists(os.path.join(out, f"e19_side_by_side_{name}.csv")):
        bad.append(f"e19_side_by_side_{name}.csv missing")
for f in ("figures/e16_drift.png", "figures/e18_dm_sweep.png", "run_log.txt"):
    if not os.path.exists(os.path.join(out, f)):
        bad.append(f + " missing")
if os.path.exists(os.path.join(out, "e13_closed.csv")):
    worst = pd.read_csv(os.path.join(out, "e13_closed.csv")).abs_err.max()
    print(f"closed form, largest |sim - realised prediction| in detection: {worst:.4f} (target 0.006)")
print("\n".join(bad) if bad else "COMPLETE")
sys.exit(1 if bad else 0)
