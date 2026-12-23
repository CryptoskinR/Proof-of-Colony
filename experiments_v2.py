#!/usr/bin/env python3
"""experiments_v2.py - v2 experiments (E0b, E0c, E3b, E6, E7, E8, E9, E10, E11, E12).

CLI (through colony_sim.py):   python colony_sim.py results e6 e7 ...     |    python colony_sim.py results all2
Every experiment writes CSVs (aggregates and, where feasible, per-seed raw rows) to <outdir> and figures to
<outdir>/figures. Results of each (experiment, cell) are cached in <outdir>/.cache/<exp>.jsonl so that an interrupted run
resumes; the cache never changes numbers (every cell is a deterministic function of its parameters and seeds).
Hypotheses, grids and decision rules were fixed in PREREG.md BEFORE these functions were run.
"""
from __future__ import annotations

import json
import math
import os
import time
from dataclasses import replace

import warnings

import numpy as np

import colony_sim as C

warnings.filterwarnings("ignore", category=RuntimeWarning)   # all-NaN slices in nanmean are expected (e.g. no ring)
from colony_sim import INF, Params, avg, cost_per_task_v2, mean_se, min_secure_p, simulate, theory_advantage, theory_detection

SEEDS10 = tuple(range(10))
SEEDS40 = tuple(range(40))
PILOT = (100, 101, 102)
KAPPAS = [0.0, 0.5, 1.0, 2.0, 5.0]

# ----------------------------------------------------------------------------------------------
# stacks and scenarios
# ----------------------------------------------------------------------------------------------
STACKS = {  # name: (arch, mgr_host, tree_depth)
    "flat": ("flat", "in_subtree", 2),
    "hier_local": ("hier_local", "in_subtree", 2),
    "hier_cross_in": ("hier_cross", "in_subtree", 2),
    "hier_cross_tr": ("hier_cross", "trusted", 2),
    "sup2_in": ("sup_parent", "in_subtree", 2),
    "sup2_tr": ("sup_parent", "trusted", 2),
    "sup3_in": ("sup_parent", "in_subtree", 3),
    "sup3_tr": ("sup_parent", "trusted", 3),
}
SCEN = {  # name: (placement, density)
    "spread": ("spread", 0.5),
    "clustered_50": ("clustered", 0.5),
    "clustered_80": ("clustered", 0.8),
}
BASE = Params(N=600, M=20, rounds=1000, f_att=0.10, D=10.0, lam=1.0, q=1.0)


def mk(stack, scen="spread", a1=0.2, base=BASE, **over) -> Params:
    """Params for a stack/scenario. `a1` is the re-check rate: `a` for flat/peer stacks, `a1` for sup_parent
    (depth 3 additionally uses a2 = 0.5, a_direct = 0)."""
    arch, host, depth = STACKS[stack]
    pl, dens = SCEN[scen]
    kw = dict(arch=arch, mgr_host=host, tree_depth=depth, placement=pl, density=dens)
    if arch == "sup_parent":
        kw["a1"] = a1
        if depth == 3:
            kw["a2"] = 0.5
    else:
        kw["a"] = a1
    kw.update(over)
    return replace(base, **kw)


class Cache:
    def __init__(self, outdir, name):
        os.makedirs(f"{outdir}/.cache", exist_ok=True)
        self.path = f"{outdir}/.cache/{name}.jsonl"
        self.d = {}
        if os.path.exists(self.path):
            for line in open(self.path):
                try:
                    r = json.loads(line)
                    self.d[r["k"]] = r["v"]
                except Exception:
                    pass

    def get(self, key, fn):
        if key in self.d:
            return self.d[key]
        v = fn()
        self.d[key] = v
        with open(self.path, "a") as f:
            f.write(json.dumps({"k": key, "v": v}) + "\n")
        return v


def _f(x):
    return float(x) if x is not None else float("nan")


def seed_stats(runs, keys):
    out = {}
    for k in keys:
        m, se = mean_se([r.get(k, float("nan")) for r in runs])
        out[k] = m
        out[k + "_se"] = se
    return out


def cell_at_p(P, p, seeds, **over):
    """Mean results at a given p over seeds (list of per-seed results is returned too)."""
    runs = C.run_seeds(P, seeds, p=p, **over)
    keys = ["detect", "detect_bad", "advantage", "bad_per_1000", "aud1_per_task", "aud2_per_task", "aud_l2_per_task",
            "hp_per_task", "mgr_replacements", "sm_replacements", "rate_honest", "rate_attacker"]
    s = seed_stats(runs, keys)
    res = {k: s[k] for k in keys}
    for k in KAPPAS:
        s[f"cost_k{k}"] = cost_per_task_v2(res, replace(P, p=p), k)
    return s


def minp_cell(P, seeds, lo=0.01, hi=0.5, tol=0.0025):
    """Min secure p (per-seed bisection) + metrics at the mean p; insecure if >= half of the seeds are censored."""
    r = min_secure_p(P, seeds, lo=lo, hi=hi, tol=tol)
    insecure = r["n_censored"] * 2 >= len(seeds)
    out = dict(p_mean=r["p_mean"], p_se=r["p_se"], p_lo95=r["p_lo95"], p_hi95=r["p_hi95"], n_censored=r["n_censored"],
               insecure=bool(insecure), per_seed=[round(x, 5) for x in r["per_seed"]])
    pm = min(hi, r["p_mean"])
    out["at_p"] = cell_at_p(P, pm, seeds)
    return out


def flat_row(prefix, d):
    return {f"{prefix}{k}": v for k, v in d.items()}


def minp_row(meta, c):
    row = dict(meta)
    row.update({k: c[k] for k in ["p_mean", "p_se", "p_lo95", "p_hi95", "n_censored", "insecure"]})
    row["per_seed_p"] = ";".join(str(x) for x in c["per_seed"])
    for k, v in c["at_p"].items():
        row[k] = v if not c["insecure"] or not k.startswith("cost_") else float("nan")
    return row


def _log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ----------------------------------------------------------------------------------------------
# E0b: closed forms (WP0)
# ----------------------------------------------------------------------------------------------
def exp0b_closed_forms(outdir, plt, pd):
    cache = Cache(outdir, "e0b")
    rows, raw = [], []
    settings = []
    for arch in ["hier_local", "hier_cross", "sup_parent"]:
        for host in ["in_subtree", "trusted"]:
            for scen in ["spread", "clustered_50", "clustered_80"]:
                for p in [0.06, 0.12, 0.20]:
                    settings.append((arch, host, scen, p))
    for p in [0.06, 0.12, 0.20]:
        settings.append(("flat", "in_subtree", "spread", p))
    for arch, host, scen, p in settings:
        pl, dens = SCEN[scen]
        P = replace(BASE, arch=arch, mgr_host=host, placement=pl, density=dens, p=p, rounds=1200, a=0.0, diag=True)

        def run():
            rs = [simulate(replace(P, seed=s)) for s in SEEDS40]
            return [dict(seed=s, adv=r["advantage"], det=r["detect"], pred_real=r["adv_pred_realised"],
                         dpred_real=r["d_pred_realised"]) for s, r in zip(SEEDS40, rs)]

        res = cache.get(f"{arch}|{host}|{scen}|{p}", run)
        adv = [r["adv"] for r in res]
        sim, se = mean_se(adv)
        real = float(np.mean([r["pred_real"] for r in res]))
        exp_ = theory_advantage(P)
        rows.append(dict(arch=arch, host=host, scenario=scen, p=p, sim_adv=sim, sim_se=se, pred_expected=exp_,
                         pred_realised=real, err_realised=abs(sim - real), err_expected=abs(sim - exp_),
                         z_expected=(sim - exp_) / se if se else float("nan"),
                         sim_detect=float(np.mean([r["det"] for r in res])), pred_detect=theory_detection(P),
                         pred_detect_realised=float(np.mean([r["dpred_real"] for r in res]))))
        for r in res:
            raw.append(dict(arch=arch, host=host, scenario=scen, p=p, **r))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e0b_closed_form.csv", index=False)
    pd.DataFrame(raw).to_csv(f"{outdir}/e0b_closed_form_raw.csv", index=False)
    trusted_or_flat = (df.host == "trusted") | (df.arch == "flat")
    summ = [
        dict(metric="n_settings", value=len(df)),
        dict(metric="mean_abs_err_realised_prediction", value=df.err_realised.mean()),
        dict(metric="max_abs_err_realised_prediction", value=df.err_realised.max()),
        dict(metric="mean_abs_err_expected_all", value=df.err_expected.mean()),
        dict(metric="mean_abs_err_expected_trusted_or_flat", value=df[trusted_or_flat].err_expected.mean()),
        dict(metric="mean_abs_err_expected_in_subtree_spread", value=df[(df.host == "in_subtree") & (df.arch != "flat") & (df.scenario == "spread")].err_expected.mean()),
        dict(metric="mean_abs_err_expected_in_subtree_clustered", value=df[(df.host == "in_subtree") & (df.arch != "flat") & (df.scenario != "spread")].err_expected.mean()),
        dict(metric="mean_abs_z_expected_in_subtree_clustered", value=df[(df.host == "in_subtree") & (df.arch != "flat") & (df.scenario != "spread")].z_expected.abs().mean()),
    ]
    sp = df[(df.arch == "sup_parent") & (df.host == "trusted") & (df.scenario == "spread")]
    summ.append(dict(metric="sup_parent_trusted_spread_max_abs(detect-p)", value=float((sp.sim_detect - sp.p).abs().max())))
    pd.DataFrame(summ).to_csv(f"{outdir}/e0b_summary.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, col, ttl in [(axs[0], "pred_realised", "realised placement/hosting"), (axs[1], "pred_expected", "expectation over placement")]:
        for host, mk_ in [("in_subtree", "o"), ("trusted", "s")]:
            g = df[df.host == host]
            ax.errorbar(g[col], g.sim_adv, yerr=g.sim_se, fmt=mk_, ms=4, label=host, alpha=.8)
        lim = [df[[col, "sim_adv"]].min().min() - .05, df[[col, "sim_adv"]].max().max() + .05]
        ax.plot(lim, lim, "k-", lw=.8)
        ax.set_xlabel("closed-form advantage"); ax.set_ylabel("simulated advantage (40 seeds)"); ax.set_title(ttl); ax.legend()
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e0b_closed_form.png", dpi=150); plt.close(fig)
    _log(f"E0b done: mean|err| realised {df.err_realised.mean():.4f}; expected(trusted/flat) {df[trusted_or_flat].err_expected.mean():.4f}")
    return df


# ----------------------------------------------------------------------------------------------
# E0c: effect of the quirk fixes (legacy_quirks=False)
# ----------------------------------------------------------------------------------------------
def exp0c_quirks(outdir, plt, pd):
    cache = Cache(outdir, "e0c")
    rows = []
    base5 = Params(N=600, M=20, rounds=1000, f_att=0.10, D=10.0, p=0.10, placement="clustered", density=0.8, churn=0.03)
    for label, arch, host in C.ARCHS:
        for a in [0.0, 0.2]:
            for delay in [0, 20, 50]:
                for q in [True, False]:
                    P = replace(base5, arch=arch, mgr_host=host, a=a, delay=delay, legacy_quirks=q)
                    r = cache.get(f"e5|{label}|{a}|{delay}|{q}", lambda: seed_stats(C.run_seeds(P, SEEDS10), ["detect", "advantage", "bad_per_1000"]))
                    rows.append(dict(kind="E5-type", label=label, a=a, delay=delay, legacy_quirks=q, **r))
    for stack in ["flat", "hier_cross_in", "hier_local"]:
        for delay in [0, 20]:
            for q in [True, False]:
                P = mk(stack, "clustered_80", 0.2, delay=delay, legacy_quirks=q)
                c = cache.get(f"e3|{stack}|{delay}|{q}", lambda: {k: v for k, v in minp_cell(P, SEEDS10, hi=0.5).items() if k != "at_p"})
                rows.append(dict(kind="E3-type min p", label=stack, a=0.2, delay=delay, legacy_quirks=q, p_mean=c["p_mean"], p_se=c["p_se"], n_censored=c["n_censored"]))
    for slash in [False, True]:
        P = Params(N=600, M=20, rounds=1200, f_att=0.10, D=10.0, p=0.15, a=0.2, exploit_round=600, G=4, arch="hier_cross", exploit_mgr_slash=slash)
        r = cache.get(f"q5|{slash}", lambda: seed_stats(C.run_seeds(P, SEEDS10), ["detect_post", "bad_per_1000_post", "rate_honest", "advantage"]))
        rows.append(dict(kind="Q5 exploit_mgr_slash (E4 setting)", label="hier_cross G=4", a=0.2, delay=0, legacy_quirks=True, exploit_mgr_slash=slash, **r))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e0c_quirks.csv", index=False)
    _log("E0c done")
    return df


# ----------------------------------------------------------------------------------------------
# E3b: min secure p by bisection with CIs (WP0)
# ----------------------------------------------------------------------------------------------
E3B_LABELS = [("flat", "flat"), ("hier_local", "hier_local"), ("hier_cross", "hier_cross_in"), ("hier_cross_trusted_mgr", "hier_cross_tr")]


def exp3b_bisection(outdir, plt, pd):
    cache = Cache(outdir, "e3b")
    rows, mono = [], []
    pgrid = [0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.20, 0.25, 0.30, 0.40, 0.50]
    for churn in [0.0, 0.03]:
        for scen in ["spread", "clustered_50", "clustered_80"]:
            for label, stack in E3B_LABELS:
                P = mk(stack, scen, 0.2, churn=churn)
                key = f"{churn}|{scen}|{label}"
                c = cache.get(key, lambda: minp_cell(P, SEEDS10, hi=0.5))
                meta = dict(churn=churn, scenario=scen, label=label)
                row = minp_row(meta, c)
                row["straddles_0.10"] = bool(row["p_lo95"] <= 0.10 <= row["p_hi95"])
                # monotonicity check on a pooled p grid (seed-averaged advantage); count increases beyond 2 SE of the difference
                def mono_run():
                    advs = []
                    for p in pgrid:
                        rr = C.run_seeds(P, SEEDS10, p=p)
                        advs.append([r["advantage"] for r in rr])
                    return advs
                advs = cache.get("mono|" + key, mono_run)
                viol = 0
                for i in range(len(pgrid) - 1):
                    d = np.array(advs[i + 1]) - np.array(advs[i])
                    if d.mean() > 2 * d.std(ddof=1) / math.sqrt(len(d)):
                        viol += 1
                row["monotonicity_violations"] = viol
                rows.append(row)
        _log(f"E3b churn={churn} done")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e3b_min_p.csv", index=False)
    fig, axs = plt.subplots(2, 3, figsize=(13, 6.5), sharey=True)
    for i, churn in enumerate([0.0, 0.03]):
        for j, scen in enumerate(["spread", "clustered_50", "clustered_80"]):
            ax = axs[i, j]
            g = df[(df.churn == churn) & (df.scenario == scen)]
            ax.bar(range(len(g)), g.p_mean, yerr=1.96 * g.p_se, capsize=3, color=["k", "tab:red", "tab:orange", "tab:green"])
            ax.axhline(0.10, color="gray", ls="--", lw=1)
            ax.set_xticks(range(len(g)), [x.replace("hier_cross_trusted_mgr", "cross+trusted") for x in g.label], rotation=20, fontsize=8)
            ax.set_title(f"{scen} | churn {churn}", fontsize=10)
        axs[i, 0].set_ylabel("min secure p (bisection, 10 seeds, 95% CI)")
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e3b_min_p.png", dpi=150); plt.close(fig)
    _log("E3b done")
    return df


# ----------------------------------------------------------------------------------------------
# E6: genome policy x exploit mode x recovery (WP1)
# ----------------------------------------------------------------------------------------------
E6_POLICIES = [("random", 0.05)] + [("inherit", mu) for mu in (0.0, 0.05, 0.2)] + [("diverse", mu) for mu in (0.0, 0.05, 0.2)]
E6_ARCHS = ["flat", "hier_local", "hier_cross"]


def exp6_genomes(outdir, plt, pd):
    cache = Cache(outdir, "e6")
    base = Params(N=600, M=20, rounds=1200, f_att=0.10, D=10.0, p=0.15, a=0.2, exploit_round=600, trace_window=100)
    raw, trs = [], []
    n = 0
    for arch in E6_ARCHS:
        for pol, mu in E6_POLICIES:
            for G in [1, 2, 4, 8]:
                for mode in ["blind", "blind_and_wrong"]:
                    for ring in [True, False]:
                        for patch in [False, True]:
                            P = replace(base, arch=arch, genome_policy=pol, mu=mu, G=G, exploit_mode=mode,
                                        f_att=0.10 if ring else 0.0, patch_delay=100 if patch else INF)
                            key = f"{arch}|{pol}|{mu}|{G}|{mode}|{ring}|{patch}"

                            def run():
                                per, tr = [], {}
                                for s in SEEDS10:
                                    r = simulate(replace(P, seed=s))
                                    t = r.pop("trace")
                                    per.append(dict(seed=s, detect_bad_post=_f(r["detect_bad_post"]), detect_post=_f(r["detect_post"]),
                                                    bad_per_1000_post=_f(r["bad_per_1000_post"]), bad_wrong_per_1000=_f(r["bad_wrong_per_1000"]),
                                                    recovery_time=_f(r["recovery_time"])))
                                    for k, v in t.items():
                                        tr.setdefault(k, []).append([float(x) for x in v])
                                trm = {k: [float(x) for x in np.nanmean(np.array(v), axis=0)] for k, v in tr.items()}
                                return dict(per=per, trace=trm)

                            res = cache.get(key, run)
                            for r in res["per"]:
                                raw.append(dict(arch=arch, policy=pol, mu=mu, G=G, mode=mode, ring=ring, patch=patch, **r))
                            for w in range(len(res["trace"]["detect"])):
                                trs.append(dict(arch=arch, policy=pol, mu=mu, G=G, mode=mode, ring=ring, patch=patch, window=w,
                                                t_end=(w + 1) * 100, **{k: v[w] for k, v in res["trace"].items()}))
                            n += 1
        _log(f"E6 arch {arch} done ({n} configs)")
    raw = pd.DataFrame(raw)
    raw.to_csv(f"{outdir}/e6_raw.csv", index=False)
    pd.DataFrame(trs).to_csv(f"{outdir}/e6_traces.csv", index=False)
    g = raw.groupby(["arch", "policy", "mu", "G", "mode", "ring", "patch"], sort=False)
    agg = g.agg(detect_bad_post=("detect_bad_post", "mean"), detect_bad_post_se=("detect_bad_post", lambda x: x.std(ddof=1) / math.sqrt(x.notna().sum()) if x.notna().sum() > 1 else float("nan")),
                bad_per_1000_post=("bad_per_1000_post", "mean"), bad_per_1000_post_se=("bad_per_1000_post", lambda x: x.std(ddof=1) / math.sqrt(len(x))),
                detect_post=("detect_post", "mean"),
                recovery_time_mean=("recovery_time", "mean"), recovery_reached=("recovery_time", lambda x: int(x.notna().sum()))).reset_index()
    agg.to_csv(f"{outdir}/e6_genomes.csv", index=False)
    ver = e6_verdicts(raw, agg, pd)
    ver.to_csv(f"{outdir}/e6_verdicts.csv", index=False)
    # figures
    tr = pd.DataFrame(trs)
    fig, axs = plt.subplots(2, 3, figsize=(14, 7), sharex=True)
    for j, arch in enumerate(E6_ARCHS):
        for k, (patch, ls) in enumerate([(False, "--"), (True, "-")]):
            for pol, col in [("random", "tab:blue"), ("inherit", "tab:red"), ("diverse", "tab:green")]:
                mu = 0.05
                t = tr[(tr.arch == arch) & (tr.policy == pol) & (tr.mu == mu) & (tr.G == 4) & (tr["mode"] == "blind_and_wrong") & (tr.ring) & (tr.patch == patch)]
                axs[0, j].plot(t.t_end, t.detect, ls, color=col, label=f"{pol}{' + patch' if patch else ''}")
                axs[1, j].plot(t.t_end, 1000 * t.bad_rate, ls, color=col)
        for i in range(2):
            axs[i, j].axvline(600, color="gray", lw=1)
        axs[0, j].set_title(f"{arch}  (G=4, blind_and_wrong, ring on)", fontsize=10)
        axs[1, j].set_xlabel("round (window end)")
    axs[0, 0].set_ylabel("windowed detection of bad events"); axs[1, 0].set_ylabel("bad results per 1000 tasks")
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e6_exploit_recovery.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sub = agg[(agg.G == 4) & (agg["mode"] == "blind") & agg.ring & (~agg.patch) & (agg.mu == 0.05)]
    w = 0.25
    for i, pol in enumerate(["random", "inherit", "diverse"]):
        s = sub[sub.policy == pol].set_index("arch").loc[E6_ARCHS]
        ax.bar(np.arange(3) + (i - 1) * w, s.detect_bad_post, w, yerr=s.detect_bad_post_se, label=pol, capsize=2)
    ax.set_xticks(range(3), E6_ARCHS); ax.set_ylabel("post-exploit detection (G=4, mu=0.05, blind)"); ax.legend()
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e6_policy_detection.png", dpi=150); plt.close(fig)
    _log("E6 done")
    return agg, ver


def _paired(raw, sel_a, sel_b, col):
    """per-seed paired difference mean, se of two selections (dicts of column values)."""
    def pick(sel):
        m = raw
        for k, v in sel.items():
            m = m[m[k] == v]
        return m.sort_values("seed")[col].to_numpy()
    d = pick(sel_a) - pick(sel_b)
    d = d[~np.isnan(d)]
    return float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d))), d


def e6_verdicts(raw, agg, pd):
    rows = []
    col = "detect_bad_post"
    common = dict(G=4, mode="blind", ring=True, patch=False)
    # H6a
    delta = {}
    for arch in E6_ARCHS:
        m, se, d = _paired(raw, dict(arch=arch, policy="inherit", mu=0.05, **common), dict(arch=arch, policy="random", mu=0.05, **common), col)
        delta[arch] = (m, se, d)
    dl = delta["hier_local"]
    gaps = {}
    for other in ["hier_cross", "flat"]:
        dd = dl[2] - delta[other][2]
        gaps[other] = (float(dd.mean()), float(dd.std(ddof=1) / math.sqrt(len(dd))))
    sup_a = dl[0] < 0 and all(gaps[o][0] < -2 * gaps[o][1] for o in gaps)
    rows.append(dict(hypothesis="H6a", verdict="supported" if sup_a else "refuted",
                     detail="; ".join([f"delta_{a}={delta[a][0]:+.4f}±{delta[a][1]:.4f}" for a in E6_ARCHS] +
                                      [f"local-minus-{o}={gaps[o][0]:+.4f}±{gaps[o][1]:.4f}" for o in gaps])))
    # H6b
    worst = None
    for arch in E6_ARCHS:
        for G in [2, 4, 8]:
            c = dict(G=G, mode="blind", ring=True, patch=False)
            dv = raw[(raw.arch == arch) & (raw.policy == "diverse") & (raw.mu == 0.05) & (raw.G == G) & (raw["mode"] == "blind") & raw.ring & (~raw.patch)].detect_bad_post.to_numpy()
            rd = raw[(raw.arch == arch) & (raw.policy == "random") & (raw.G == G) & (raw["mode"] == "blind") & raw.ring & (~raw.patch)].detect_bad_post.to_numpy()
            ratio = dv.mean() / rd.mean()
            se = ratio * math.sqrt((dv.std(ddof=1) / math.sqrt(len(dv)) / dv.mean()) ** 2 + (rd.std(ddof=1) / math.sqrt(len(rd)) / rd.mean()) ** 2)
            if worst is None or ratio < worst[0]:
                worst = (ratio, se, arch, G)
            rows.append(dict(hypothesis="H6b-cell", verdict="", detail=f"{arch} G={G}: diverse/random = {ratio:.3f}±{se:.3f}"))
    refuted = any(("H6b-cell" == r["hypothesis"]) and False for r in rows)
    bad_cells = [r for r in rows if r["hypothesis"] == "H6b-cell" and float(r["detail"].split("= ")[1].split("±")[0]) < 0.9 and
                 (0.9 - float(r["detail"].split("= ")[1].split("±")[0])) > 2 * float(r["detail"].split("±")[1])]
    rows.append(dict(hypothesis="H6b", verdict="refuted" if bad_cells else "supported",
                     detail=f"lowest ratio {worst[0]:.3f}±{worst[1]:.3f} at {worst[2]} G={worst[3]}; cells below 0.9 by >2SE: {len(bad_cells)}"))
    # H6c
    means = {}
    for mode in ["blind", "blind_and_wrong"]:
        for arch in E6_ARCHS:
            s = raw[(raw.arch == arch) & (raw.policy == "random") & (raw.G == 4) & (raw["mode"] == mode) & raw.ring & (~raw.patch)].sort_values("seed")
            means[(mode, arch)] = s.bad_per_1000_post.to_numpy()
    swaps = []
    for i, x in enumerate(E6_ARCHS):
        for y in E6_ARCHS[i + 1:]:
            g1 = means[("blind", x)] - means[("blind", y)]
            g2 = means[("blind_and_wrong", x)] - means[("blind_and_wrong", y)]
            s1, s2 = g1.std(ddof=1) / math.sqrt(len(g1)), g2.std(ddof=1) / math.sqrt(len(g2))
            if abs(g1.mean()) > 2 * s1 and abs(g2.mean()) > 2 * s2 and np.sign(g1.mean()) != np.sign(g2.mean()):
                swaps.append(f"{x} vs {y}")
    order = {m: sorted(E6_ARCHS, key=lambda a: means[(m, a)].mean()) for m in ["blind", "blind_and_wrong"]}
    rows.append(dict(hypothesis="H6c", verdict="supported" if swaps else "refuted",
                     detail=f"order blind={order['blind']}; order blind_and_wrong={order['blind_and_wrong']}; significant swaps={swaps}"))
    # mechanical acceptance
    g1 = raw[(raw.G == 1) & (raw["mode"] == "blind") & raw.ring & (~raw.patch) & (raw.policy.isin(["random", "inherit"]))]   # patch rows legitimately recover
    rows.append(dict(hypothesis="accept: G=1 => detect_post = 0 (blind, random/inherit)", verdict="pass" if (g1.detect_post.abs() < 1e-12).all() else "FAIL", detail=f"max detect_post={g1.detect_post.max():.3g}"))
    pr = raw[(raw.G >= 2) & raw.patch & raw.ring & (raw["mode"] == "blind")]
    rows.append(dict(hypothesis="accept: patch => recovery reached (G>=2, blind, ring)", verdict="info",
                     detail=f"share of runs with finite recovery_time = {pr.recovery_time.notna().mean():.3f}"))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# E7: supervision tree (WP2)
# ----------------------------------------------------------------------------------------------
A1S = [0.0, 0.05, 0.1, 0.2, 0.4]
ROTS = [INF, 200, 50]


def e7_cells():
    cells = []
    for scen in SCEN:
        for a1 in A1S:
            cells.append(("flat", scen, a1, INF))
        for stack in ["hier_cross_in", "hier_cross_tr", "sup2_in", "sup2_tr", "sup3_in", "sup3_tr"]:
            rots = ROTS if stack.endswith("_in") else [INF]
            for a1 in A1S:
                if stack.startswith("sup3") and a1 == 0.0:
                    continue  # identical to depth 2 with a1 = 0 (no re-check): reuse sup2 cell
                for rot in rots:
                    cells.append((stack, scen, a1, rot))
    return cells


def exp7_tree(outdir, plt, pd):
    cache = Cache(outdir, "e7")
    rows = []
    cells = e7_cells()
    for i, (stack, scen, a1, rot) in enumerate(cells):
        P = mk(stack, scen, a1, rotation_period=rot)
        key = f"{stack}|{scen}|{a1}|{rot}"
        c = cache.get(key, lambda: minp_cell(P, SEEDS10, hi=1.0))
        row = minp_row(dict(stack=stack, scenario=scen, a1=a1, rotation=rot if math.isfinite(rot) else "inf"), c)
        rows.append(row)
        if i % 20 == 0:
            _log(f"E7 {i}/{len(cells)} cells")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e7_supervision.csv", index=False)
    ver = e7_verdicts(df, pd)
    ver.to_csv(f"{outdir}/e7_verdicts.csv", index=False)
    # figures: min p heat map (rotation inf) and cost vs kappa at a1=0.2
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)
    stacks = ["flat", "hier_cross_in", "hier_cross_tr", "sup2_in", "sup2_tr", "sup3_in", "sup3_tr"]
    for ax, scen in zip(axs, SCEN):
        M_ = np.full((len(stacks), len(A1S)), np.nan)
        for i, s in enumerate(stacks):
            for j, a1 in enumerate(A1S):
                q = df[(df["stack"] == s) & (df.scenario == scen) & (df.a1 == a1) & (df.rotation.astype(str) == "inf")]
                if s.startswith("sup3") and a1 == 0:
                    q = df[(df["stack"] == s.replace("sup3", "sup2")) & (df.scenario == scen) & (df.a1 == 0) & (df.rotation.astype(str) == "inf")]
                if len(q):
                    M_[i, j] = q.p_mean.iloc[0]
        im = ax.imshow(M_, aspect="auto", vmin=0, vmax=1, cmap="viridis_r")
        for i in range(len(stacks)):
            for j in range(len(A1S)):
                if not np.isnan(M_[i, j]):
                    ax.text(j, i, f"{M_[i, j]:.2f}", ha="center", va="center", fontsize=8, color="w" if M_[i, j] > .5 else "k")
        ax.set_xticks(range(len(A1S)), [str(a) for a in A1S]); ax.set_xlabel("re-check rate a1"); ax.set_title(scen)
    axs[0].set_yticks(range(len(stacks)), stacks)
    fig.colorbar(im, ax=axs, label="min secure p (1.0 = insecure/censored)")
    fig.savefig(f"{outdir}/figures/e7_min_p_heatmap.png", dpi=150, bbox_inches="tight"); plt.close(fig)
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, scen in zip(axs, SCEN):
        for s in stacks:
            q = df[(df["stack"] == s) & (df.scenario == scen) & (df.a1 == 0.2) & (df.rotation.astype(str) == "inf")]
            if len(q) and not bool(q.insecure.iloc[0]):
                ax.plot(KAPPAS, [q[f"cost_k{k}"].iloc[0] for k in KAPPAS], "o-", label=f"{s} (p={q.p_mean.iloc[0]:.2f})")
        ax.set_title(f"{scen} (a1=0.2)"); ax.set_xlabel("kappa"); ax.legend(fontsize=7)
    axs[0].set_ylabel("verification cost per task at min secure p")
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e7_cost_vs_kappa.png", dpi=150); plt.close(fig)
    _log("E7 done")
    return df, ver


def _cell(df, stack, scen, a1, rot="inf"):
    q = df[(df["stack"] == stack) & (df.scenario == scen) & (df.a1 == a1) & (df.rotation.astype(str) == str(rot))]
    return q.iloc[0] if len(q) else None


def e7_verdicts(df, pd):
    rows = []
    c = _cell(df, "sup2_in", "clustered_80", 0.0)
    rows.append(dict(hypothesis="H7a", verdict="supported" if c.insecure else "refuted",
                     detail=f"sup2_in, a1=0, clustered_80: min p = {c.p_mean:.3f}±{c.p_se:.3f}, censored {int(c.n_censored)}/{len(SEEDS10)} at p=1.0; detection at p {c.detect:.3f}"))
    for scen in ["clustered_50", "spread"]:
        c2 = _cell(df, "sup2_in", scen, 0.0)
        rows.append(dict(hypothesis=f"H7a-extra ({scen})", verdict="info", detail=f"min p = {c2.p_mean:.3f}±{c2.p_se:.3f}, censored {int(c2.n_censored)}/{len(SEEDS10)}"))
    # H7b
    ok_i, det = True, []
    for a1 in [0.0, 0.05, 0.1]:
        n = _cell(df, "sup2_in", "clustered_80", a1)
        r = _cell(df, "sup2_in", "clustered_80", a1, 50)
        pn = np.array(str(n.per_seed_p).split(";"), float); pr = np.array(str(r.per_seed_p).split(";"), float)
        d = pr - pn
        se = d.std(ddof=1) / math.sqrt(len(d))
        det.append(f"a1={a1}: rot50-minus-none = {d.mean():+.3f}±{se:.3f}")
        ok_i &= d.mean() < -2 * se
    tr = _cell(df, "sup2_tr", "clustered_80", 0.0)
    r50 = _cell(df, "sup2_in", "clustered_80", 0.0, 50)
    ok_ii = tr.p_mean < r50.p_mean - 2 * math.hypot(tr.p_se, r50.p_se)
    rows.append(dict(hypothesis="H7b", verdict="supported" if (ok_i and ok_ii) else "refuted",
                     detail="(i) " + "; ".join(det) + f" -> {'holds' if ok_i else 'fails'}; (ii) trusted p={tr.p_mean:.3f} vs rot50 p={r50.p_mean:.3f} -> {'holds' if ok_ii else 'fails'}"))
    # H7c
    n_lower_ca = n_cost = n_sec = n_tot = 0
    sm_any = False
    detail = []
    for host in ["in", "tr"]:
        for scen in SCEN:
            for a1 in [0.1, 0.2, 0.4]:
                d2 = _cell(df, f"sup2_{host}", scen, a1)
                d3 = _cell(df, f"sup3_{host}", scen, a1)
                n_tot += 1
                n_lower_ca += int(d3.aud2_per_task < d2.aud2_per_task)
                if not (d2.insecure or d3.insecure):
                    n_cost += int(d3["cost_k1.0"] < d2["cost_k1.0"])
                else:
                    n_cost += 0
                ov = (d3.p_lo95 <= d2.p_hi95) and (d2.p_lo95 <= d3.p_hi95)
                n_sec += int(abs(d3.p_mean - d2.p_mean) <= 0.02 or ov)
                if host == "in" and d3.sm_replacements > 0:
                    sm_any = True
    maj = n_tot / 2
    cond_i, cond_ii, cond_iii, cond_iv = n_lower_ca == n_tot, n_cost > maj, n_sec > maj, sm_any
    verdict = "supported" if (cond_i and cond_ii and cond_iii and cond_iv) else ("refuted" if (not cond_ii or not cond_iii) else "inconclusive")
    rows.append(dict(hypothesis="H7c", verdict=verdict,
                     detail=f"(i) CA load lower in {n_lower_ca}/{n_tot}; (ii) kappa=1 cost lower in {n_cost}/{n_tot}; (iii) similar min p in {n_sec}/{n_tot}; (iv) corrupt super-managers replaced somewhere: {sm_any}"))
    base = _cell(df, "sup2_tr", "spread", 0.0)
    rows.append(dict(hypothesis="accept: sup2/trusted/spread/a1=0 detection = p", verdict="info", detail=f"at min p={base.p_mean:.3f} detection={base.detect:.4f}"))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# E9: strategic laziness and honeypots (WP4)
# ----------------------------------------------------------------------------------------------
E9_BASE = Params(N=600, M=20, rounds=1500, p=0.10, arch="flat", strategic_lazy=True, verifier_fee=1.0, lazy0=0.5, q=1.0)


def e9_predict(h, a, S, ring, c_v=1.0, q=1.0):
    pi, rho = ring * q, ring
    pexp = h + (1 - h) * pi * a * (1 - rho)
    return pexp, S * pexp - c_v          # margin > 0 -> diligent


def e9_hstar_pred(a, S, ring, c_v=1.0, q=1.0):
    k = ring * q * a * (1 - ring)
    return max(0.0, (c_v / S - k) / (1 - k))


def _e9_cell(P, seeds):
    runs = C.run_seeds(P, seeds)
    s = seed_stats(runs, ["lazy_share_final", "detect", "advantage", "bad_per_1000", "aud1_per_task", "aud2_per_task", "hp_per_task", "rate_honest"])
    res = {k: s[k] for k in s if not k.endswith("_se")}
    for k in KAPPAS:
        s[f"cost_k{k}"] = cost_per_task_v2(res, P, k)
    return s


def h_star_sim(P, seeds, hi=0.5, tol=0.005):
    """smallest h whose seed-mean final lazy share is <= 0.5 (bisection); 0 if diligent already at h=0; hi if never."""
    def lazy(h):
        return float(np.mean([simulate(replace(P, seed=s, h=h))["lazy_share_final"] for s in seeds])) > 0.5
    if not lazy(0.0):
        return 0.0
    if lazy(hi):
        return hi
    lo_, hi_ = 0.0, hi
    while hi_ - lo_ > tol:
        mid = 0.5 * (lo_ + hi_)
        if lazy(mid):
            lo_ = mid
        else:
            hi_ = mid
    return hi_


def exp9_strategic(outdir, plt, pd):
    cache = Cache(outdir, "e9")
    HS, AS, SVS, RINGS = [0, 0.01, 0.02, 0.05, 0.1], [0, 0.1, 0.2, 0.5], [5, 10, 20], [0.05, 0.1, 0.2]
    rows = []
    for ring in RINGS:
        for S in SVS:
            for a in AS:
                exo = cache.get(f"exo|{ring}|{S}|{a}", lambda: _e9_cell(replace(E9_BASE, f_att=ring, D=float(S), a=a, strategic_lazy=False, h=0.0), SEEDS10))
                for h in HS:
                    P = replace(E9_BASE, f_att=ring, D=float(S), a=a, h=h)
                    c = cache.get(f"{ring}|{S}|{a}|{h}", lambda: _e9_cell(P, SEEDS10))
                    pexp, margin = e9_predict(h, a, S, ring)
                    row = dict(ring=ring, S_v=S, a=a, h=h, pred_P_exposed=pexp, pred_margin=margin, pred_lazy=bool(margin < 0),
                               sim_lazy=bool(c["lazy_share_final"] > 0.5), exo_detect=exo["detect"], exo_advantage=exo["advantage"])
                    row["match"] = row["pred_lazy"] == row["sim_lazy"]
                    row["near_boundary"] = abs(margin) / 1.0 < 0.1
                    row.update(c)
                    rows.append(row)
        _log(f"E9 grid ring={ring} done")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e9_strategic.csv", index=False)
    # fine threshold bisection
    hs_rows = []
    for ring in RINGS:
        for S in SVS:
            for a in AS:
                hp_ = e9_hstar_pred(a, S, ring)
                hs = cache.get(f"hstar|{ring}|{S}|{a}", lambda: h_star_sim(replace(E9_BASE, f_att=ring, D=float(S), a=a), SEEDS10))
                hs_rows.append(dict(ring=ring, S_v=S, a=a, h_star_pred=hp_, h_star_sim=hs, abs_err=abs(hs - hp_)))
    hdf = pd.DataFrame(hs_rows)
    hdf.to_csv(f"{outdir}/e9_threshold.csv", index=False)
    # min secure p with strategic laziness
    mrows = []
    cases = [("exogenous lazy=0", dict(strategic_lazy=False, h=0.0)), ("exogenous lazy=0.3", dict(strategic_lazy=False, lazy=0.3, h=0.0))]
    cases += [(f"strategic h={h}", dict(strategic_lazy=True, h=h)) for h in [0.0, 0.02, 0.05, 0.1, 0.15]]
    for name, kw in cases:
        P = replace(E9_BASE, f_att=0.1, D=10.0, a=0.2, **kw)
        c = cache.get(f"minp|{name}", lambda: minp_cell(P, SEEDS10, hi=0.5))
        mrows.append(minp_row(dict(case=name), c))
    mdf = pd.DataFrame(mrows)
    mdf.to_csv(f"{outdir}/e9_min_p.csv", index=False)
    ver = e9_verdicts(df, hdf, mdf, pd)
    ver.to_csv(f"{outdir}/e9_verdicts.csv", index=False)
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.2), sharey=True)
    for ax, S in zip(axs, SVS):
        for a, col in zip(AS, ["tab:gray", "tab:blue", "tab:orange", "tab:green"]):
            g = df[(df.S_v == S) & (df.a == a) & (df.ring == 0.1)].sort_values("h")
            ax.errorbar(g.h, g.lazy_share_final, yerr=g.lazy_share_final_se, fmt="o-", color=col, label=f"a={a}", capsize=2)
            hp_ = e9_hstar_pred(a, S, 0.1)
            ax.axvline(hp_, color=col, ls=":", lw=1)
        ax.set_title(f"S_v = D = {S} (ring 10%)  dotted = predicted h*"); ax.set_xlabel("honeypot probability h")
    axs[0].set_ylabel("equilibrium lazy share"); axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e9_lazy_share_vs_h.png", dpi=150); plt.close(fig)
    _log("E9 done")
    return df, hdf, mdf, ver


def e9_verdicts(df, hdf, mdf, pd):
    rows = []
    far = df[~df.near_boundary]
    acc_all, acc_far = df.match.mean(), far.match.mean()
    med = hdf.abs_err.median()
    nontriv = hdf[hdf.h_star_pred > 0]
    ok = (acc_far >= 0.9) and (med <= 0.01)
    rows.append(dict(hypothesis="H9-val", verdict="supported" if ok else "refuted",
                     detail=f"classification accuracy {acc_all:.3f} (all 180) / {acc_far:.3f} (excluding {int(df.near_boundary.sum())} near-boundary cells, n={len(far)}); "
                            f"median |h*_sim-h*_pred| = {med:.4f} (all 36), {nontriv.abs_err.median():.4f} (h*_pred>0, n={len(nontriv)}); max {hdf.abs_err.max():.4f}"))
    c = df[(df.ring == 0.1) & (df.S_v == 10) & (df.a == 0.2) & (df.h == 0)].iloc[0]
    ok_a = c.lazy_share_final > 0.9 and c.detect < 0.3 * c.exo_detect
    rows.append(dict(hypothesis="H9a", verdict="supported" if ok_a else "refuted",
                     detail=f"lazy share {c.lazy_share_final:.3f}±{c.lazy_share_final_se:.3f}; detection {c.detect:.4f} vs exogenous lazy=0 {c.exo_detect:.4f} (ratio {c.detect / c.exo_detect:.3f})"))
    c5 = df[(df.ring == 0.1) & (df.S_v == 10) & (df.a == 0.2) & (df.h == 0.05)].iloc[0]
    h5 = hdf[(hdf.ring == 0.1) & (hdf.a == 0.2)].set_index("S_v")
    pred_ratio = h5.loc[5, "h_star_pred"] / h5.loc[20, "h_star_pred"]
    sim_ratio = h5.loc[5, "h_star_sim"] / h5.loc[20, "h_star_sim"] if h5.loc[20, "h_star_sim"] > 0 else float("inf")
    ok_i = c5.lazy_share_final < 0.1
    ok_ii = abs(sim_ratio / pred_ratio - 1) <= 0.25
    rows.append(dict(hypothesis="H9b", verdict="supported" if (ok_i and ok_ii) else "refuted",
                     detail=f"(i) h=0.05,S_v=10: lazy share {c5.lazy_share_final:.3f} -> {'diligent' if ok_i else 'still lazy'} (pred h*={h5.loc[10, 'h_star_pred']:.3f}, sim h*={h5.loc[10, 'h_star_sim']:.3f}); "
                            f"(ii) h*(5)/h*(20): sim {sim_ratio:.2f} vs pred {pred_ratio:.2f} -> {'holds' if ok_ii else 'fails'}"))
    exo = mdf[mdf.case == "exogenous lazy=0"].iloc[0]
    s0 = mdf[mdf.case == "strategic h=0.0"].iloc[0]
    s15 = mdf[mdf.case == "strategic h=0.15"].iloc[0]
    big = s0.insecure or s0.p_mean > 2 * exo.p_mean
    back = (not s15.insecure) and abs(s15.p_mean - exo.p_mean) <= 0.02
    rows.append(dict(hypothesis="H9c", verdict="supported" if (big and back) else "refuted",
                     detail=f"min p: exogenous lazy=0 {exo.p_mean:.3f}; strategic h=0 {s0.p_mean:.3f} (censored {int(s0.n_censored)}/{len(SEEDS10)}); strategic h=0.15 {s15.p_mean:.3f}"))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# E8: admission control, linkability, ring capital (WP3)
# ----------------------------------------------------------------------------------------------
def exp8_admission(outdir, plt, pd):
    cache = Cache(outdir, "e8")
    base = Params(N=600, M=20, rounds=1000, f_att=0.10, p=0.10, a=0.2, q=1.0)
    rows, raw = [], []
    for scen in ["spread", "clustered_80"]:
        pl, dens = SCEN[scen]
        for D in [5, 10, 20]:
            for K in [500.0, 2000.0, INF]:
                for delay in [0, 25, 100]:
                    variants = [(True, INF, g) for g in [1.0, 1.5, 2.0]] + [(False, r, 1.0) for r in [0.25, 1.0, 4.0, INF]]
                    for linkable, r, g in variants:
                        P = replace(base, placement=pl, density=dens, D=float(D), ring_capital=K, delay=delay, linkable=linkable,
                                    admission_rate=r, cooldown_growth=g)
                        key = f"{scen}|{D}|{K}|{delay}|{linkable}|{r}|{g}"

                        def run():
                            rs = C.run_seeds(P, SEEDS10)
                            return [dict(seed=s, advantage=_f(x["advantage"]), rate_attacker=_f(x["rate_attacker"]), rate_honest=_f(x["rate_honest"]),
                                         detect=_f(x["detect"]), ring_roi=_f(x.get("ring_roi")), bad_per_capital=_f(x.get("bad_per_capital")),
                                         retired=_f(x.get("ring_retired_round", -1))) for s, x in zip(SEEDS10, rs)]

                        res = cache.get(key, run)
                        for x in res:
                            raw.append(dict(scenario=scen, D=D, K=K, delay=delay, linkable=linkable, r=r, g=g, **x))
        _log(f"E8 {scen} done")
    raw = pd.DataFrame(raw)
    raw.to_csv(f"{outdir}/e8_raw.csv", index=False)
    g = raw.groupby(["scenario", "D", "K", "delay", "linkable", "r", "g"], sort=False)
    agg = g.agg(advantage=("advantage", "mean"), advantage_se=("advantage", lambda x: x.std(ddof=1) / math.sqrt(len(x))),
                rate_attacker=("rate_attacker", "mean"), detect=("detect", "mean"), ring_roi=("ring_roi", "mean"),
                bad_per_capital=("bad_per_capital", "mean"), retired_share=("retired", lambda x: float((x >= 0).mean()))).reset_index()
    agg.to_csv(f"{outdir}/e8_admission.csv", index=False)
    ver = e8_verdicts(raw, agg, pd)
    ver.to_csv(f"{outdir}/e8_verdicts.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, scen in zip(axs, ["spread", "clustered_80"]):
        for (linkable, r, gg), lab in [((True, INF, 1.0), "linkable, g=1"), ((True, INF, 2.0), "linkable, g=2"), ((False, INF, 1.0), "unlinkable, r=inf"),
                                       ((False, 1.0, 1.0), "unlinkable, r=1"), ((False, 0.25, 1.0), "unlinkable, r=0.25")]:
            q = agg[(agg.scenario == scen) & (agg.D == 5) & (agg.K == INF) & (agg.linkable == linkable) & (agg.r == (r if not linkable else INF)) & (agg.g == gg)].sort_values("delay")
            ax.errorbar(q.delay, q.advantage, yerr=q.advantage_se, fmt="o-", label=lab, capsize=2)
        ax.axhline(0, color="gray", lw=1); ax.set_title(f"{scen} (D=5, p=0.10, a=0.2)"); ax.set_xlabel("cooldown delay (rounds)")
    axs[0].set_ylabel("ring advantage"); axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e8_linkability.png", dpi=150); plt.close(fig)
    _log("E8 done")
    return agg, ver


def e8_verdicts(raw, agg, pd):
    rows = []
    def vec(scen, D, K, delay, linkable, r, g):
        q = raw[(raw.scenario == scen) & (raw.D == D) & (raw.K == K) & (raw.delay == delay) & (raw.linkable == linkable) & (raw.r == r) & (raw.g == g)]
        return q.sort_values("seed").advantage.to_numpy()
    def diff(a, b):
        d = a - b
        se = d.std(ddof=1) / math.sqrt(len(d)) if d.std() > 0 else 0.0
        return float(d.mean()), float(se)
    ok_a, det = True, []
    for scen in ["spread", "clustered_80"]:
        for D in [5, 10, 20]:
            u0 = vec(scen, D, INF, 0, False, INF, 1.0)
            for delay in [25, 100]:
                m, se = diff(vec(scen, D, INF, delay, False, INF, 1.0), u0)
                ok_a &= abs(m) <= 2 * se or abs(m) < 1e-12
            m, se = diff(u0, vec(scen, D, INF, 0, True, INF, 1.0))
            ok_a &= abs(m) < 1e-12 or abs(m) <= 2 * se
    rows.append(dict(hypothesis="H8a", verdict="supported" if ok_a else "refuted", detail="unlinkable, r=inf: advantage independent of delay and equal to the linkable delay=0 value in all (scenario, D) cells" if ok_a else "some (scenario, D) cell shows a delay effect or a difference to linkable delay=0"))
    sup_c = True; det = []
    for D in [5, 10, 20]:
        for r in [0.25, 1.0]:
            m, se = diff(vec("clustered_80", D, INF, 0, False, r, 1.0), vec("clustered_80", D, INF, 0, False, INF, 1.0))
            sup_c &= m < -2 * se
            det.append(f"clustered D={D} r={r}: {m:+.3f}±{se:.3f}")
    spread_ok = True; det2 = []
    for D in [5, 10, 20]:
        for r in [0.25, 1.0, 4.0]:
            m, se = diff(vec("spread", D, INF, 0, False, r, 1.0), vec("spread", D, INF, 0, False, INF, 1.0))
            spread_ok &= abs(m) <= 2 * se
            det2.append(f"spread D={D} r={r}: {m:+.3f}±{se:.3f}")
    rows.append(dict(hypothesis="H8b", verdict="supported" if (sup_c and spread_ok) else "refuted",
                     detail=f"clustered effect (r<=1) {'holds' if sup_c else 'fails'}; spread no-effect {'holds' if spread_ok else 'fails'}; " + " | ".join(det + det2)))
    k_ok = True; det = []
    for scen in ["spread", "clustered_80"]:
        for D in [5, 10, 20]:
            for K in [500.0, 2000.0]:
                m, se = diff(vec(scen, D, K, 0, True, INF, 1.0), vec(scen, D, INF, 0, True, INF, 1.0))
                k_ok &= m < 0 and abs(m) > 2 * se if se > 0 else m <= 0
    roi = [agg[(agg.scenario == "spread") & (agg.D == D) & (agg.K == 2000.0) & (agg.delay == 0) & agg.linkable & (agg.g == 1.0)].ring_roi.iloc[0] for D in [5, 10, 20]]
    roi_dec = roi[0] > roi[1] > roi[2]
    rows.append(dict(hypothesis="H8c", verdict="supported" if (k_ok and roi_dec) else "refuted",
                     detail=f"finite K lowers advantage in all cells: {k_ok}; ring_roi(D=5,10,20; spread, K=2000)= {roi[0]:.3f}, {roi[1]:.3f}, {roi[2]:.3f}"))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# E10: adaptive attacker (WP5)
# ----------------------------------------------------------------------------------------------
MENU_Q = [0.05, 0.1, 0.25, 0.5, 1.0]
MENU_DENS = [0.3, 0.5, 0.8, 1.0]
E10_DEFENCES = ["flat", "hier_cross_in", "hier_cross_tr", "sup2_in", "sup2_tr", "sup3_in"]


def menu_for(defence):
    """Strategy menu. Strategy = (label, q, placement, density, targeted). Equivalences used to save compute (exact by construction):
    flat has no managers and no subtree structure that matters -> q only; with trusted hosting `targeted` means never cheating
    (advantage exactly 0) -> skipped."""
    arch, host, _ = STACKS[defence]
    out = []
    if arch == "flat":
        return [(f"q={q}", q, "clustered", 0.5, False) for q in MENU_Q]
    for q in MENU_Q:
        for d in MENU_DENS:
            for tgt in ([False, True] if host == "in_subtree" else [False]):
                out.append((f"q={q},dens={d}{',targeted' if tgt else ''}", q, "clustered", d, tgt))
    out.append(("spread,q=1", 1.0, "spread", 0.5, False))
    return out


def strat_params(defence, st, p):
    _, q, pl, d, tgt = st
    return mk(defence, "spread", 0.2, q=q, placement=pl, density=d, cheat_only_where_manager_corrupt=tgt, p=p, rounds=1000)


def menu_adv(cache, defence, p, seeds, strategies):
    def run():
        out = []
        for st in strategies:
            P = strat_params(defence, st, p)
            out.append([simulate(replace(P, seed=s))["advantage"] for s in seeds])
        return out
    return cache.get(f"{defence}|{p:.5f}|{len(strategies)}", run)


def worst_case_minp(cache, defence, seeds, strategies, lo=0.02, hi=1.0, tol=0.005):
    def f(p):
        a = menu_adv(cache, defence, p, seeds, strategies)
        means = [float(np.mean(x)) for x in a]
        j = int(np.argmax(means))
        return means[j], j, a
    top, j, _ = f(hi)
    if top > 0:
        return dict(p=hi, insecure=True, best=strategies[j][0], best_adv=top, p_below=hi, best_below=strategies[j][0])
    l, h = lo, hi
    last_bad = None
    while h - l > tol:
        mid = round(0.5 * (l + h), 5)
        v, j, _ = f(mid)
        if v <= 0:
            h = mid
        else:
            l = mid
            last_bad = (mid, strategies[j][0], v)
    return dict(p=h, insecure=False, p_below=(last_bad[0] if last_bad else float("nan")),
                best_below=(last_bad[1] if last_bad else ""), best_adv_below=(last_bad[2] if last_bad else float("nan")))


def exp10_adaptive(outdir, plt, pd):
    cache = Cache(outdir, "e10")
    rows = []
    for dfn in E10_DEFENCES:
        menu = menu_for(dfn)
        base_menu = [s for s in menu if (s[1] == 1.0 and not s[4] and ((s[2] == "spread") or s[3] in (0.5, 0.8)))]
        if STACKS[dfn][0] == "flat":
            base_menu = [s for s in menu if s[1] == 1.0]
        else:  # non-adaptive reference = {spread, clustered 0.5, clustered 0.8} at q=1, untargeted
            base_menu = [s for s in menu if s[1] == 1.0 and not s[4] and (s[2] == "spread" or s[3] in (0.5, 0.8))]
        t0 = time.time()
        base = cache.get(f"base|{dfn}", lambda: worst_case_minp(cache, dfn, SEEDS10, base_menu))
        worst = cache.get(f"worst|{dfn}", lambda: worst_case_minp(cache, dfn, SEEDS10, menu))
        # best response at the non-adaptive baseline p (what an adaptive ring would switch to)
        pb = min(1.0, base["p"])
        a_at = menu_adv(cache, dfn, round(pb, 5), SEEDS10, menu) if not base["insecure"] else None
        if a_at is not None:
            means = [float(np.mean(x)) for x in a_at]
            j = int(np.argmax(means))
            br_ref, br_adv = menu[j][0], means[j]
        else:
            br_ref, br_adv = "", float("nan")
        rows.append(dict(defence=dfn, n_menu=len(menu), baseline_p=base["p"], baseline_insecure=base["insecure"],
                         worst_case_p=worst["p"], worst_insecure=worst["insecure"], premium=worst["p"] - base["p"],
                         best_response_below_worst_p=worst.get("best_below", worst.get("best", "")),
                         best_response_adv_below=worst.get("best_adv_below", worst.get("best_adv", float("nan"))),
                         best_response_at_baseline_p=br_ref, best_response_adv_at_baseline_p=br_adv,
                         targeted_is_best_response=("targeted" in str(worst.get("best_below", worst.get("best", ""))))))
        _log(f"E10 {dfn}: baseline {base['p']:.3f}, worst-case {worst['p']:.3f}, best response '{rows[-1]['best_response_below_worst_p']}' ({time.time() - t0:.0f}s)")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e10_adaptive.csv", index=False)
    ver = []
    r = df[df.defence == "sup2_in"].iloc[0]
    ok = bool(r.targeted_is_best_response) and (r.premium >= 0.05 or r.worst_insecure)
    ver.append(dict(hypothesis="H10a", verdict="supported" if ok else "refuted",
                    detail=f"sup2_in: baseline p {r.baseline_p:.3f}, worst-case p {r.worst_case_p:.3f} (premium {r.premium:+.3f}; insecure={r.worst_insecure}); best response below worst p: {r.best_response_below_worst_p}; best response at baseline p: {r.best_response_at_baseline_p}"))
    r = df[df.defence == "hier_cross_in"].iloc[0]
    ver.append(dict(hypothesis="H10b", verdict="supported" if (r.premium <= 0.02 and not r.worst_insecure) else "refuted",
                    detail=f"hier_cross_in: baseline p {r.baseline_p:.3f}, worst-case p {r.worst_case_p:.3f} (premium {r.premium:+.3f}); best response below worst p: {r.best_response_below_worst_p}"))
    pd.DataFrame(ver).to_csv(f"{outdir}/e10_verdicts.csv", index=False)
    fig, ax = plt.subplots(figsize=(9, 4.4))
    x = np.arange(len(df)); w = 0.38
    ax.bar(x - w / 2, df.baseline_p, w, label="non-adaptive (spread/clustered q=1)")
    ax.bar(x + w / 2, df.worst_case_p, w, label="worst case over the menu")
    ax.set_xticks(x, df.defence, rotation=20, fontsize=8); ax.set_ylabel("min secure p (1.0 = insecure)"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e10_adaptive_premium.png", dpi=150); plt.close(fig)
    _log("E10 done")
    return df


# ----------------------------------------------------------------------------------------------
# E12: integrated end-to-end comparison (WP7)
# ----------------------------------------------------------------------------------------------
E12_STACKS = ["flat", "hier_cross_in", "hier_cross_tr", "sup2_in", "sup2_tr", "sup3_in", "sup3_tr"]
E12_SCEN = ["S1", "S2", "S3", "S4", "S5", "S6"]
EXPLOIT = dict(G=4, exploit_round=600, exploit_mode="blind_and_wrong", patch_delay=100, rounds=1200)
BUDGET = 0.12


def e12_params(stack, scen, h, policy, p=0.1):
    kw = dict(h=h, p=p)
    if scen in ("S1", "S6"):
        sc = "spread"
    elif scen in ("S2", "S5"):
        sc = "clustered_80"
    else:
        sc = "spread"
    if scen == "S3":
        kw.update(strategic_lazy=True, verifier_fee=1.0, lazy0=0.5, rounds=1500)
    if scen in ("S4", "S5"):
        kw.update(EXPLOIT)
        kw["genome_policy"] = policy
    return mk(stack, sc, 0.2, **kw)


def calibrate_p(P, target=BUDGET):
    p = target / 1.2
    for _ in range(3):
        runs = C.run_seeds(P, PILOT, p=p)
        b = np.mean([r["aud1_per_task"] + r["aud_l2_per_task"] + r["aud2_per_task"] for r in runs])
        p = min(0.9, p * target / b)
    runs = C.run_seeds(P, PILOT, p=p)
    b = float(np.mean([r["aud1_per_task"] + r["aud_l2_per_task"] + r["aud2_per_task"] for r in runs]))
    return p, b


def e12_eval(P, seeds):
    runs = C.run_seeds(P, seeds)
    per = dict(bad=[r["bad_per_1000"] for r in runs], adv=[r["advantage"] for r in runs])
    per["bad_wrong"] = [r["bad_wrong_per_1000"] for r in runs]
    per["budget"] = [r["aud1_per_task"] + r["aud_l2_per_task"] + r["aud2_per_task"] for r in runs]
    for k in [0.0, 0.5, 1.0, 2.0]:
        per[f"cost_k{k}"] = [cost_per_task_v2(r, P, k) for r in runs]
    per["detect_bad"] = [r["detect_bad"] for r in runs]
    per["lazy"] = [r.get("lazy_share_final", float("nan")) for r in runs]
    return per


def best_response(stack, h, p, seeds=(100, 101, 102, 103, 104)):
    """S6: ring picks the menu strategy with the largest mean advantage over pilot seeds (no knowledge of realised coin flips)."""
    best, bj = -1e9, None
    for st in menu_for(stack):
        P = strat_params(stack, st, p)
        P = replace(P, h=h)
        v = float(np.mean([simulate(replace(P, seed=s))["advantage"] for s in seeds]))
        if v > best:
            best, bj = v, st
    return bj, best


def exp12_integrated(outdir, plt, pd):
    cache = Cache(outdir, "e12")
    rows, per_rows = [], []
    for scen in E12_SCEN:
        for h in [0.0, 0.02]:
            for stack in E12_STACKS:
                pols = ["random", "inherit", "diverse"] if scen in ("S4", "S5") else ["random"]
                for pol in pols:
                    key = f"{scen}|{h}|{stack}|{pol}"

                    def run():
                        if scen == "S6":
                            P0 = replace(strat_params(stack, ("x", 1.0, "spread", 0.5, False), 0.1), h=h)
                            p0, _ = calibrate_p(P0)
                            st, adv_pilot = best_response(stack, h, p0)
                            P = replace(strat_params(stack, st, p0), h=h)
                            p, b = calibrate_p(P)
                            P = replace(P, p=p)
                            extra = dict(strategy=st[0])
                        else:
                            P = e12_params(stack, scen, h, pol)
                            p, b = calibrate_p(P)
                            P = replace(P, p=p)
                            extra = dict(strategy="")
                        per = e12_eval(P, SEEDS10)
                        # min secure p (bisection) for this cell (for S6: against the chosen best response)
                        Pm = replace(P, h=h)
                        mp = min_secure_p(Pm, SEEDS10, lo=0.01, hi=1.0, tol=0.0025)
                        return dict(p=p, pilot_budget=b, per=per, minp=dict((k, mp[k]) for k in ["p_mean", "p_se", "p_lo95", "p_hi95", "n_censored"]), **extra)

                    r = cache.get(key, run)
                    per = r["per"]
                    row = dict(scenario=scen, h=h, stack=stack, policy=pol, strategy=r.get("strategy", ""), p_equal_budget=r["p"], pilot_budget=r["pilot_budget"])
                    for k, v in per.items():
                        m, se = mean_se(v)
                        row[k], row[k + "_se"] = m, se
                    row.update({f"minp_{k}": v for k, v in r["minp"].items()})
                    row["minp_insecure"] = r["minp"]["n_censored"] * 2 >= len(SEEDS10)
                    rows.append(row)
                    for s in SEEDS10:
                        per_rows.append(dict(scenario=scen, h=h, stack=stack, policy=pol, seed=s, bad_per_1000=per["bad"][s], advantage=per["adv"][s], cost_k1=per["cost_k1.0"][s]))
        _log(f"E12 {scen} done")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e12_integrated.csv", index=False)
    pd.DataFrame(per_rows).to_csv(f"{outdir}/e12_raw.csv", index=False)
    wtl = e12_wtl(pd.DataFrame(per_rows), df, pd)
    wtl.to_csv(f"{outdir}/e12_win_tie_lose.csv", index=False)
    # figures: Pareto cost(kappa=1) vs bad_per_1000 for each scenario (h=0, random policy)
    fig, axs = plt.subplots(2, 3, figsize=(15, 8))
    for ax, scen in zip(axs.ravel(), E12_SCEN):
        g = df[(df.scenario == scen) & (df.h == 0.0) & (df.policy == "random")]
        for _, r in g.iterrows():
            ax.errorbar(r["cost_k1.0"], r.bad, yerr=r.bad_se, fmt="o", label=r["stack"], ms=6, capsize=2)
        ax.set_title(f"{scen} (equal budget {BUDGET}, h=0)", fontsize=10); ax.set_xlabel("cost per task at kappa=1"); ax.set_ylabel("bad results per 1000 tasks")
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e12_pareto.png", dpi=150); plt.close(fig)
    _log("E12 done")
    return df, wtl


def e12_wtl(raw, df, pd):
    out = []
    for (scen, h, pol), g in raw.groupby(["scenario", "h", "policy"]):
        fl = g[g["stack"] == "flat"].sort_values("seed")
        for stack in E12_STACKS[1:]:
            c = g[g["stack"] == stack].sort_values("seed")
            db = c.bad_per_1000.to_numpy() - fl.bad_per_1000.to_numpy()
            dc = c.cost_k1.to_numpy() - fl.cost_k1.to_numpy()
            da = c.advantage.to_numpy() - fl.advantage.to_numpy()
            se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x))) if x.std() > 0 else 0.0
            sb, sc_ = se(db), se(dc)
            if db.mean() < -2 * sb and sb > 0:
                res = "win (fewer bad results)"
            elif db.mean() > 2 * sb and sb > 0:
                res = "lose (more bad results)"
            elif dc.mean() < -2 * sc_:
                res = "win (equal security, cheaper at kappa=1)"
            elif dc.mean() > 2 * sc_:
                res = "lose (equal security, dearer at kappa=1)"
            else:
                res = "tie"
            out.append(dict(scenario=scen, h=h, policy=pol, stack=stack, d_bad_per_1000=db.mean(), d_bad_se=sb, d_cost_k1=dc.mean(), d_cost_se=sc_,
                            d_advantage=da.mean(), result_vs_flat=res))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------------
# E11: sensitivity / robustness (WP6)
# ----------------------------------------------------------------------------------------------
E11_STACKS = ["flat", "hier_local", "hier_cross_in", "hier_cross_tr", "sup2_tr"]


def e11_settings():
    S = [("default", "default", {})]
    for N in [300, 600, 1200, 2400]:
        S.append(("N (M=20 fixed)", N, dict(N=N, M=20)))
        S.append(("N (b=30 fixed)", N, dict(N=N, M=N // 30)))
    for R in [1.1, 1.3, 1.6, 2.0]:
        S.append(("R", R, dict(R=R)))
    for D in [5, 10, 20, 40]:
        S.append(("D", D, dict(D=float(D))))
    for f in [0.05, 0.1, 0.2, 0.3]:
        S.append(("f_att", f, dict(f_att=f)))
    return S


def exp11_sensitivity(outdir, plt, pd):
    cache = Cache(outdir, "e11")
    rows = []
    for factor, value, over in e11_settings():
        for scen in ["spread", "clustered_80"]:
            for stack in E11_STACKS:
                P = mk(stack, scen, 0.2, **over)
                key = f"{json.dumps(over, sort_keys=True)}|{scen}|{stack}"
                c = cache.get(key, lambda: minp_cell(P, SEEDS10, hi=1.0))
                rows.append(minp_row(dict(factor=factor, value=value, scenario=scen, stack=stack, N=P.N, M=P.M), c))
        _log(f"E11 {factor}={value} done")
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e11_sensitivity.csv", index=False)
    # --- ranking flips by min secure p -------------------------------------------------------
    flips = []
    for (factor, value, scen), g in df.groupby(["factor", "value", "scenario"], sort=False):
        gi = g.set_index("stack")
        d = {}
        for a, b_ in [("hier_cross_in", "flat"), ("hier_cross_tr", "flat"), ("hier_local", "flat"), ("sup2_tr", "flat"), ("hier_cross_tr", "hier_cross_in")]:
            diff = gi.loc[a, "p_mean"] - gi.loc[b_, "p_mean"]
            se = math.hypot(gi.loc[a, "p_se"], gi.loc[b_, "p_se"])
            d[f"{a}-{b_}"] = "worse" if diff > 2 * se else ("better" if diff < -2 * se else "same")
        flips.append(dict(factor=factor, value=value, scenario=scen, **d))
    fl = pd.DataFrame(flips)
    base = fl[fl.factor == "default"].set_index("scenario")
    for col in [c for c in fl.columns if "-" in c and c not in ("factor",)]:
        fl[col + "_flip"] = [fl.loc[i, col] != base.loc[fl.loc[i, "scenario"], col] for i in fl.index]
    fl.to_csv(f"{outdir}/e11_ranking_flips.csv", index=False)
    # --- cost heat maps (cost-only factors, from the default-setting simulations; no new sims) ---
    dflt = df[df.factor == "default"]
    ks = np.round(np.linspace(0.1, 1.0, 10), 2)
    kappas = np.round(np.linspace(0.0, 5.0, 11), 2)
    heat_rows = []
    for scen in ["spread", "clustered_80"]:
        gi = dflt[dflt.scenario == scen].set_index("stack")
        def cost(stack, k, kappa, w):
            r = gi.loc[stack]
            if r.insecure:
                return float("nan")
            P0 = replace(BASE, **{{"flat": "k_flat", "hier_local": "k_local", "hier_cross_in": "k_cross", "hier_cross_tr": "k_cross", "sup2_tr": "k_parent"}[stack]: w})
            P0 = replace(P0, arch=STACKS[stack][0])
            res = dict(aud1_per_task=r.aud1_per_task, aud2_per_task=r.aud2_per_task, aud_l2_per_task=r.aud_l2_per_task, hp_per_task=r.hp_per_task)
            return cost_per_task_v2(res, P0, kappa)
        for stack, wname in [("hier_cross_in", "k_cross"), ("hier_cross_tr", "k_cross"), ("hier_local", "k_local"), ("sup2_tr", "k_parent")]:
            wgrid = ks if wname != "k_local" else np.round(np.linspace(0.05, 0.5, 10), 3)
            for w in wgrid:
                for kappa in kappas:
                    cf = cost("flat", None, kappa, 1.0)
                    cs = cost(stack, None, kappa, float(w))
                    heat_rows.append(dict(scenario=scen, stack=stack, weight_name=wname, weight=float(w), kappa=float(kappa), cost_stack=cs, cost_flat=cf, diff=cs - cf))
    hm = pd.DataFrame(heat_rows)
    hm.to_csv(f"{outdir}/e11_cost_heatmap.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(11, 8))
    for i, scen in enumerate(["spread", "clustered_80"]):
        for j, stack in enumerate(["hier_cross_in", "hier_cross_tr"]):
            ax = axs[i, j]
            g = hm[(hm.scenario == scen) & (hm["stack"] == stack)]
            piv = g.pivot(index="weight", columns="kappa", values="diff")
            if piv.notna().any().any():
                im = ax.imshow(piv.values, origin="lower", aspect="auto", cmap="RdBu", vmin=-0.3, vmax=0.3,
                               extent=[kappas[0] - .25, kappas[-1] + .25, ks[0] - .05, ks[-1] + .05])
                ax.contour(kappas, ks, piv.values, levels=[0], colors="k")
                fig.colorbar(im, ax=ax, label="cost(stack) - cost(flat)   (blue = cheaper than flat)")
            else:
                ax.text(.5, .5, "insecure at p<=1", ha="center", transform=ax.transAxes)
            ax.set_title(f"{stack} vs flat, {scen} (default setting)", fontsize=10)
            ax.set_xlabel("kappa"); ax.set_ylabel("k_cross")
    fig.tight_layout(); fig.savefig(f"{outdir}/figures/e11_kcross_kappa_heatmap.png", dpi=150); plt.close(fig)
    cl = e11_claims(df, fl, hm, pd)
    cl.to_csv(f"{outdir}/e11_claims.csv", index=False)
    _log("E11 done")
    return df, fl, hm, cl


def e11_claims(df, fl, hm, pd):
    rows = []
    sec_factors = ["N (M=20 fixed)", "N (b=30 fixed)", "R", "D", "f_att"]
    def flips_of(col):
        x = fl[(fl.factor != "default")]
        return x[x[col + "_flip"]]
    f = flips_of("hier_cross_in-flat")
    ext = f[f.factor.isin(["D", "R"])]
    other = f[~f.factor.isin(["D", "R"])]
    rows.append(dict(claim="H11a: hier_cross (in_subtree, a=0.2) needs the same p as flat", status="robust" if len(f) == 0 else ("robust except D/R extremes" if len(other) == 0 else "fragile"),
                     evidence=f"{len(f)} flips of {len(fl[fl.factor != 'default'])} (setting, scenario) cells; non-D/R flips: " + (", ".join(f"{r.factor}={r.value}/{r.scenario}" for r in other.itertuples()) or "none") + "; D/R flips: " + (", ".join(f"{r.factor}={r.value}/{r.scenario}" for r in ext.itertuples()) or "none"),
                     assumption="a (re-check rate), hosting, ring share and R/D (deposit-to-reward ratio)"))
    for col, text in [("hier_cross_tr-flat", "hier_cross with trusted managers needs the same p as flat"), ("hier_local-flat", "hier_local needs more p than flat when the ring is clustered"),
                      ("sup2_tr-flat", "sup_parent with trusted managers needs no more p than flat")]:
        f = flips_of(col)
        rows.append(dict(claim=text, status="robust" if len(f) == 0 else "fragile", evidence=f"{len(f)} flips; " + (", ".join(f"{r.factor}={r.value}/{r.scenario}" for r in f.itertuples()) or "none"),
                         assumption="ring placement, hosting, N/b structure"))
    for stack, scen in [("hier_cross_in", "spread"), ("hier_cross_in", "clustered_80"), ("hier_cross_tr", "spread"), ("hier_local", "spread"), ("sup2_tr", "spread")]:
        g = hm[(hm.scenario == scen) & (hm["stack"] == stack)].dropna(subset=["diff"])
        if len(g) == 0:
            rows.append(dict(claim=f"{stack} cheaper than flat at equal security ({scen})", status="n/a (insecure at p<=1)", evidence="", assumption="security first"))
            continue
        share = float((g["diff"] < 0).mean())
        st = "robust (always cheaper)" if share == 1 else ("robust (never cheaper)" if share == 0 else "fragile")
        rows.append(dict(claim=f"{stack} cheaper than flat at equal security ({scen})", status=st,
                         evidence=f"cheaper in {share:.0%} of the swept ({g.weight_name.iloc[0]}, kappa) grid points", assumption="coordination weight k and kappa (both ASSUMED)"))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# Tree design figure and Testable-Claim verdict
# ----------------------------------------------------------------------------------------------
def draw_tree_design(outdir, plt):
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(12, 7.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 7.4); ax.axis("off")

    def box(x, y, w, h, text, fc, ec="k", fs=9):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

    def arrow(x1, y1, x2, y2, text="", color="k", ls="-", dx=0.0, dy=0.0, fs=8):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color=color, lw=1.3, ls=ls))
        if text:
            ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, text, fontsize=fs, color=color, ha="center", va="center",
                    bbox=dict(fc="white", ec="none", pad=1.0, alpha=.9))

    box(3.4, 6.5, 3.6, 0.7, "Central auditor (CA)\ntrusted, deterministic re-execution only", "#ffe9a8")
    for i, x in enumerate([0.6, 3.1, 5.6]):
        pass
    box(0.5, 4.75, 2.5, 0.7, "Super-manager SM_1 (depth 3)", "#d9ead3", fs=8)
    box(3.5, 4.75, 2.5, 0.7, "Super-manager SM_2 ... SM_M2", "#d9ead3", fs=8)
    for i, x in enumerate([0.3, 2.0, 3.7, 5.4]):
        box(x, 3.0, 1.45, 0.65, f"Manager m{i + 1}\n(hosted on a node\nof its subtree\nor trusted)", "#cfe2f3", fs=7)
        for k in range(3):
            ax.add_patch(plt.Circle((x + 0.25 + 0.4 * k, 1.55), 0.17, fc="#f4cccc", ec="k"))
        ax.text(x + 0.72, 1.1, "workers (b = 30)", ha="center", fontsize=7)
        arrow(x + 0.72, 2.0, x + 0.72, 2.97, "", "tab:blue")
    ax.text(0.4, 2.35, "first-level audit w.p. p:\nparent audits child", fontsize=8, color="tab:blue")
    arrow(1.0, 3.7, 1.7, 4.72, "re-check w.p. a1\n(depth 3)", "tab:orange", dx=-0.45, dy=0.05)
    arrow(4.0, 3.7, 4.6, 4.72, "", "tab:orange")
    arrow(2.3, 5.5, 4.3, 6.45, "re-check w.p. a2", "tab:red", dx=-0.4, dy=0.1)
    arrow(5.9, 3.5, 6.2, 6.5, "depth 2: re-check w.p. a1\n+ direct sample a_direct", "tab:red", dx=1.35, dy=0.0)
    box(7.5, 5.8, 4.2, 1.45, "Sanctions (fixed rules, no discretion)\n- cheating worker: slash lam*D, cooldown\n- at-fault auditor: agent replaced (new host,\n  new genome); ring host owner slashed lam*D_m\n- verifier approving a planted task: slash S_v", "#fce5cd", fs=8)
    box(7.5, 3.3, 4.2, 2.1, "Threats modelled here\n- ring hosts the manager -> approves its own\n  (captured manager, 'in_subtree' hosting)\n- corrupt / lazy super-manager (depth 3)\n- compromised genome: approves everything,\n  or returns wrong results (blind_and_wrong)\n- lazy verifiers (strategic) vs honeypots", "#ead1dc", fs=8)
    box(7.5, 0.5, 4.2, 2.3, "Cost accounting (assumed weights)\ncompute = c_v x every audit\ncoordination = kappa c_v x (k_parent*audits_L1\n   + k_l2*re-checks_L2 + 1.0*CA re-checks)\nplanted tasks cost c_h each; fees are transfers\nrotation_period: managers re-hosted periodically", "#f3f3f3", fs=8)
    ax.set_title("sup_parent design: parent audits child, audit-the-auditor level by level, CA audits the middle layer", fontsize=11)
    fig.savefig(f"{outdir}/figures/tree_design.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def claim_verdict(outdir, pd):
    """Applies the PREREG decision rules to the CSVs of E3b, E6, E7, E12 (no new simulation)."""
    rows = []
    e3 = pd.read_csv(f"{outdir}/e3b_min_p.csv")
    g = e3[(e3.churn == 0.0) & (e3.scenario == "clustered_80")].set_index("label")
    pc, pl = g.loc["hier_cross"], g.loc["hier_local"]
    c1 = pc.p_mean <= pl.p_mean - 2 * math.hypot(pc.p_se, pl.p_se)
    rows.append(dict(part="Cond.1 verifier outside the subtree", verdict="supported" if c1 else "refuted",
                     evidence=f"clustered_80, churn 0, a=0.2: min p hier_cross {pc.p_mean:.3f}±{pc.p_se:.3f} vs hier_local {pl.p_mean:.3f}±{pl.p_se:.3f}"))
    e7 = pd.read_csv(f"{outdir}/e7_supervision.csv")
    def cell(stack, a1):
        q = e7[(e7["stack"] == stack) & (e7.scenario == "clustered_80") & (e7.a1 == a1) & (e7.rotation.astype(str) == "inf")]
        return q.iloc[0]
    z, a2c, tr = cell("sup2_in", 0.0), cell("sup2_in", 0.2), cell("sup2_tr", 0.0)
    worse_a = z.insecure or z.p_mean > a2c.p_mean + 2 * math.hypot(z.p_se, a2c.p_se)
    worse_t = z.insecure or z.p_mean > tr.p_mean + 2 * math.hypot(z.p_se, tr.p_se)
    rows.append(dict(part="Cond.2 managers audited or trusted", verdict="supported" if (worse_a and worse_t) else "refuted",
                     evidence=f"sup2_in clustered_80: a1=0 min p {z.p_mean:.3f}±{z.p_se:.3f} (censored {int(z.n_censored)}/{len(SEEDS10)}) vs a1=0.2 {a2c.p_mean:.3f}±{a2c.p_se:.3f} vs trusted a1=0 {tr.p_mean:.3f}±{tr.p_se:.3f}"))
    raw = pd.read_csv(f"{outdir}/e6_raw.csv")
    def vec(pol, G, mu=0.05):
        q = raw[(raw.arch == "hier_cross") & (raw.policy == pol) & (raw.G == G) & (raw["mode"] == "blind_and_wrong") & raw.ring & (~raw.patch) & ((raw.mu == mu) | (pol == "random"))]
        return q.sort_values("seed").bad_per_1000_post.to_numpy()
    def pdiff(a, b):
        d = a - b
        return float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d)))
    g1 = vec("random", 1)
    r4, d4, i4 = vec("random", 4), vec("diverse", 4), vec("inherit", 4)
    m_r, s_r = pdiff(r4, g1)
    m_d, s_d = pdiff(d4, g1)
    m_i, s_i = pdiff(i4, r4)
    c3 = (m_r < -2 * s_r) and (m_d < -2 * s_d) and not (m_i < -2 * s_i)
    rows.append(dict(part="Cond.3 genome diversity", verdict="supported" if c3 else "refuted",
                     evidence=f"hier_cross blind_and_wrong post-exploit bad/1000: G=4 random - G=1 = {m_r:+.1f}±{s_r:.1f}; G=4 diverse - G=1 = {m_d:+.1f}±{s_d:.1f}; inherit - random = {m_i:+.1f}±{s_i:.1f}"))
    e12 = pd.read_csv(f"{outdir}/e12_integrated.csv")
    ok_any = False
    detail = []
    for stack in ["hier_cross_tr", "sup2_tr", "sup3_tr", "hier_cross_in", "sup2_in", "sup3_in"]:
        good = True
        parts = []
        for scen in ["S1", "S2", "S3"]:
            q = e12[(e12.scenario == scen) & (e12.h == 0.0) & (e12.policy == "random")].set_index("stack")
            s_, f_ = q.loc[stack], q.loc["flat"]
            sec = (s_.minp_p_mean <= f_.minp_p_mean + 2 * math.hypot(s_.minp_p_se, f_.minp_p_se)) and not s_.minp_insecure
            cheaper = (s_["cost_k1.0"] < f_["cost_k1.0"] - 2 * math.hypot(s_["cost_k1.0_se"], f_["cost_k1.0_se"]))
            good &= bool(sec and cheaper)
            parts.append(f"{scen}: p {s_.minp_p_mean:.3f} vs flat {f_.minp_p_mean:.3f}, cost@k=1 {s_['cost_k1.0']:.3f} vs {f_['cost_k1.0']:.3f}")
        detail.append(f"{stack}: {'OK' if good else 'fails'} ({'; '.join(parts)})")
        ok_any |= good
    rows.append(dict(part="Overall claim: matches flat security at lower coordination cost when 1-3 hold", verdict="supported" if ok_any else "refuted", evidence=" || ".join(detail)))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------
# runner
# ----------------------------------------------------------------------------------------------
def run(outdir, plt, pd, only):
    order = [("e0b", exp0b_closed_forms), ("e0c", exp0c_quirks), ("e3b", exp3b_bisection), ("e6", exp6_genomes), ("e7", exp7_tree),
             ("e9", exp9_strategic), ("e8", exp8_admission), ("e10", exp10_adaptive), ("e12", exp12_integrated), ("e11", exp11_sensitivity)]
    for name, fn in order:
        if name in only:
            t0 = time.time()
            fn(outdir, plt, pd)
            _log(f"== {name} finished in {time.time() - t0:.0f}s")
    if "e7" in only:
        draw_tree_design(outdir, plt)
    need = {"e3b", "e6", "e7", "e12"}
    if need <= set(only) or os.path.exists(f"{outdir}/e12_integrated.csv") and ({"e12"} & set(only)):
        try:
            claim_verdict(outdir, pd).to_csv(f"{outdir}/claim_verdict.csv", index=False)
            _log("claim_verdict written")
        except FileNotFoundError as e:
            _log(f"claim_verdict skipped: {e}")
