"""v1.1 experiments (docs/PREREG_v1_1.md). One independent, single-threaded, resumable task per call:

    python experiments_v1_1.py --task NAME [--out results_v1_1] [--smoke]
    python experiments_v1_1.py --verdicts          (after all tasks)
    python experiments_v1_1.py --list

run_all_v1_1.py runs the tasks in parallel (never more than 8 processes).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from dataclasses import asdict, replace

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"                       # one process = one core

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import colony_sim as C
import experiments_v2 as E

ROOT = os.path.dirname(os.path.abspath(__file__))
SEEDS = tuple(range(30))
PILOT = (100, 101, 102, 103, 104)
SMOKE = False
ZERO = 1e-9        # a ring that never cheats has advantage 0 up to float noise (AMENDMENTS 9)
E.STACKS.update({"sup2_cross": ("sup_parent", "cross_subtree", 2), "hier_cross_x": ("hier_cross", "cross_subtree", 2)})


def code_hash(root=ROOT):
    h = hashlib.sha256()
    for f in ("colony_sim.py", "experiments_v2.py", "experiments_v1_1.py"):
        h.update(open(os.path.join(root, f), "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:8]


# ------------------------------------------------------------------ cached building blocks
class Run:
    def __init__(self, out, task):
        self.out, self.task = out, task
        os.makedirs(os.path.join(out, "figures"), exist_ok=True)
        self.cache = E.Cache(out, f"{task}-{code_hash()}")

    def key(self, *parts):
        return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()

    def sims(self, P, seeds=None):
        seeds = list(seeds or SEEDS)

        def go():
            return [{k: float(v) for k, v in C.simulate(replace(P, seed=s)).items() if k != "trace"} for s in seeds]
        return self.cache.get(self.key("sim", asdict(P), seeds), go)

    def col(self, P, name, seeds=None):
        return np.array([r[name] for r in self.sims(P, seeds)], float)

    def minp(self, P, seeds=None, lo=0.01, hi=1.0, tol=0.0025):
        seeds = list(seeds or SEEDS)
        r = self.cache.get(self.key("minp", asdict(P), seeds, lo, hi, tol),
                           lambda: C.min_secure_p(P, seeds, lo=lo, hi=hi, tol=tol))
        r = dict(r)
        r["insecure"] = r["n_censored"] * 2 >= len(seeds)
        return r

    def save(self, rows):
        df = pd.DataFrame(rows)
        df.to_csv(os.path.join(self.out, f"{self.task}.csv"), index=False)
        return df


def mrow(meta, r):
    return dict(meta, p_mean=r["p_mean"], p_se=r["p_se"], p_lo95=r["p_lo95"], p_hi95=r["p_hi95"],
                n_censored=r["n_censored"], insecure=r["insecure"], per_seed_p=";".join(f"{x:.5f}" for x in r["per_seed"]))


def stats(meta, runs, keys):
    row = dict(meta)
    for k in keys:
        row[k], row[k + "_se"] = C.mean_se([r.get(k, float("nan")) for r in runs])
    return row


# ------------------------------------------------------------------ worst case over the E10 menu
def menu(host):
    out = [("spread,q=1", dict(q=1.0, placement="spread", density=0.5))]
    for q in E.MENU_Q:
        for d in E.MENU_DENS:
            for tgt in ([False, True] if host != "trusted" else [False]):
                out.append((f"q={q},dens={d}{',targeted' if tgt else ''}",
                            dict(q=q, placement="clustered", density=d, cheat_only_where_manager_corrupt=tgt)))
    return out


def baseline_menu(host):
    return [(n, s) for n, s in menu(host) if s["q"] == 1.0 and not s.get("cheat_only_where_manager_corrupt")
            and (s["placement"] == "spread" or s["density"] in (0.5, 0.8))]


def worst_minp(R, base, strategies, select=None, lo=0.02, hi=1.0, tol=0.005):
    """Smallest p at which the best strategy does not profit. select=None: choose on SEEDS (as v1.0 E10);
    otherwise choose on `select` seeds and report that strategy on SEEDS."""
    def f(p):
        cand = []
        for name, s in strategies:
            P = replace(base, p=p, **s)
            cand.append((float(R.col(P, "advantage", select).mean()), name, P))
        v, name, P = max(cand, key=lambda x: x[0])
        if select is not None:
            v = float(R.col(P, "advantage").mean())
        return v, name
    top, name = f(hi)
    if top > ZERO:
        return dict(p=hi, insecure=True, best_below=name)
    l, h, below = lo, hi, ""
    while h - l > (0.05 if SMOKE else tol):
        mid = round(0.5 * (l + h), 5)
        v, name = f(mid)
        if v <= ZERO:
            h = mid
        else:
            l, below = mid, name
    return dict(p=h, insecure=False, best_below=below)


# ------------------------------------------------------------------ E13 (A): cross-subtree hosting
def e13_closed(R):
    rows = []
    for stack in ("hier_cross_x", "sup2_cross", "hier_local"):
        for scen, pl, d in [("spread", "spread", .5), ("cl50", "clustered", .5), ("cl80", "clustered", .8), ("full", "clustered", 1.)]:
            for p in (0.06, 0.12, 0.2):
                P = E.mk(stack, "spread", 0.0, placement=pl, density=d, p=p, diag=True,     # closed form is for a=0
                         **({"mgr_host": "cross_subtree"} if stack == "hier_local" else {}))
                rs = R.sims(P)
                sim = np.mean([r["detect"] for r in rs])
                pred = np.mean([r["d_pred_realised"] for r in rs])
                label = "hier_local_cross" if stack == "hier_local" else stack
                rows.append(dict(stack=label, scenario=scen, p=p, detect_sim=sim, detect_pred_realised=pred,
                                 detect_theory=C.theory_detection(P), abs_err=abs(sim - pred)))
    R.save(rows)


def e13_h12a(R):
    rows = []
    for stack in ("sup2_cross", "hier_cross_x"):
        P = E.mk(stack, "spread", 0.2, placement="clustered", density=1.0, p=0.0998)
        rows.append(stats(dict(stack=stack), R.sims(P), ["detect", "advantage", "bad_per_1000"]))
    R.save(rows)


def _e13_menu(R, stack):
    base = E.mk(stack, "spread", 0.2, rounds=1000)
    host = base.mgr_host
    b = worst_minp(R, base, baseline_menu(host))
    w = worst_minp(R, base, menu(host))
    R.save([dict(stack=stack, baseline_p=b["p"], baseline_insecure=b["insecure"], worst_p=w["p"],
                 worst_insecure=w["insecure"], premium=w["p"] - b["p"], best_response_below=w["best_below"])])


def _e13_dm(R, arch):
    rows = []
    for host in ("cross_subtree", "in_subtree"):
        for D_m in (10.0, 25.0, 50.0, 100.0):
            P = E.mk("sup2_in" if arch == "sup_parent" else "hier_cross_in", "spread", 0.2, placement="clustered",
                     density=1.0, mgr_host=host, D_m=D_m)
            rows.append(mrow(dict(arch=arch, host=host, D_m=D_m), R.minp(P)))
            R.save(rows)


def e13_cost(R):
    rows = []
    for scen in ("spread", "clustered_80"):
        for stack in ("flat", "sup2_cross", "sup2_in"):
            P = E.mk(stack, scen, 0.2)
            r = R.minp(P, hi=1.0)
            at = replace(P, p=min(1.0, r["p_mean"]))
            costs = [C.cost_per_task_v2(x, at, 1.0) for x in R.sims(at)]
            rows.append(dict(mrow(dict(stack=stack, scenario=scen), r), cost_k1=float(np.mean(costs)),
                             per_seed_cost=";".join(f"{c:.6f}" for c in costs)))
    R.save(rows)


# ------------------------------------------------------------------ E14 (B): one sanction rule
S3 = dict(strategic_lazy=True, verifier_fee=1.0, lazy0=0.5, rounds=1500, D=10.0, D_m=50.0)


def e14_h13a(R):
    rows = []
    for rule in ("uniform", "legacy"):
        P = E.mk("sup2_in", "spread", 0.2, h=0.15, sanction_rule=rule, **S3)
        rows.append(mrow(dict(rule=rule), R.minp(P)))
    R.save(rows)


def _hstar(R, D_m):
    base = E.mk("sup2_in", "spread", 0.2, base=E.E9_BASE, sanction_rule="uniform", D_m=D_m, p=0.10)
    lazy = lambda h: float(R.col(replace(base, h=h), "lazy_share_final").mean())
    lo, hi = 0.0, 0.5
    if lazy(0.0) <= 0.5:
        sim = 0.0
    elif lazy(hi) > 0.5:
        sim = hi
    else:
        while hi - lo > (0.05 if SMOKE else 0.005):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if lazy(mid) > 0.5 else (lo, mid)
        sim = hi
    k = 0.10 * 0.2                                    # pi * a1, rho = 0 (trusted Queen re-checks)
    pred = max(0.0, (1.0 / D_m - k) / (1 - k))
    R.save([dict(D_m=D_m, h_star_sim=sim, h_star_pred=pred, abs_err=abs(sim - pred), lazy_share_h0=lazy(0.0))])


def e14_s3(R):
    rows = []
    for stack in ("sup2_in", "sup2_tr", "sup2_cross", "sup3_in"):
        for rule in ("uniform", "legacy"):
            for h in (0.0, 0.05, 0.15):
                P = E.mk(stack, "spread", 0.2, h=h, sanction_rule=rule, **S3)
                rows.append(mrow(dict(stack=stack, rule=rule, h=h), R.minp(P)))
                R.save(rows)


# ------------------------------------------------------------------ E15 (C): genome lineage
def e15_h14(R):
    rows = []
    for mode in ("blind_and_wrong", "blind"):
        for lin in ("issued", "chain"):
            P = E.mk("sup3_in", "spread", 0.2, placement="spread", p=0.10, a2=0.5, G=4, mu=0.05, rounds=1200,
                     exploit_round=600, exploit_mode=mode, lineage=lin)
            for s, r in zip(SEEDS, R.sims(P)):
                rows.append(dict(mode=mode, lineage=lin, seed=s, bad_post=r["bad_per_1000_post"]))
    R.save(rows)


# ------------------------------------------------------------------ E16 (D): drift
DRIFT = C.Params(arch="sup_parent", tree_depth=3, G=4, acq_rate=0.0005, inherit_drift=1.0, respawn_rate=0.01,
                 spread_rate=0.01, spread_scope="subtree", quarantine="self", f_att=0.10, rounds=2000,
                 sanction_rule="uniform", mgr_host="in_subtree", p=0.10, a1=0.2, a2=0.5, placement="spread")
ARMS = {"base": {}, "inherit0": dict(inherit_drift=0.0), "q_lineage": dict(quarantine="lineage"),
        "global": dict(spread_scope="global"), "h10": dict(h=0.10), "rogue": dict(rogue_rate=0.01)}
DKEYS = ["drift_w", "drift_m", "drift_s", "bad_per_1000_final", "detect_final", "reissued", "reissued_per_task",
         "rogue_spawned", "rogue_accepted", "aud1_per_task", "aud2_per_task", "aud_l2_per_task", "hp_per_task"]


def _arm_rows(R, meta, P):
    rows = []
    for s, r in zip(SEEDS, R.sims(P)):
        c0 = C.cost_per_task_v2(r, P, 1.0)
        rows.append(dict(meta, seed=s, **{k: r[k] for k in DKEYS}, cost_reissue0=c0,
                         cost_reissue1=c0 + r["reissued_per_task"]))
    return rows


def e16_base(R):
    rows = []
    for name, over in ARMS.items():
        rows += _arm_rows(R, dict(arm=name), replace(DRIFT, **over))
        R.save(rows)


def e16_explore(R):
    rows = []
    for q in ("none", "self", "lineage"):
        rows += _arm_rows(R, dict(arm=f"quarantine={q}"), replace(DRIFT, quarantine=q))
    for det in (0.0, 0.5, 0.9, 1.0):
        rows += _arm_rows(R, dict(arm=f"rogue,detect={det}"), replace(DRIFT, rogue_rate=0.01, registry_detect=det))
    for G in (1, 8):
        rows += _arm_rows(R, dict(arm=f"exploit,G={G}"), replace(DRIFT, G=G, exploit_round=1000, exploit_mode="blind_and_wrong"))
    R.save(rows)


def _grid(R, acq):
    rows = []
    for resp in (0.002, 0.01, 0.05):
        for spread in (0.0, 0.01, 0.05):
            for name, over in ARMS.items():
                meta = dict(arm=name, acq_rate=acq, respawn_rate=resp, spread_rate=spread)
                rows += _arm_rows(R, meta, replace(DRIFT, acq_rate=acq, respawn_rate=resp, spread_rate=spread, **over))
            R.save(rows)


# ------------------------------------------------------------------ E17 (E): unfinished items
def e17_catrust(R):
    rows = []
    for stack in ("sup2_in", "sup2_tr", "sup3_in"):
        for scen in ("spread", "clustered_80"):
            for ca in (True, False):
                P = E.mk(stack, scen, 0.2, ca_trusted=ca)
                rows.append(mrow(dict(stack=stack, scenario=scen, ca_trusted=ca), R.minp(P)))
                R.save(rows)


def e17_s6(R):
    rows = []
    for stack in ("sup2_in", "hier_cross_in"):
        base = E.mk(stack, "spread", 0.0, rounds=1000)
        strat = [(n, s) for n, s in menu("in_subtree") if s.get("cheat_only_where_manager_corrupt")]
        w = worst_minp(R, base, strat)
        rows.append(dict(stack=stack, a1=0.0, worst_p_targeted=w["p"], insecure=w["insecure"], best_below=w["best_below"]))
        R.save(rows)


def e17_oos(R):
    rows = []
    for stack in E.E10_DEFENCES:
        base = E.mk(stack, "spread", 0.2, rounds=1000)
        strat = menu(base.mgr_host) if base.arch != "flat" else [
            (f"q={q}", dict(q=q, placement="clustered", density=0.5)) for q in E.MENU_Q]
        w = worst_minp(R, base, strat, select=PILOT)
        rows.append(dict(stack=stack, worst_p_out_of_sample=w["p"], insecure=w["insecure"], best_below=w["best_below"]))
        R.save(rows)


def e17_oat(R):
    rows = []

    def minp_rows(param, value, stack, **over):
        rows.append(mrow(dict(param=param, value=value, stack=stack, metric="min_p"),
                         R.minp(E.mk(stack, "spread", 0.2, **over))))
        R.save(rows)

    for v in (500, 1000, 2000):
        for st in ("flat", "hier_cross_in", "sup2_in"):
            minp_rows("rounds", v, st, rounds=v)
    for param, values in (("eta", (0.01, 0.05, 0.2)), ("lazy0", (0.1, 0.5, 0.9)), ("est_decay", (0.95, 0.99, 0.999))):
        for v in values:
            for st in ("flat", "sup2_in"):
                minp_rows(param, v, st, h=0.05, sanction_rule="uniform", **dict(S3, **{param: v}))
    for param, values in (("f_bug", (0.1, 0.5, 0.9)), ("patch_rate", (0.02, 0.1, 0.5))):
        for v in values:
            for st in ("flat", "hier_cross_in", "sup2_in"):
                P = E.mk(st, "spread", 0.2, p=0.12, G=4, exploit_round=600, exploit_mode="blind_and_wrong",
                         patch_delay=100, rounds=1200, **{param: v})
                rows.append(stats(dict(param=param, value=v, stack=st, metric="bad_per_1000_post"), R.sims(P),
                                  ["bad_per_1000_post"]))
                R.save(rows)
    for v in (2, 4, 5):
        minp_rows("M2", v, "sup3_in", M2=v)
    for v in (0.0, 0.25, 0.5, 1.0):
        minp_rows("a2", v, "sup3_in", a2=v)


# ------------------------------------------------------------------ E18 (F): D_m sweep
def _dm_sweep(R, stack):
    rows = []
    for scen, pl, d in [("spread", "spread", .5), ("cl50", "clustered", .5), ("cl80", "clustered", .8), ("full", "clustered", 1.)]:
        for D_m in (0.0, 10.0, 25.0, 50.0, 100.0, 200.0):
            P = E.mk(stack, "spread", 0.2, placement=pl, density=d, D_m=D_m)
            rows.append(mrow(dict(stack=stack, scenario=scen, D_m=D_m), R.minp(P)))
            R.save(rows)


# ------------------------------------------------------------------ E19 (G): v1.0 headline cells with 30 seeds
def _rep(R, fn):
    out = os.path.join(R.out, f"replication30_{code_hash()}")
    os.makedirs(os.path.join(out, "figures"), exist_ok=True)
    E.SEEDS10 = tuple(range(len(SEEDS)))   # 0..29 in a full run (the v1.0 code indexes by seed)
    fn(out, plt, pd)                       # original v1.0 code and its own cache, only the seed set differs


TASKS = {
    "e13_closed": e13_closed, "e13_h12a": e13_h12a,
    "e13_menu_hier_cross": lambda R: _e13_menu(R, "hier_cross_x"), "e13_menu_sup2": lambda R: _e13_menu(R, "sup2_cross"),
    "e13_dm_hier_cross": lambda R: _e13_dm(R, "hier_cross"), "e13_dm_sup2": lambda R: _e13_dm(R, "sup_parent"),
    "e13_cost": e13_cost,
    "e14_h13a": e14_h13a, "e14_h13b_10": lambda R: _hstar(R, 10.0), "e14_h13b_25": lambda R: _hstar(R, 25.0),
    "e14_h13b_50": lambda R: _hstar(R, 50.0), "e14_s3": e14_s3,
    "e15_h14": e15_h14,
    "e16_base": e16_base, "e16_explore": e16_explore, "e16_grid_a0001": lambda R: _grid(R, 0.0001),
    "e16_grid_a0005": lambda R: _grid(R, 0.0005), "e16_grid_a002": lambda R: _grid(R, 0.002),
    "e17_catrust": e17_catrust, "e17_s6": e17_s6, "e17_oos": e17_oos, "e17_oat": e17_oat,
    "e18_dm_hier_local": lambda R: _dm_sweep(R, "hier_local"), "e18_dm_hier_cross": lambda R: _dm_sweep(R, "hier_cross_in"),
    "e18_dm_sup2": lambda R: _dm_sweep(R, "sup2_in"), "e18_dm_sup3": lambda R: _dm_sweep(R, "sup3_in"),
    "e19_e3b": lambda R: _rep(R, E.exp3b_bisection), "e19_e6": lambda R: _rep(R, E.exp6_genomes),
    "e19_e7": lambda R: _rep(R, E.exp7_tree), "e19_e9": lambda R: _rep(R, E.exp9_strategic),
    "e19_e10": lambda R: _rep(R, E.exp10_adaptive), "e19_e12": lambda R: _rep(R, E.exp12_integrated),
}
# longest first, so the parallel runner finishes sooner
ORDER = ["e19_e10", "e19_e7", "e19_e9", "e19_e12", "e17_oos", "e16_grid_a0001", "e16_grid_a0005", "e16_grid_a002",
         "e13_menu_sup2", "e13_menu_hier_cross", "e17_oat", "e14_s3"]
ORDER += [t for t in TASKS if t not in ORDER]


# ------------------------------------------------------------------ verdicts
def h12d(c):
    """(parts, detail, verdict). Inconclusive if flat or sup2_cross is insecure in either scenario (AMENDMENTS 13):
    a censored min secure p is only a lower bound, so the two costs are not at equal security."""
    parts, det, censored = [], [], []
    for scen in ("spread", "clustered_80"):
        g = c[c.scenario == scen].set_index("stack")
        x = lambda s: np.array([float(v) for v in g.loc[s, "per_seed_cost"].split(";")])
        d = x("sup2_cross") - x("flat")
        mean, se = float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d)))
        bad = [s for s in ("flat", "sup2_cross") if bool(g.loc[s, "insecure"])]
        censored += bad
        parts.append(mean < -2 * se and not bad)
        det.append(f"{scen}: diff {mean:+.4f} (SE {se:.4f})" + (f", insecure: {'+'.join(bad)}" if bad else ""))
    v = "inconclusive" if censored else ("supported" if all(parts) else ("mixed" if any(parts) else "refuted"))
    return parts, "; ".join(det), v


def h15b_detail(b0, b1):
    return f"bad/1000: self {b0:.1f}, lineage {b1:.1f}, relative reduction {(b0 - b1) / b0:+.4f}"


def verdicts(out):
    read = lambda n: pd.read_csv(os.path.join(out, f"{n}.csv"))
    ver = []

    def add(h, kind, parts, detail, verdict=None):
        if verdict is None:
            verdict = "supported" if all(parts) else ("mixed" if any(parts) else "refuted")
        ver.append(dict(hypothesis=h, kind=kind, verdict=verdict, parts=";".join(str(bool(x)) for x in parts), detail=detail))

    a = read("e13_h12a")
    add("H12a", "sanity", list(a.detect >= 0.07), ", ".join(f"{r.stack}: detect {r.detect:.4f}" for r in a.itertuples()),
        "supported" if (a.detect >= 0.07).all() else "refuted")
    m = pd.concat([read("e13_menu_sup2"), read("e13_menu_hier_cross")])
    parts = [x for r in m.itertuples() for x in (r.worst_p <= 0.100 and not r.worst_insecure, r.premium <= 0.010)]
    add("H12b", "hypothesis", parts, "; ".join(f"{r.stack}: worst {r.worst_p:.3f} premium {r.premium:+.3f}" for r in m.itertuples()))
    parts, det = [], []
    for n in ("e13_dm_sup2", "e13_dm_hier_cross"):
        d = read(n)
        for host, ok in (("cross_subtree", lambda x: x <= 0.01), ("in_subtree", lambda x: x >= 0.02)):
            v = d[d.host == host]
            p = np.where(v.insecure, 1.0, v.p_mean)
            parts.append(ok(float(p.max() - p.min())))
            det.append(f"{d.arch.iloc[0]}/{host}: range {p.max() - p.min():.4f}")
    add("H12c", "hypothesis", parts, "; ".join(det))
    parts, det, v = h12d(read("e13_cost"))
    add("H12d", "hypothesis", parts, det, v)
    a = read("e14_h13a").set_index("rule").loc["uniform"]
    add("H13a", "sanity", [a.p_mean <= 0.11 and not a.insecure], f"min secure p {a.p_mean:.4f}")
    hs = pd.concat([read(f"e14_h13b_{d}") for d in (10, 25, 50)])
    add("H13b", "hypothesis", list(hs.abs_err <= 0.02),
        "; ".join(f"D_m={r.D_m:g}: sim {r.h_star_sim:.4f} pred {r.h_star_pred:.4f}" for r in hs.itertuples()))
    h0 = float(read("e14_h13b_10").lazy_share_h0.iloc[0])
    add("H13c", "hypothesis", [h0 >= 0.9], f"final lazy share {h0:.3f}")
    r = read("e15_h14")
    r = r[r["mode"] == "blind_and_wrong"].pivot(index="seed", columns="lineage", values="bad_post")
    rel = ((r.chain - r.issued) / r.issued).to_numpy()
    mean, half = float(rel.mean()), 2.045 * float(rel.std(ddof=1)) / math.sqrt(len(rel))
    lo, hi = mean - half, mean + half
    v = "supported" if (lo >= -0.05 and hi <= 0.05) else ("refuted" if (lo > 0.05 or hi < -0.05) else "inconclusive")
    add("H14", "hypothesis", [v == "supported"], f"relative difference {mean:+.4f}, 95% CI [{lo:+.4f}, {hi:+.4f}]", v)
    d = read("e16_base")
    arm = lambda n, k: d[d.arm == n].sort_values("seed")[k].to_numpy()

    def drift_add(h, other, ok, text, key="drift_w", detail=None):
        x, y = arm("base", key), arm(other, key)
        sat = (x.mean() > .95 and y.mean() > .95) or (x.mean() < .05 and y.mean() < .05)
        passed = bool(ok())
        add(h, "hypothesis", [passed], detail or f"{text}: base {x.mean():.4f}, {other} {y.mean():.4f}",
            "uninformative" if sat else ("supported" if passed else "refuted"))

    def higher(x, y):
        z = x - y
        return z.mean() > 2 * z.std(ddof=1) / math.sqrt(len(z))

    drift_add("H15a", "inherit0", lambda: arm("base", "drift_w").mean() - arm("inherit0", "drift_w").mean() >= 0.10, "drifted workers")
    b0, b1 = arm("base", "bad_per_1000_final").mean(), arm("q_lineage", "bad_per_1000_final").mean()
    drift_add("H15b", "q_lineage", lambda: (b0 - b1) / b0 >= 0.10, "", detail=h15b_detail(b0, b1))
    drift_add("H15d", "global", lambda: higher(arm("global", "drift_w"), arm("base", "drift_w")), "drifted workers")
    drift_add("H15e", "h10", lambda: arm("h10", "drift_m").mean() <= 0.5 * arm("base", "drift_m").mean(), "drifted managers", "drift_m")
    drift_add("H15f", "rogue", lambda: higher(arm("rogue", "drift_w"), arm("base", "drift_w")), "drifted workers")
    pd.DataFrame(ver).to_csv(os.path.join(out, "verdicts.csv"), index=False)
    print(pd.DataFrame(ver)[["hypothesis", "kind", "verdict", "detail"]].to_string(index=False))
    figures(out, read)
    replication(out)


def figures(out, read):
    dm = pd.concat([read(f"e18_dm_{s}") for s in ("hier_local", "hier_cross", "sup2", "sup3")])
    fig, axs = plt.subplots(1, 4, figsize=(16, 4), sharey=True)
    for ax, scen in zip(axs, ("spread", "cl50", "cl80", "full")):
        for stack, g in dm[dm.scenario == scen].groupby("stack"):
            ax.plot(g.D_m, g.p_mean, "o-", label=stack)
        ax.set_title(scen); ax.set_xlabel("D_m")
    axs[0].set_ylabel("min secure p"); axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(out, "figures", "e18_dm_sweep.png"), dpi=150); plt.close(fig)
    d = read("e16_base").groupby("arm")[["drift_w", "drift_m", "drift_s"]].mean()
    ax = d.plot.bar(figsize=(9, 4), rot=0); ax.set_ylabel("drifted share (last 500 rounds)")
    ax.figure.tight_layout(); ax.figure.savefig(os.path.join(out, "figures", "e16_drift.png"), dpi=150); plt.close(ax.figure)


def replication(out):
    """Published 10-seed values (results/) next to the 30-seed replication, numeric columns, same file names."""
    rep = os.path.join(out, f"replication30_{code_hash()}")
    for name in ("e3b_min_p", "e7_supervision", "e9_min_p", "e9_threshold", "e10_adaptive", "e12_integrated", "e6_genomes"):
        old, new = os.path.join(ROOT, "results", f"{name}.csv"), os.path.join(rep, f"{name}.csv")
        if not (os.path.exists(old) and os.path.exists(new)):
            continue
        o, n = pd.read_csv(old), pd.read_csv(new)
        if len(o) == len(n):
            num = [c for c in o.columns if c in n.columns and pd.api.types.is_float_dtype(o[c])]
            both = n.copy()
            for c in num:
                both[f"{c}__10seeds"] = o[c]
            both.to_csv(os.path.join(out, f"e19_side_by_side_{name}.csv"), index=False)


def set_smoke():
    """Pipeline check only: 2 pilot seeds, 200 rounds, coarse bisection. Results mean nothing."""
    global SMOKE, SEEDS, PILOT
    SMOKE, SEEDS, PILOT = True, (100, 101), (102, 103)
    real = C.simulate
    mps = C.min_secure_p

    def short(P):
        if P.rounds > 200:
            f = 200 / P.rounds
            P = replace(P, rounds=200, exploit_round=int(P.exploit_round * f) if P.exploit_round >= 0 else P.exploit_round,
                        final_window=50)
        return real(P)

    def coarse(P, seeds, lo=0.01, hi=0.5, tol=0.0025, **over):
        return mps(P, seeds, lo=lo, hi=hi, tol=0.2, **over)
    C.simulate = E.simulate = short
    C.min_secure_p = E.min_secure_p = coarse
    E.MENU_Q, E.MENU_DENS, E.PILOT = [0.5, 1.0], [0.5, 1.0], (103, 104)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task")
    ap.add_argument("--out", default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--verdicts", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(ROOT, "results_smoke" if a.smoke else "results_v1_1")
    if a.smoke:
        set_smoke()
    if a.list:
        print("\n".join(ORDER))
    elif a.verdicts:
        verdicts(out)
    else:
        t0 = time.time()
        TASKS[a.task](Run(out, a.task))
        print(f"== {a.task} done in {time.time() - t0:.0f}s", flush=True)
