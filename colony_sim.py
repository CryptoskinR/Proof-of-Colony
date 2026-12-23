#!/usr/bin/env python3
"""
colony_sim.py - Economics of proof: flat vs hierarchical ("colony") sampling verification

A small, fully reproducible agent-based Monte Carlo model of a decentralized compute
network in which the machine OWNER is the adversary. It asks one question:

    When does hierarchical (colony-style) delegated sampling beat flat sampling,
    at equal security, once collusion, clustering and corrupt managers are possible?

Run everything:   python colony_sim.py
Outputs:          ./results/*.csv, ./results/figures/*.png

All numbers are in abstract units (cost of one honest task = 1). The model is a
stylised economic simulation, NOT a measurement of any real network. See README.md.

v2 (this file) is ADDITIVE with respect to v1: every new Params field defaults to the legacy
behaviour, new randomness uses a second generator rng2 = default_rng([seed, 1]) that is only
drawn from when a v2 feature is enabled, and tests/test_regression.py must stay green.
Mechanism equations and the per-round event order are documented in DESIGN.md.
"""
from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass, replace

import numpy as np

INF = float("inf")

# ----------------------------------------------------------------------------
# Model parameters
# ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Params:
    # network
    N: int = 600              # worker nodes (each owned by one owner)
    M: int = 20               # managers in hierarchical architectures (N % M == 0)
    rounds: int = 1200        # each active node performs one task per round
    # economics (units: cost of one honest task = 1)
    R: float = 1.3            # reward per accepted task
    c_h: float = 1.0          # compute cost of an honest task (cheater saves this)
    c_v: float = 1.0          # compute cost of one audit (re-execution)
    D: float = 10.0           # deposit per identity
    lam: float = 1.0          # fraction of the deposit slashed when caught
    D_m: float = 50.0         # deposit of a manager identity (hosted on some node)
    # adversary
    f_att: float = 0.10       # fraction of nodes owned by the colluding attacker ring
    q: float = 1.0            # probability an attacker cheats on a given task
    placement: str = "spread"  # spread | clustered (attackers concentrated in few subtrees)
    density: float = 0.5      # share of a chosen subtree that is attacker-owned (clustered)
    # verification
    arch: str = "flat"        # flat | hier_local | hier_cross | sup_parent (v2)
    p: float = 0.10           # first-level audit probability per task
    a: float = 0.0            # re-check probability of an APPROVED audit (audit-the-auditor)
    lazy: float = 0.0         # probability an honest verifier rubber-stamps (verifier's dilemma)
    delay: int = 0            # admission cooldown (rounds) after a slash/ejection
    mgr_host: str = "in_subtree"  # in_subtree (manager runs on a random node of its subtree) | trusted
    churn: float = 0.0        # per-round probability a manager is re-hosted on another node of its subtree
    # common-mode failure (monoculture)
    G: int = 1                # number of distinct agent "genomes"
    exploit_round: int = -1   # round at which genome 0 is compromised (-1: never)
    seed: int = 0

    # ===================== v2 additions (all defaults = legacy behaviour) =====================
    # --- WP0 ---
    legacy_quirks: bool = True      # False: fix Q2 (verifiers only from ACTIVE nodes) + explicit Q5 rule
    trace_window: int = 0           # >0: also return per-window trace arrays
    diag: bool = False              # True: also return closed-form prediction for the REALISED placement
    exploit_mgr_slash: bool = False  # Q5 sensitivity: also slash the honest host of an exploit-bad manager
    # --- WP1: genomes ---
    genome_policy: str = "random"   # random (legacy) | inherit | diverse
    mu: float = 0.05                # inherit: prob. a worker gets a uniformly random genome instead of its manager's
    no_parent_match: bool = True    # diverse: a worker may not receive its manager's genome
    cap_share: float = 1.0          # diverse: no genome may exceed this share of a subtree (1.0 = off)
    exploit_mode: str = "blind"     # blind (legacy) | blind_and_wrong
    f_bug: float = 0.5              # blind_and_wrong: prob. a compromised honest worker returns a wrong result
    patch_delay: float = INF        # rounds after exploit_round at which patching starts (inf = never)
    patch_rate: float = 0.1         # per-round prob. a compromised agent is replaced by a clean one
    # --- WP2: supervision tree ---
    tree_depth: int = 2             # sup_parent: 2 (workers->managers->CA) | 3 (+ super-managers)
    M2: int = 4                     # number of super-managers (depth 3)
    ca_trusted: bool = True         # central auditor is a trusted re-executor (False: hosted on a random node)
    lazy_mgr: float = -1.0          # prob. a manager/super-manager rubber-stamps (-1: use `lazy`)
    a1: float = 0.0                 # sup_parent: re-check prob. of an approved level-1 audit
    a2: float = 0.0                 # sup_parent depth 3: re-check prob. (by CA) of an approved level-2 audit
    a_direct: float = 0.0           # sup_parent: CA re-checks approved level-1 audits directly
    rotation_period: float = INF    # every period each manager is re-hosted (inf = never)
    k_parent: float = 0.1           # coordination weight of a parent (manager) audit        [assumption]
    k_l2: float = 0.5               # coordination weight of a level-2 (super-manager) re-check [assumption]
    k_local: float = 0.1            # coordination weight of a hier_local audit              [= COORD_W]
    k_cross: float = 0.5            # coordination weight of a hier_cross audit              [= COORD_W]
    k_flat: float = 1.0             # coordination weight of a flat audit                    [= COORD_W]
    # --- WP4: strategic laziness, fees, honeypots ---
    verifier_fee: float = 0.0       # f_v paid per audit performed (0 = legacy)
    strategic_lazy: bool = False    # honest first-level verifiers learn whether to be lazy
    lazy0: float = 0.5              # initial lazy share (strategic)
    eta: float = 0.05               # replicator step
    est_decay: float = 0.99         # per-round decay of the realised-outcome estimates
    h: float = 0.0                  # honeypot probability per audit assignment
    honeypot_hits_ring: bool = True  # ring verifiers approve planted tasks too (and get slashed)
    # --- WP3: admission control / linkability ---
    linkable: bool = True           # False: a slashed ring owner re-enters at once with a fresh identity
    ring_capital: float = INF       # K: total slash the ring can absorb before retiring
    admission_rate: float = INF     # r: max fresh identities admitted per subtree per round (unlinkable re-entry)
    cooldown_growth: float = 1.0    # g: re-entry delay multiplies by g after each slash of the same owner
    # --- WP5: adaptive attacker ---
    cheat_only_where_manager_corrupt: bool = False  # cheat only in subtrees whose manager the ring hosts

    # ===================== v1.1 additions (all defaults = v1.0.2 behaviour) =====================
    # (A) mgr_host also accepts "cross_subtree"
    k_host: float = 0.5             # coordination weight of the parent audit under cross hosting [assumption]
    # (B)
    sanction_rule: str = "legacy"   # legacy | uniform (PREREG_v1_1 section 3)
    # (C)
    lineage: str = "issued"         # issued (v1.0.2) | chain (copy parent's genome w.p. 1-mu); meant for depth-3 trees only
    # (D) acquired inheritable flaws ("drift")
    acq_rate: float = 0.0           # per round: a clean agent drifts
    inherit_drift: float = 1.0      # prob. a respawned child takes its supervisor's drift
    respawn_rate: float = 0.0       # per round: an agent is replaced by a new one
    spread_rate: float = 0.0        # per round: drift with prob. spread_rate * drifted share in scope
    spread_scope: str = "subtree"   # subtree | global (global = the whole layer)
    quarantine: str = "none"        # on exposure of a DRIFTED agent: none | self | lineage
    rogue_rate: float = 0.0         # per round: a drifted manager spawns an unregistered (drifted) worker
    registry_detect: float = 0.0    # prob. such a child is rejected at once
    final_window: int = 500         # rounds averaged for the drift outcomes


# coordination-cost weights per FIRST-LEVEL audit, relative to a global audit (assumption!)
COORD_W = {"flat": 1.0, "hier_local": 0.1, "hier_cross": 0.5, "sup_parent": 0.1}


# ----------------------------------------------------------------------------
# Simulator
# ----------------------------------------------------------------------------


def pick_global(i, g, N):
    """Uniform verifier over all other nodes (never the node itself)."""
    return (i + 1 + g.integers(0, N - 1, i.size)) % N


def pick_local(i, g, b):
    """Uniform verifier among the other nodes of the same subtree (never the node itself)."""
    m = i // b
    return m * b + ((i % b) + 1 + g.integers(0, b - 1, i.size)) % b


def pick_cross(i, g, b, M):
    """Uniform node of a different subtree."""
    m2 = ((i // b) + 1 + g.integers(0, M - 1, i.size)) % M
    return m2 * b + g.integers(0, b, i.size)


def _issue_genomes(P: Params, mgr_genome, rng2, b):
    """Queen issuance of worker genomes (WP1).
    inherit : g_i = g_m w.p. 1-mu, else uniform in {0..G-1}
    diverse : like inherit, but a worker may not get its manager's genome (forced uniform re-draw among the others);
              optional cap_share: no genome may exceed floor(cap_share*b) workers of a subtree (sequential issuance)."""
    N, M, G = P.N, P.M, P.G
    parent = np.repeat(mgr_genome, b)
    mut = rng2.random(N) < P.mu
    cand = np.where(mut, rng2.integers(0, G, N), parent)
    if P.genome_policy == "inherit" or G == 1:
        return cand
    if P.cap_share >= 1.0:
        if P.no_parent_match:
            redraw = (parent + 1 + rng2.integers(0, G - 1, N)) % G
            cand = np.where(cand == parent, redraw, cand)
        return cand
    cap = max(int(math.floor(P.cap_share * b)), int(math.ceil(b / G)))
    out = np.empty(N, np.int64)
    for s in range(M):
        counts = np.zeros(G, np.int64)
        par = int(mgr_genome[s])
        for j in rng2.permutation(b):
            ok = [g for g in range(G) if counts[g] < cap and not (P.no_parent_match and g == par)]
            if not ok:
                ok = [g for g in range(G) if counts[g] < cap] or list(range(G))
            g = ok[int(rng2.integers(0, len(ok)))]
            counts[g] += 1
            out[s * b + j] = g
    return out


def pick_outside(ids, g, size, N):
    """For block number ids (block length `size`) a uniform node OUTSIDE that block."""
    return ((ids + 1) * size + g.integers(0, N - size, ids.size)) % N


def child_genomes(parent, G, mu, g):
    """lineage="chain": copy the parent's genome w.p. 1-mu, else uniform in {0..G-1}."""
    mut = g.random(parent.size) < mu
    return np.where(mut, g.integers(0, G, parent.size), parent)


def descendants(kind, ids, b, g2, depth3):
    """(manager ids, worker ids) below the agents `ids` of kind "s" (super-manager) or "m" (manager)."""
    ids = np.asarray(ids, np.int64)
    if kind == "s":
        assert depth3
        mids = (ids[:, None] * g2 + np.arange(g2)).ravel()
    else:
        mids = ids
    workers = (mids[:, None] * b + np.arange(b)).ravel()
    return (mids if kind == "s" else np.zeros(0, np.int64)), workers


def validate(P: Params):
    assert P.mgr_host in ("in_subtree", "trusted", "cross_subtree"), P.mgr_host
    assert P.sanction_rule in ("legacy", "uniform"), P.sanction_rule
    assert P.lineage in ("issued", "chain"), P.lineage
    assert P.spread_scope in ("subtree", "global"), P.spread_scope
    assert P.quarantine in ("none", "self", "lineage"), P.quarantine


def _d_realised(P: Params, is_att, host, A, b):
    """Closed-form per-cheat detection probability for the REALISED placement/hosting
    (a=0, lazy=0, q=1, no churn). Mean over ring nodes. Used by P.diag and by E0b."""
    N, M = P.N, P.M
    att_sub = is_att.reshape(M, b).sum(1)                  # ring nodes per subtree K_s
    K = att_sub[np.nonzero(is_att)[0] // b].astype(float)  # K_s of each ring node's subtree
    s_of = np.nonzero(is_att)[0] // b
    if P.arch == "flat":
        ver = np.full(K.size, 1.0 - (A - 1) / (N - 1))
    elif P.arch == "hier_local":
        ver = 1.0 - (K - 1) / (b - 1)
    elif P.arch == "hier_cross":
        ver = 1.0 - (A - K) / (N - b)
    else:                                                  # sup_parent: the verifier IS the manager
        ver = np.ones(K.size)
    if P.arch != "flat" and P.mgr_host != "trusted":
        mok = 1.0 - is_att[host][s_of].astype(float)
    else:
        mok = np.ones(K.size)
    return float(np.mean(P.p * ver * mok))


def simulate(P: Params) -> dict:
    validate(P)
    rng = np.random.default_rng(P.seed)
    rng2 = np.random.default_rng([P.seed, 1])   # v2 stream: only drawn from when a v2 feature is enabled
    rng3 = np.random.default_rng([P.seed, 3])   # v1.1 drift
    rng4 = np.random.default_rng([P.seed, 4])   # v1.1 cross-subtree hosting
    rng5 = np.random.default_rng([P.seed, 5])   # v1.1 lineage
    rng7 = np.random.default_rng([P.seed, 7])   # v1.1 rogue respawn (own stream: rejected children change nothing)
    N, M = P.N, P.M
    assert N % M == 0 and N // M >= 3
    b = N // M
    sa = P.arch == "sup_parent"
    depth3 = sa and P.tree_depth == 3
    if sa:
        assert P.tree_depth in (2, 3)
    if depth3:
        assert M % P.M2 == 0 and N % P.M2 == 0
    hosted = P.mgr_host != "trusted"          # the manager runs on a node owner's machine (ring possible)
    cross_h = P.mgr_host == "cross_subtree"
    uni = P.sanction_rule == "uniform"
    chain = P.lineage == "chain"
    dfeat = P.acq_rate > 0 or P.respawn_rate > 0 or P.rogue_rate > 0

    # --- attacker placement -------------------------------------------------
    A = int(round(P.f_att * N))
    is_att = np.zeros(N, bool)
    if A > 0:
        if P.placement == "spread":
            is_att[rng.choice(N, A, replace=False)] = True
        else:
            per = max(1, int(round(P.density * b)))
            n_sub = int(np.ceil(A / per))
            subs = rng.choice(M, n_sub, replace=False)
            left = A
            for s in subs:
                take = min(per, left)
                is_att[s * b + rng.choice(b, take, replace=False)] = True
                left -= take
    A = int(is_att.sum())

    # --- hierarchy state ----------------------------------------------------
    host = np.arange(M) * b + rng.integers(0, b, M)  # node hosting each manager
    mgr_genome = rng.integers(0, P.G, M)
    ver_genome = rng.integers(0, P.G, N)
    if P.genome_policy != "random":                  # WP1 (rng2 only)
        ver_genome = _issue_genomes(P, mgr_genome, rng2, b)
    d_diag = _d_realised(P, is_att, host, A, b) if (P.diag and A > 0) else None
    ver_patched = np.zeros(N, bool)
    mgr_patched = np.zeros(M, bool)
    if depth3:                                       # super-managers (WP2)
        g2 = M // P.M2
        nb2 = N // P.M2
        sm_host = np.arange(P.M2) * nb2 + rng2.integers(0, nb2, P.M2)
        sm_genome = rng2.integers(0, P.G, P.M2)
        sm_patched = np.zeros(P.M2, bool)
    g2 = M // P.M2 if depth3 else M
    nb2 = N // P.M2 if depth3 else N

    def sm_collides(g):                              # super-manager on the same node as one of its managers
        return bool((host[g * g2:(g + 1) * g2] == sm_host[g]).any())

    if cross_h:
        host = pick_outside(np.arange(M), rng4, b, N)
        if depth3:
            sm_host = pick_outside(np.arange(P.M2), rng4, nb2, N)
            for g in range(P.M2):
                while sm_collides(g):
                    sm_host[g] = pick_outside(np.array([g]), rng4, nb2, N)[0]
        if d_diag is not None:
            d_diag = _d_realised(P, is_att, host, A, b)
    if chain:                                        # Queen -> (super-manager) -> manager -> worker
        if depth3:
            mgr_genome = child_genomes(np.repeat(sm_genome, g2), P.G, P.mu, rng5)
        ver_genome = child_genomes(np.repeat(mgr_genome, b), P.G, P.mu, rng5)
    dw, dm, ds = np.zeros(N, bool), np.zeros(M, bool), np.zeros(P.M2 if depth3 else 0, bool)
    # mslash / mslash_honest count slashes of managers AND super-managers (outputs mgr_slashed_n, mgr_slashed_honest_n);
    # learner_exposed counts first-level managers only, because only they learn.
    cnt = dict(reissued=0, respawns=0, rogue_spawned=0, rogue_accepted=0, mslash=0, mslash_honest=0,
               learner_exposed=0, host_viol=0, self_viol=0)
    fin = dict(rounds=0, w=0.0, m=0.0, s=0.0, tasks=0.0, bad=0.0, ev=0.0, caught=0.0)
    round_w, round_m = np.zeros(N, bool), np.zeros(M, bool)     # agents re-issued this round
    ca_ring = (A / N) if not P.ca_trusted else 0.0   # prob. an untrusted CA verdict is a ring verdict

    cool = np.zeros(N, np.int64)
    profit = np.zeros(N)
    vnet = np.zeros(N)                               # verifier-duty account: fees - audit costs (NOT in `profit`)
    nslash = np.zeros(N, np.int64)
    pending = np.zeros(N, bool)                      # unlinkable re-entry waiting for admission
    retired = np.zeros(N, bool)                      # ring retired after capital exhaustion
    ring_cap = P.ring_capital
    adm_credit = np.zeros(M)
    ring_retired_at = -1
    feat3 = (not P.linkable) or P.cooldown_growth != 1.0 or math.isfinite(P.ring_capital)
    fee_on = P.verifier_fee > 0 or P.strategic_lazy
    lz_x, lz_aud, lz_exp = P.lazy0, 0.0, 0.0
    lz_hist = []
    lazy_mgr = P.lazy if P.lazy_mgr < 0 else P.lazy_mgr
    S_v = P.lam * P.D
    learn_mgr = sa and uni                           # PREREG_v1_1 s.3: managers learn from the slashes applied
    S_learn = P.lam * P.D_m if learn_mgr else S_v
    no_comp = np.zeros(N, bool)
    acct = {"reward": 0.0, "work": 0.0, "slash": 0.0}   # accounting identity (diag only)

    # --- helpers ------------------------------------------------------------
    def glob(i, g=rng):  # random verifier from the whole network, never the node itself
        return pick_global(i, g, N)

    def local(i, g=rng):  # random verifier from the same subtree
        return pick_local(i, g, b)

    def cross(i, g=rng):  # random verifier from a different subtree
        return pick_cross(i, g, b, M)

    def v_ok(v, exploited):  # does this verifier actually detect a cheated task?
        ok = ~is_att[v]                       # ring members cover for each other
        if P.lazy > 0:
            ok &= rng.random(v.size) >= P.lazy  # lazy honest verifiers rubber-stamp
        if exploited:
            ok &= ~vcomp[v]                   # compromised genome approves everything
        if dfeat:
            ok &= ~dw[v]                      # drifted verifier approves everything
        return ok

    def mgr_bad(exploited):
        bad = np.zeros(M, bool)
        if hosted:
            bad |= is_att[host]               # manager hosted on an attacker node is corrupt
        if exploited:
            bad |= (mgr_genome == 0) & ~mgr_patched
        if dfeat:
            bad |= dm
        return bad

    def penalize(nodes, amount):
        nonlocal ring_cap
        if nodes.size:
            np.add.at(profit, nodes, -amount)
            acct["slash"] += amount * nodes.size
            if not feat3:
                cool[nodes] = P.delay
                return
            u, cnt = np.unique(nodes, return_counts=True)
            ringu = is_att[u]
            if math.isfinite(ring_cap):
                ring_cap -= amount * cnt[ringu].sum()
            d = np.rint(P.delay * P.cooldown_growth ** nslash[u]).astype(np.int64)
            nslash[u] += 1
            if not P.linkable:                      # fresh identity: no cooldown for the ring
                d[ringu] = 0
                if math.isfinite(P.admission_rate):
                    pending[u[ringu]] = True
            cool[u] = d

    def new_worker_genomes(ids, g):
        if chain:
            return child_genomes(mgr_genome[ids // b], P.G, P.mu, rng5)
        if P.genome_policy == "random":
            return g.integers(0, P.G, ids.size)
        par = mgr_genome[ids // b]
        cand = child_genomes(par, P.G, P.mu, g)
        if P.genome_policy == "diverse" and P.G > 1:
            cand = np.where(cand == par, (par + 1 + g.integers(0, P.G - 1, ids.size)) % P.G, cand)
        return cand

    def reissue_workers(ids, patch_on, g):
        if ids.size:
            ver_genome[ids] = new_worker_genomes(ids, g)
            ver_patched[ids] = patch_on
            dw[ids] = False

    def cross_mgr_hosts(ids):
        h = pick_outside(ids, rng4, b, N)
        if depth3:
            for j, i in enumerate(ids):
                while h[j] == sm_host[i // g2]:
                    h[j] = pick_outside(np.array([i]), rng4, b, N)[0]
        return h

    def cross_sm_hosts(ids):
        h = pick_outside(ids, rng4, nb2, N)
        for j, g in enumerate(ids):
            while (host[g * g2:(g + 1) * g2] == h[j]).any():
                h[j] = pick_outside(np.array([g]), rng4, nb2, N)[0]
        return h

    def replace_agents(kind, ids, patch_on, exploited):
        """Replace exposed manager ('m') or super-manager ('s') agents; sanctions by FIXED rule.
        legacy : host owner slashed lam*D_m if ring-hosted; with legacy_quirks=False also if merely lazy.
        uniform: host owner slashed lam*D_m unless the cause is a bug (genome flaw, drift) or hosting is trusted;
                 a ring-hosted manager is slashed even if also flawed (PREREG_v1_1 s.3).
        quarantine applies when the cause is drift (and the host is not ring). Returns slashes of honest, unflawed hosts."""
        nonlocal mgr_replacements, sm_replacements
        if ids.size == 0:
            return 0
        if kind == "m":
            hosts, gen, pat, drf = host[ids], mgr_genome[ids], mgr_patched[ids], dm[ids] if dfeat else None
        else:
            hosts, gen, pat, drf = sm_host[ids], sm_genome[ids], sm_patched[ids], ds[ids] if dfeat else None
        ring_h = is_att[hosts] & (hosted or (P.legacy_quirks and not sa))  # legacy slashed ring 'hosts' even when trusted
        comp_h = (gen == 0) & ~pat & exploited
        drift_h = drf if dfeat else np.zeros(ids.size, bool)
        if dfeat and P.quarantine == "none":
            keep = ~(drift_h & ~ring_h)
            ids, hosts, ring_h, comp_h, drift_h = ids[keep], hosts[keep], ring_h[keep], comp_h[keep], drift_h[keep]
            if ids.size == 0:
                return 0
        if uni:
            slash = (ring_h | (~comp_h & ~drift_h)) if hosted else np.zeros(ids.size, bool)
        else:
            if P.legacy_quirks:
                slash = ring_h.copy()
            else:
                slash = ring_h | (~ring_h & ~comp_h & ~drift_h)
            if P.exploit_mgr_slash:
                slash |= comp_h
        n_honest = int((slash & ~ring_h & ~comp_h & ~drift_h).sum())
        cnt["mslash"] += int(slash.sum())
        cnt["mslash_honest"] += n_honest
        penalize(hosts[slash], P.lam * P.D_m)
        if kind == "m":
            if cross_h:
                host[ids] = cross_mgr_hosts(ids)
                (rng2 if sa else rng).integers(0, b, ids.size)        # keep the other draws aligned across hostings
            else:
                host[ids] = ids * b + rng2.integers(0, b, ids.size) if sa else ids * b + rng.integers(0, b, ids.size)
            mgr_genome[ids] = rng2.integers(0, P.G, ids.size) if sa else rng.integers(0, P.G, ids.size)
            if chain and depth3:
                mgr_genome[ids] = child_genomes(sm_genome[ids // g2], P.G, P.mu, rng5)
            mgr_patched[ids] = patch_on
            dm[ids] = False
            round_m[ids] = True
            mgr_replacements += ids.size
        else:
            if cross_h:
                rng2.integers(0, nb2, ids.size)
                sm_host[ids] = cross_sm_hosts(ids)
            else:
                sm_host[ids] = ids * nb2 + rng2.integers(0, nb2, ids.size)
            sm_genome[ids] = rng2.integers(0, P.G, ids.size)
            sm_patched[ids] = patch_on
            ds[ids] = False
            cnt["reissued"] += ids.size
            sm_replacements += ids.size
        if dfeat and P.quarantine == "lineage" and drift_h.any():
            mids, wids = descendants(kind, ids[drift_h], b, g2, depth3)
            if mids.size:
                mids = mids.copy()
                if cross_h:
                    host[mids] = cross_mgr_hosts(mids)
                else:
                    host[mids] = mids * b + rng3.integers(0, b, mids.size)
                mgr_genome[mids] = (child_genomes(sm_genome[mids // g2], P.G, P.mu, rng5) if chain
                                    else rng3.integers(0, P.G, mids.size))
                mgr_patched[mids] = patch_on
                dm[mids] = False
                round_m[mids] = True
            reissue_workers(wids, patch_on, rng3)
            round_w[wids] = True
        return n_honest

    def drift_step(patch_on):
        """Acquisition + spread (from the state before the step), then respawn top-down, then rogue spawns."""
        if P.acq_rate > 0 or P.spread_rate > 0:
            glob_s = P.spread_scope == "global"
            sh_w = np.full(N, dw.mean()) if glob_s else np.repeat(dw.reshape(M, b).mean(1), b)
            sh_m = np.full(M, dm.mean()) if glob_s else np.repeat(dm.reshape(M // g2, g2).mean(1), g2)
            sh_s = np.full(ds.size, ds.mean() if ds.size else 0.0)
            for state, share in ((dw, sh_w), (dm, sh_m), (ds, sh_s)):
                if state.size:
                    prob = 1.0 - (1.0 - P.acq_rate) * (1.0 - P.spread_rate * share)
                    state |= rng3.random(state.size) < prob
        if P.respawn_rate > 0:
            if depth3:                                       # super-managers: issued clean by the Queen
                ids = np.nonzero(rng3.random(P.M2) < P.respawn_rate)[0]
                if ids.size:
                    sm_host[ids] = cross_sm_hosts(ids) if cross_h else ids * nb2 + rng3.integers(0, nb2, ids.size)
                    sm_genome[ids] = rng3.integers(0, P.G, ids.size)
                    sm_patched[ids] = patch_on
                    ds[ids] = False
                    cnt["respawns"] += ids.size
            resp = rng3.random(M) < P.respawn_rate
            inh = rng3.random(M) < P.inherit_drift
            ids = np.nonzero(resp)[0]
            if ids.size:
                dm[ids] = (ds[ids // g2] & inh[ids]) if depth3 else False
                host[ids] = cross_mgr_hosts(ids) if cross_h else ids * b + rng3.integers(0, b, ids.size)
                mgr_genome[ids] = (child_genomes(sm_genome[ids // g2], P.G, P.mu, rng5) if (chain and depth3)
                                   else rng3.integers(0, P.G, ids.size))
                mgr_patched[ids] = patch_on
                cnt["respawns"] += ids.size
            resp = rng3.random(N) < P.respawn_rate
            inh = rng3.random(N) < P.inherit_drift
            ids = np.nonzero(resp)[0]
            if ids.size:
                child = np.repeat(dm, b)[ids] & inh[ids]
                reissue_workers(ids, patch_on, rng3)
                dw[ids] = child
                cnt["respawns"] += ids.size
        if P.rogue_rate > 0:
            spawn = dm & (rng7.random(M) < P.rogue_rate)
            slot = rng7.integers(0, b, M)
            rejected = rng7.random(M) < P.registry_detect
            cnt["rogue_spawned"] += int(spawn.sum())
            ids = (np.arange(M) * b + slot)[spawn & ~rejected]
            if ids.size:
                ver_genome[ids] = (child_genomes(mgr_genome[ids // b], P.G, P.mu, rng7) if chain
                                   else rng7.integers(0, P.G, ids.size))
                ver_patched[ids] = patch_on
                dw[ids] = True
                cnt["rogue_accepted"] += ids.size

    # --- counters (index 0 = before exploit, 1 = after) ---------------------
    keys = ["tasks", "cheated", "caught", "bad", "aud1", "aud2", "wrong", "wcaught", "badw", "hp", "l2",
            "lazyaud", "dil"]
    st = {k: np.zeros(2) for k in keys}
    mgr_replacements = 0
    sm_replacements = 0
    W = P.trace_window if P.trace_window > 0 else (50 if P.exploit_round >= 0 else 0)
    nW = int(math.ceil(P.rounds / W)) if W else 0
    win = {k: np.zeros(nW) for k in ["tasks", "events", "caught", "bad", "active", "mgrbad", "comp", "lazy", "rounds"]}

    pick = {"flat": glob, "hier_local": local, "hier_cross": cross, "sup_parent": None}[P.arch]

    for t in range(P.rounds):
        exploited = P.exploit_round >= 0 and t >= P.exploit_round
        ph = int(exploited)
        vcomp = ((ver_genome == 0) & ~ver_patched) if exploited else no_comp
        patch_on = exploited and (t >= P.exploit_round + P.patch_delay)
        if patch_on:                                   # recovery: compromised agents replaced by clean ones
            ver_patched |= vcomp & (rng2.random(N) < P.patch_rate)
            mgr_patched |= (mgr_genome == 0) & ~mgr_patched & (rng2.random(M) < P.patch_rate)
            if depth3:
                sm_patched |= (sm_genome == 0) & ~sm_patched & (rng2.random(P.M2) < P.patch_rate)
            vcomp = (ver_genome == 0) & ~ver_patched
        if dfeat:
            round_w[:] = False
            round_m[:] = False
            drift_step(patch_on)
            if exploited:
                vcomp = (ver_genome == 0) & ~ver_patched
        cooling = cool > 0
        inactive = cooling
        if feat3:
            if math.isfinite(P.admission_rate):        # token bucket: r credits / subtree / round (burst capacity max(1, r))
                adm_credit = np.minimum(adm_credit + P.admission_rate, max(1.0, P.admission_rate))
            if pending.any():                          # admission control: at most r fresh identities / subtree / round (long-run)
                pi = np.nonzero(pending & ~cooling)[0]
                if pi.size:
                    pi = pi[np.lexsort((rng2.random(pi.size), pi // b))]
                    sub = pi // b
                    first = np.r_[0, np.nonzero(np.diff(sub))[0] + 1]
                    rank = np.arange(pi.size) - np.repeat(first, np.diff(np.r_[first, pi.size]))
                    ok = rank < np.floor(adm_credit[sub])
                    pending[pi[ok]] = False
                    np.subtract.at(adm_credit, sub[ok], 1.0)
            inactive = cooling | pending | retired
        idx = np.nonzero(~inactive)[0]
        cool[cooling] -= 1
        n = idx.size
        if n == 0:
            continue

        cheated = is_att[idx] & (rng.random(n) < P.q)
        if P.cheat_only_where_manager_corrupt and P.arch != "flat":   # WP5 targeted cheating
            ring_m = is_att[host] if hosted else np.zeros(M, bool)
            cheated &= ring_m[idx // b]
        cost = np.where(cheated, 0.0, P.c_h)
        wrong = np.zeros(n, bool)
        if exploited and P.exploit_mode == "blind_and_wrong":          # WP1: compromised honest workers err
            wrong = (~is_att[idx]) & vcomp[idx] & (rng2.random(n) < P.f_bug)
        if dfeat:                                                       # drifted honest workers err too
            wrong |= (~is_att[idx]) & dw[idx] & (rng3.random(n) < P.f_bug)

        if P.churn > 0 and P.arch != "flat":
            ch = np.nonzero(rng.random(M) < P.churn)[0]
            if ch.size:
                if cross_h:
                    rng.integers(0, b, ch.size)
                    host[ch] = cross_mgr_hosts(ch)
                else:
                    host[ch] = ch * b + rng.integers(0, b, ch.size)
        if P.arch != "flat" and math.isfinite(P.rotation_period) and t > 0 and t % int(P.rotation_period) == 0:
            if cross_h:
                rng2.integers(0, b, M)
                host[:] = cross_mgr_hosts(np.arange(M))
            else:
                host[:] = np.arange(M) * b + rng2.integers(0, b, M)     # WP2 rotation

        audited = rng.random(n) < P.p
        n2 = nl2 = 0
        v1_lazy = None
        nlazy_exposed = 0

        if not sa:
            v1 = pick(idx)
            if (not P.legacy_quirks) and inactive.any():                # Q2 fix: verifiers only from active nodes
                act = ~inactive
                bad_v = ~act[v1]
                tries = 0
                while bad_v.any() and tries < 30:
                    k = np.nonzero(bad_v)[0]
                    v1[k] = pick(idx[k], rng2)
                    bad_v = ~act[v1]
                    tries += 1
                audited &= ~bad_v                                       # no verifier available -> no audit
            hp = None
            audited_real = audited
            if P.h > 0:                                                 # honeypots replace some assignments
                hp = audited & (rng2.random(n) < P.h)
                audited_real = audited & ~hp
            if P.arch == "flat":
                gate = np.ones(n, bool)
                mb = 0.0
            else:
                bad = mgr_bad(exploited)
                gate = ~bad[idx // b]              # a corrupt manager suppresses reports
                mb = bad.mean()
            if P.strategic_lazy:
                v1_lazy = rng2.random(n) < lz_x
                vok = ~is_att[v1] & ~v1_lazy & ~vcomp[v1]
                if dfeat:
                    vok &= ~dw[v1]
            else:
                vok = v_ok(v1, exploited)
            c1 = audited_real & cheated & vok & gate
            c1w = audited_real & wrong & vok & gate
            caught = c1.copy()
            wcaught = c1w.copy()

            if P.a > 0:
                approved = audited_real & ~c1 & ~c1w
                sel = np.nonzero(approved & (rng.random(n) < P.a))[0]
                n2 = sel.size
                if n2:
                    v2 = glob(idx[sel])                 # queen layer: global independent re-check
                    v2ok = v_ok(v2, exploited)
                    conflict = sel[(cheated[sel] | wrong[sel]) & v2ok]
                    caught[conflict[cheated[conflict]]] = True
                    wcaught[conflict[wrong[conflict]]] = True
                    gate_c = gate[conflict]
                    pv = conflict[gate_c]
                    if dfeat:
                        pv = pv[~dw[v1[pv]]]                # drift is a bug: never slashed
                    penalize(v1[pv], P.lam * P.D)       # verifier at fault
                    if v1_lazy is not None:
                        nlazy_exposed += int((v1_lazy[pv] & ~is_att[v1[pv]] & ~vcomp[v1[pv]]).sum())
                    if P.arch != "flat" and (~gate_c).any():            # manager at fault -> replace it
                        mm = np.unique(idx[conflict[~gate_c]] // b)
                        replace_agents("m", mm, patch_on, exploited)
                    if fee_on:
                        np.add.at(vnet, v2, P.verifier_fee - P.c_v * v2ok)
                        st["dil"][ph] += v2ok.sum()
            if hp is not None:
                hit = hp & ~vok                          # verifier approved a planted known-bad task
                if not P.honeypot_hits_ring:
                    hit &= ~is_att[v1]
                if dfeat:
                    hit &= ~dw[v1]
                penalize(v1[hit], S_v)
                if v1_lazy is not None:
                    nlazy_exposed += int((hit & v1_lazy & ~is_att[v1] & ~vcomp[v1]).sum())
            if fee_on:
                np.add.at(vnet, v1[audited], P.verifier_fee - P.c_v * vok[audited])
                st["dil"][ph] += vok[audited].sum()
            if P.strategic_lazy:
                chooser = audited & ~is_att[v1] & ~vcomp[v1]
                if dfeat:
                    chooser &= ~dw[v1]
                nlazy_choose = int((chooser & v1_lazy).sum())
        else:  # ---- sup_parent: the manager (parent) audits its children --------------------------
            m = idx // b
            ring_t = is_att[host[m]] if hosted else np.zeros(n, bool)
            comp_t = ((mgr_genome[m] == 0) & ~mgr_patched[m]) if exploited else np.zeros(n, bool)
            corrupt = ring_t | comp_t
            drift_t = dm[m] if dfeat else np.zeros(n, bool)
            if dfeat:
                corrupt = corrupt | drift_t
            hp = None
            audited_real = audited
            if P.h > 0:
                hp = audited & (rng2.random(n) < P.h)
                audited_real = audited & ~hp
            if P.strategic_lazy and not (uni and not hosted):     # uniform rule: trusted managers do not learn
                v1_lazy = rng2.random(n) < lz_x
            elif lazy_mgr > 0:
                v1_lazy = rng2.random(n) < lazy_mgr
            else:
                v1_lazy = np.zeros(n, bool)
            vok = ~corrupt & ~v1_lazy
            mb = float(((is_att[host] if hosted else np.zeros(M, bool)) |
                        ((mgr_genome == 0) & ~mgr_patched if exploited else np.zeros(M, bool)) |
                        (dm if dfeat else False)).mean())
            c1 = audited_real & cheated & vok
            c1w = audited_real & wrong & vok
            caught = c1.copy()
            wcaught = c1w.copy()
            approved = audited_real & ~c1 & ~c1w
            bad_task = cheated | wrong
            conf = np.zeros(n, bool)
            af_m = np.zeros(n, bool)            # tasks whose manager approved a bad result that was caught above
            af_s = np.zeros(n, bool)

            def ca_verdict(mask):               # central auditor: deterministic re-execution (trusted by assumption)
                if P.ca_trusted:
                    return np.ones(n, bool)
                return rng2.random(n) >= ca_ring

            if P.a1 > 0:
                sel1 = approved & (rng2.random(n) < P.a1)
                if not depth3:
                    n2 += int(sel1.sum())
                    conf1 = sel1 & bad_task & ca_verdict(sel1)
                    af_m |= conf1
                    conf |= conf1
                else:
                    nl2 += int(sel1.sum())
                    s = m // g2
                    s_ring = is_att[sm_host[s]] if hosted else np.zeros(n, bool)
                    s_comp = ((sm_genome[s] == 0) & ~sm_patched[s]) if exploited else np.zeros(n, bool)
                    s_lazy = (rng2.random(n) < P.lazy) if P.lazy > 0 else np.zeros(n, bool)
                    sok = ~(s_ring | s_comp) & ~s_lazy
                    if dfeat:
                        sok &= ~ds[s]
                    conf1 = sel1 & bad_task & sok
                    af_m |= conf1
                    conf |= conf1
                    if P.a2 > 0:
                        sel2 = sel1 & ~conf1 & (rng2.random(n) < P.a2)
                        n2 += int(sel2.sum())
                        conf2 = sel2 & bad_task & ca_verdict(sel2)
                        af_m |= conf2
                        af_s |= conf2
                        conf |= conf2
            if P.a_direct > 0:
                seld = approved & ~conf & (rng2.random(n) < P.a_direct)
                n2 += int(seld.sum())
                confd = seld & bad_task & ca_verdict(seld)
                af_m |= confd
                conf |= confd
            caught[conf & cheated] = True
            wcaught[conf & wrong] = True
            hit = None
            if hp is not None:
                hit = hp & ~vok
                if not P.honeypot_hits_ring:
                    hit &= ~ring_t
            nslashed_honest = 0
            if uni:                                   # conflicts and honeypot hits: one sanction per manager per round
                exposed = m[af_m] if hit is None else np.concatenate([m[af_m], m[hit]])
                if exposed.size:
                    nslashed_honest = replace_agents("m", np.unique(exposed), patch_on, exploited)
                if af_s.any():
                    replace_agents("s", np.unique((m // g2)[af_s]), patch_on, exploited)
            else:
                if af_m.any():
                    replace_agents("m", np.unique(m[af_m]), patch_on, exploited)
                if af_s.any():
                    replace_agents("s", np.unique((m // g2)[af_s]), patch_on, exploited)
                if hit is not None and hosted:
                    penalize(host[m[hit & ~drift_t]], S_v)
            if P.strategic_lazy:
                chooser = audited & ~corrupt
                nlazy_choose = int((chooser & v1_lazy).sum())
                if uni:                               # learners use exactly the slashes applied
                    nlazy_exposed = nslashed_honest
                    cnt["learner_exposed"] += nlazy_exposed
                else:
                    nlazy_exposed += int((conf & af_m & v1_lazy & ~corrupt).sum())
                    if hit is not None:
                        nlazy_exposed += int((hit & v1_lazy & ~corrupt).sum())
            if fee_on and hosted:
                np.add.at(vnet, host[m[audited]], P.verifier_fee - P.c_v * vok[audited])
                st["dil"][ph] += vok[audited].sum()
            elif fee_on:
                st["dil"][ph] += vok[audited].sum()

        rej = caught | wcaught
        profit[idx] += np.where(rej, 0.0, P.R) - cost
        acct["reward"] += P.R * (~rej).sum()
        acct["work"] += cost.sum()
        penalize(idx[caught], P.lam * P.D)

        if dfeat:
            if P.quarantine != "none" and wcaught.any():          # a drifted worker is exposed by a caught wrong result
                ex = idx[wcaught]
                ex = ex[dw[ex]]
                reissue_workers(ex, patch_on, rng3)
                round_w[ex] = True
            cnt["reissued"] += int(round_w.sum()) + int(round_m.sum())
            if t >= P.rounds - P.final_window:
                fin["rounds"] += 1
                fin["w"] += dw.mean()
                fin["m"] += dm.mean()
                fin["s"] += ds.mean() if ds.size else 0.0
                fin["tasks"] += n
                fin["bad"] += (cheated & ~caught).sum() + (wrong & ~wcaught).sum()
                fin["ev"] += cheated.sum() + wrong.sum()
                fin["caught"] += caught.sum() + wcaught.sum()
        if P.diag and cross_h:
            cnt["host_viol"] += int((host // b == np.arange(M)).sum())
            if depth3:
                cnt["host_viol"] += int((sm_host // nb2 == np.arange(P.M2)).sum())
                cnt["self_viol"] += int((host == np.repeat(sm_host, g2)).sum())

        if P.strategic_lazy and not (learn_mgr and not hosted):                    # replicator step on realised outcomes (class-level estimates)
            lz_aud = P.est_decay * lz_aud + nlazy_choose
            lz_exp = P.est_decay * lz_exp + nlazy_exposed
            pexp = lz_exp / lz_aud if lz_aud > 0 else 0.0
            gain = (P.c_v - S_learn * pexp) / max(P.c_v, 1e-9)   # (U_lazy - U_diligent)/c_v ; the fee cancels
            lz_x = float(min(0.999, max(0.001, lz_x + P.eta * lz_x * (1 - lz_x) * gain)))
            st["lazyaud"][ph] += nlazy_choose
        if math.isfinite(ring_cap) and ring_cap <= 0 and ring_retired_at < 0:
            retired |= is_att
            ring_retired_at = t

        st["tasks"][ph] += n
        st["cheated"][ph] += cheated.sum()
        st["caught"][ph] += caught.sum()
        st["bad"][ph] += (cheated & ~caught).sum()
        st["aud1"][ph] += audited.sum()
        st["aud2"][ph] += n2
        st["wrong"][ph] += wrong.sum()
        st["wcaught"][ph] += wcaught.sum()
        st["badw"][ph] += (wrong & ~wcaught).sum()
        st["hp"][ph] += 0 if hp is None else hp.sum()
        st["l2"][ph] += nl2
        if W:
            w = t // W
            win["tasks"][w] += n
            win["events"][w] += cheated.sum() + wrong.sum()
            win["caught"][w] += caught.sum() + wcaught.sum()
            win["bad"][w] += (cheated & ~caught).sum() + (wrong & ~wcaught).sum()
            win["active"][w] += n
            win["mgrbad"][w] += mb
            win["comp"][w] += vcomp.mean()
            win["lazy"][w] += lz_x
            win["rounds"][w] += 1
            if dfeat:
                for key, state in (("drift_w", dw), ("drift_m", dm), ("drift_s", ds)):
                    if key not in win:
                        win[key] = np.zeros(nW)
                    win[key][w] += state.mean() if state.size else 0.0

    hon = ~is_att
    rate_h = profit[hon].mean() / P.rounds
    rate_a = profit[is_att].mean() / P.rounds if A > 0 else np.nan
    tot = {k: st[k].sum() for k in keys}
    out = {
        "rate_honest": rate_h,
        "rate_attacker": rate_a,
        "advantage": rate_a - rate_h if A > 0 else np.nan,
        "detect": tot["caught"] / tot["cheated"] if tot["cheated"] else np.nan,
        "bad_per_1000": 1000 * (tot["bad"] + tot["badw"]) / tot["tasks"],
        "bad_per_caught": tot["bad"] / tot["caught"] if tot["caught"] else np.nan,
        "aud1_per_task": tot["aud1"] / tot["tasks"],
        "aud2_per_task": tot["aud2"] / tot["tasks"],
        "mgr_replacements": mgr_replacements,
        "attackers": A,
    }
    # ---- v2 output keys (additive) ----
    ev = tot["cheated"] + tot["wrong"]
    out["detect_bad"] = (tot["caught"] + tot["wcaught"]) / ev if ev else np.nan
    out["bad_wrong_per_1000"] = 1000 * tot["badw"] / tot["tasks"]
    out["aud_l2_per_task"] = tot["l2"] / tot["tasks"]
    out["hp_per_task"] = tot["hp"] / tot["tasks"]
    out["fees_per_task"] = P.verifier_fee * (tot["aud1"] + tot["aud2"] + tot["l2"]) / tot["tasks"]
    out["sm_replacements"] = sm_replacements
    if fee_on:
        out["rate_honest_vnet"] = vnet[hon].mean() / P.rounds
        out["rate_ring_vnet"] = vnet[is_att].mean() / P.rounds if A > 0 else np.nan
        out["vnet_sum"] = float(vnet.sum())
        out["audit_cost_total"] = float(P.c_v * tot["dil"])
        out["fees_total"] = float(P.verifier_fee * (tot["aud1"] + tot["aud2"] + tot["l2"]))
    if P.strategic_lazy:
        out["lazy_share_final"] = lz_x
    if math.isfinite(P.ring_capital):
        net = float(profit[is_att].sum()) if A > 0 else 0.0
        out["ring_roi"] = net / P.ring_capital
        out["bad_per_capital"] = (tot["bad"]) / P.ring_capital
        out["ring_retired_round"] = ring_retired_at
    if dfeat:                                            # new keys only when the feature is on
        r_ = max(fin["rounds"], 1)
        out["drift_w"], out["drift_m"], out["drift_s"] = fin["w"] / r_, fin["m"] / r_, fin["s"] / r_
        out["bad_per_1000_final"] = 1000 * fin["bad"] / max(fin["tasks"], 1)
        out["detect_final"] = fin["caught"] / fin["ev"] if fin["ev"] else np.nan
        out["reissued"] = cnt["reissued"]
        out["reissued_per_task"] = cnt["reissued"] / tot["tasks"]
        out["respawns"] = cnt["respawns"]
        out["rogue_spawned"], out["rogue_accepted"] = cnt["rogue_spawned"], cnt["rogue_accepted"]
    if P.diag and cross_h:
        out["host_violations"], out["self_audit_violations"] = cnt["host_viol"], cnt["self_viol"]
    if P.diag and uni:
        out["mgr_slashed_n"], out["mgr_slashed_honest_n"] = cnt["mslash"], cnt["mslash_honest"]
        out["learner_exposed_n"], out["learner_S"] = cnt["learner_exposed"], S_learn
    if P.diag and A > 0:
        out["d_pred_realised"] = d_diag
        out["adv_pred_realised"] = P.c_h - d_diag * (P.R + P.lam * P.D)
    if P.diag:
        out["acct_profit_sum"] = float(profit.sum())
        out["acct_expected"] = acct["reward"] - acct["work"] - acct["slash"]
    if P.exploit_round >= 0:
        out["detect_post"] = st["caught"][1] / st["cheated"][1] if st["cheated"][1] else np.nan
        out["bad_per_1000_post"] = 1000 * (st["bad"][1] + st["badw"][1]) / st["tasks"][1]
        evp = st["cheated"][1] + st["wrong"][1]
        out["detect_bad_post"] = (st["caught"][1] + st["wcaught"][1]) / evp if evp else np.nan
        evw = win["events"]
        with np.errstate(invalid="ignore", divide="ignore"):
            wd = np.where(evw > 0, win["caught"] / evw, np.nan)
        pre_w = [w for w in range(nW) if (w + 1) * W <= P.exploit_round]
        pe = evw[pre_w].sum() if pre_w else 0
        rec = np.nan
        if pe > 0:
            base = win["caught"][pre_w].sum() / pe
            for w in range(nW):
                if w * W >= P.exploit_round and not np.isnan(wd[w]) and wd[w] >= 0.9 * base:
                    rec = float((w + 1) * W - P.exploit_round)
                    break
        out["recovery_time"] = rec
    if P.trace_window > 0:
        r = np.maximum(win["rounds"], 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            out["trace"] = {
                "detect": np.where(win["events"] > 0, win["caught"] / win["events"], np.nan),
                "bad_rate": win["bad"] / np.maximum(win["tasks"], 1),
                "n_tasks": win["tasks"],
                "n_active": win["active"] / r,
                "mgr_bad_share": win["mgrbad"] / r,
                "genome_share": win["comp"] / r,
                "lazy_share": win["lazy"] / r,
            }
            for key in ("drift_w", "drift_m", "drift_s"):
                if key in win:
                    out["trace"][key] = win[key] / r
    return out


def cost_per_task(res: dict, arch: str, kappa: float, c_v: float = 1.0) -> float:
    """Verification cost per task = compute (re-execution) + kappa * coordination.
    kappa = coordination cost of one GLOBAL audit relative to its compute cost (assumption)."""
    comp = (res["aud1_per_task"] + res["aud2_per_task"]) * c_v
    coord = kappa * c_v * (COORD_W[arch] * res["aud1_per_task"] + res["aud2_per_task"])
    return comp + coord


def cost_per_task_v2(res: dict, P: Params, kappa: float) -> float:
    """v2 cost per task (generalises cost_per_task; identical for legacy architectures with default weights):
        compute = c_v (aud1 + aud_l2 + aud_ca)
        coord   = kappa c_v (w_arch aud1 + k_l2 aud_l2 + 1.0 aud_ca)
        honeypot production = c_h * (planted tasks per task)            (verifier fees are NOT included: transfers)"""
    w = {"flat": P.k_flat, "hier_local": P.k_local, "hier_cross": P.k_cross, "sup_parent": P.k_parent}[P.arch]
    if P.arch == "sup_parent" and P.mgr_host == "cross_subtree":
        w = P.k_host
    a1, l2, ca = res["aud1_per_task"], res.get("aud_l2_per_task", 0.0), res["aud2_per_task"]
    comp = P.c_v * (a1 + l2 + ca)
    coord = kappa * P.c_v * (w * a1 + P.k_l2 * l2 + 1.0 * ca)
    return comp + coord + P.c_h * res.get("hp_per_task", 0.0)


def avg(P: Params, seeds=(0, 1, 2), **over) -> dict:
    """Average numeric results over seeds."""
    runs = [simulate(replace(P, seed=s, **over)) for s in seeds]
    keys = [k for k in runs[0].keys() if k != "trace"]
    return {k: float(np.nanmean([r[k] for r in runs])) for k in keys}


# ----------------------------------------------------------------------------
# v2 utilities: seeds, statistics, closed forms, bisection
# ----------------------------------------------------------------------------


def run_seeds(P: Params, seeds, **over) -> list:
    """Per-seed results (list of dicts, trace dropped)."""
    out = []
    for s in seeds:
        r = simulate(replace(P, seed=s, **over))
        r.pop("trace", None)
        out.append(r)
    return out


def mean_se(vals):
    """NaN-aware mean and standard error."""
    v = np.asarray([x for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x))], float)
    if v.size == 0:
        return float("nan"), float("nan")
    if v.size == 1:
        return float(v[0]), float("nan")
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(v.size))


def _hyper_pmf(Npop, Kpop, n, k):
    if k < 0 or k > n or k > Kpop or n - k > Npop - Kpop:
        return 0.0
    return math.comb(Kpop, k) * math.comb(Npop - Kpop, n - k) / math.comb(Npop, n)


def theory_detection(P: Params) -> float:
    """EXPECTED detection probability per cheat of a ring node (a=0, lazy=0, q=1, no churn/rotation/exploit/delay).

        d = p * P(verifier honest) * P(manager not bad)                         [per ring node, then averaged]
    flat        : P(verifier honest) = 1 - (A-1)/(N-1);               manager n/a
    hier_local  : 1 - (K_s-1)/(b-1)         (sibling in the same subtree; K_s = ring nodes in the node's subtree)
    hier_cross  : 1 - (A-K_s)/(N-b)         (uniform node of another subtree)
    sup_parent  : 1                          (the verifier IS the manager)
    manager     : in_subtree hosting: 1 - K_s/b (host uniform in the subtree, ring w.p. K_s/b, may be the node itself);
                  trusted hosting: 1.
    spread      : K_s = 1 + Y, Y ~ Hypergeometric(N-1, A-1, b-1)  (size-biased subtree of a uniformly drawn ring node)
    clustered   : deterministic rule of the code: per = max(1, round(density*b)), ceil(A/per) subtrees, all but the
                  last hold `per` ring nodes, the last holds the rest; a ring node lies in subtree s w.p. K_s/A.
    Only the manager's hosting node is random (uniform in the subtree, drawn once per run)."""
    N, M = P.N, P.M
    b = N // M
    A = int(round(P.f_att * N))
    if A == 0:
        return float("nan")
    groups = []  # (K_s, weight over ring nodes)
    if P.placement == "spread":
        for y in range(0, min(A - 1, b - 1) + 1):
            groups.append((1 + y, _hyper_pmf(N - 1, A - 1, b - 1, y)))
    else:
        per = max(1, int(round(P.density * b)))
        n_sub = int(math.ceil(A / per))
        sizes = [per] * (n_sub - 1) + [A - per * (n_sub - 1)]
        groups = [(k, k / A) for k in sizes]
    d = 0.0
    for K, w in groups:
        if P.arch == "flat":
            ver = 1.0 - (A - 1) / (N - 1)
        elif P.arch == "hier_local":
            ver = 1.0 - (K - 1) / (b - 1)
        elif P.arch == "hier_cross":
            ver = 1.0 - (A - K) / (N - b)
        else:
            ver = 1.0
        if P.arch == "flat" or P.mgr_host == "trusted":
            mok = 1.0
        elif P.mgr_host == "in_subtree":
            mok = 1.0 - K / b
        else:                                             # cross: host uniform outside the own subtree
            mok = 1.0 - (A - K) / (N - b)
        d += w * P.p * ver * mok
    return d


def theory_advantage(P: Params) -> float:
    """advantage = c_h - d (R + S), S = lam*D  (per ring node, delay=0)."""
    return P.c_h - theory_detection(P) * (P.R + P.lam * P.D)


def min_secure_p(P: Params, seeds, lo: float = 0.01, hi: float = 0.5, tol: float = 0.0025, **over):
    """Smallest first-level audit probability p with ring advantage <= 0, by bisection, PER SEED
    (advantage(p) is expected to be non-increasing in p; same seed = common random numbers across p).
    Returns dict: p_mean, p_se, p_lo95, p_hi95 (t-interval), n_censored (seeds still insecure at hi), per_seed list."""
    pre = replace(P, **over)
    per = []
    cens = 0
    for s in seeds:
        a_hi = simulate(replace(pre, seed=s, p=hi))["advantage"]
        if a_hi > 0:
            per.append(hi)
            cens += 1
            continue
        l, h_ = lo, hi
        while h_ - l > tol:
            mid = 0.5 * (l + h_)
            if simulate(replace(pre, seed=s, p=mid))["advantage"] <= 0:
                h_ = mid
            else:
                l = mid
        per.append(h_)
    m, se = mean_se(per)
    tcrit = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23,
             11: 2.20, 14: 2.14, 19: 2.09, 29: 2.05}
    df = len(per) - 1
    tc = tcrit.get(df) or (2.0 if df > 29 else min(v for k, v in tcrit.items() if k >= df))
    return dict(p_mean=m, p_se=se, p_lo95=m - tc * se if se == se else float("nan"),
                p_hi95=m + tc * se if se == se else float("nan"), n_censored=cens, per_seed=per)


# ----------------------------------------------------------------------------
# Experiments
# ----------------------------------------------------------------------------


def exp0_validation(outdir, plt, pd):
    """E0: flat sampling, rational cheater. Simulation vs closed-form break-even.
    Theory (flat, a=0, no laziness): advantage = c_h - d (R + S),  d = p (1 - f_eff),  S = lam*D."""
    ps = [0.01, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30, 0.40]
    Ss = [1, 2, 4, 6, 8, 12, 16, 24]
    base = Params(N=400, M=20, rounds=1500, f_att=0.05, arch="flat", a=0.0)
    rows = []
    for S in Ss:
        for p in ps:
            r = avg(base, seeds=(0, 1), p=p, D=S, lam=1.0)
            f_eff = (r["attackers"] - 1) / (base.N - 1)       # chance a verifier is a ring member
            d = p * (1 - f_eff)
            theory = base.c_h - d * (base.R + S)
            rows.append(dict(p=p, S=S, sim=r["advantage"], theory=theory, detect=r["detect"]))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e0_validation.csv", index=False)
    err = (df.sim - df.theory).abs()
    corr = np.corrcoef(df.sim, df.theory)[0, 1]
    msg = f"E0 validation: corr(sim, theory)={corr:.4f}, mean|err|={err.mean():.4f}, max|err|={err.max():.4f}"
    print(msg)

    # figure: heatmap of simulated advantage + theoretical zero contour
    H = df.pivot(index="S", columns="p", values="sim").loc[Ss, ps]
    fig, ax = plt.subplots(figsize=(7.4, 5))
    vmax = 1.5   # clip colour scale so the region around the break-even line stays readable
    im = ax.imshow(H.values, origin="lower", aspect="auto", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
    ax.set_xticks(range(len(ps)), [str(x) for x in ps])
    ax.set_yticks(range(len(Ss)), [str(x) for x in Ss])
    ax.set_xlabel("audit probability p")
    ax.set_ylabel("slash S (= deposit at risk)")
    f = (base.f_att * base.N - 1) / (base.N - 1)
    xs = np.linspace(0, len(ps) - 1, 200)
    # theoretical break-even p*(S) = c_h / ((R+S)(1-f)); map p to fractional x-index
    p_star = base.c_h / ((base.R + np.array(Ss)) * (1 - f))
    xi = np.interp(p_star, ps, range(len(ps)))
    ax.plot(xi, range(len(Ss)), "k--", lw=2, label="theory: cheating breaks even")
    ax.set_xlim(-0.5, len(ps) - 0.5)
    ax.set_ylim(-0.5, len(Ss) - 0.5)
    ax.legend(loc="upper right")
    cb = fig.colorbar(im)
    cb.set_label("cheater advantage over honest (profit/round, clipped at +/-1.5)\nred = cheating pays, blue = honesty pays")
    ax.set_title("E0 - Flat sampling: where cheating stops paying\n(simulation vs closed-form boundary)")
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e0_breakeven_heatmap.png", dpi=150)
    plt.close(fig)
    return msg


def exp1_damage_and_cooldown(outdir, plt, pd):
    """E1: how much damage before a cheater is caught, and does an admission cooldown help?"""
    base = Params(N=400, M=20, rounds=2500, f_att=0.05, p=0.05, D=5.0, lam=1.0, arch="flat")
    rows = []
    for q in [0.05, 0.1, 0.25, 0.5, 1.0]:
        r = avg(base, seeds=(0, 1, 2), q=q)
        f_eff = (r["attackers"] - 1) / (base.N - 1)
        d = base.p * (1 - f_eff)
        rows.append(dict(q=q, bad_per_identity_sim=r["bad_per_caught"], theory=(1 - d) / d,
                         detect=r["detect"], adv=r["advantage"]))
    d1 = pd.DataFrame(rows)
    d1.to_csv(f"{outdir}/e1_damage_vs_q.csv", index=False)
    rows = []
    for delay in [0, 5, 10, 20, 50, 100]:
        r = avg(base, seeds=(0, 1, 2), delay=delay, q=1.0)
        rows.append(dict(delay=delay, attacker_rate=r["rate_attacker"], honest_rate=r["rate_honest"],
                         advantage=r["advantage"], bad_per_1000=r["bad_per_1000"]))
    d2 = pd.DataFrame(rows)
    d2.to_csv(f"{outdir}/e1_cooldown.csv", index=False)

    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axs[0]
    ax.plot(d1.q, d1.bad_per_identity_sim, "o-", label="simulation")
    ax.plot(d1.q, d1.theory, "k--", label="theory (1-d)/d")
    ax.set_xscale("log")
    ax.set_xlabel("cheating rate q (fraction of tasks cheated)")
    ax.set_ylabel("bad results accepted\nbefore the identity is caught")
    ax.set_title("Sneaky cheating does not increase damage per identity")
    ax.set_ylim(0, max(d1.theory.max(), d1.bad_per_identity_sim.max()) * 1.3)
    ax.legend()
    ax = axs[1]
    ax.plot(d2.delay, d2.attacker_rate, "o-", color="tab:red", label="attacker (always cheats)")
    ax.axhline(d2.honest_rate.mean(), color="tab:blue", ls="--", label="honest node")
    ax.set_xlabel("admission cooldown after ejection (rounds)")
    ax.set_ylabel("profit per round")
    ax.set_title("A re-entry cooldown makes Sybil re-entry costly")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e1_damage_cooldown.png", dpi=150)
    plt.close(fig)
    print("E1 done")
    return d1, d2


def exp2_verifier_dilemma(outdir, plt, pd):
    """E2: flat sampling with lazy verifiers and a colluding ring; effect of auditing the auditors."""
    base = Params(N=600, M=20, rounds=1500, p=0.10, D=10.0, arch="flat")
    rows = []
    for f in [0.05, 0.10, 0.20, 0.30]:
        for lazy in [0.0, 0.2, 0.4, 0.6]:
            for a in [0.0, 0.2, 0.5]:
                r = avg(base, seeds=(0, 1), f_att=f, lazy=lazy, a=a)
                rows.append(dict(f_att=f, lazy=lazy, a=a, detect=r["detect"], adv=r["advantage"],
                                 cost=r["aud1_per_task"] + r["aud2_per_task"]))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e2_verifier_dilemma.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    sub = df[df.f_att == 0.10]
    for a, g in sub.groupby("a"):
        axs[0].plot(g.lazy, g.detect, "o-", label=f"re-check a={a}")
    axs[0].set_xlabel("fraction of lazy (rubber-stamping) honest verifiers")
    axs[0].set_ylabel("detection rate per cheated task")
    axs[0].set_title("Verifier's dilemma (10% colluding ring)")
    axs[0].legend()
    sub = df[df.lazy == 0.2]
    for a, g in sub.groupby("a"):
        axs[1].plot(g.f_att, g.detect, "o-", label=f"re-check a={a}")
    axs[1].set_xlabel("fraction of nodes in the colluding ring")
    axs[1].set_ylabel("detection rate per cheated task")
    axs[1].set_title("Collusion (20% lazy verifiers)")
    axs[1].legend()
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e2_verifier_dilemma.png", dpi=150)
    plt.close(fig)
    print("E2 done")
    return df


ARCHS = [  # label, arch, mgr_host
    ("flat", "flat", "in_subtree"),
    ("hier_local", "hier_local", "in_subtree"),
    ("hier_cross", "hier_cross", "in_subtree"),
    ("hier_cross_trusted_mgr", "hier_cross", "trusted"),
]
SCENARIOS = [  # label, placement, density
    ("spread", "spread", 0.5),
    ("clustered_50", "clustered", 0.5),
    ("clustered_80", "clustered", 0.8),
]
P_GRID = [0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.14, 0.16, 0.18, 0.20, 0.25, 0.30, 0.40, 0.50]
KAPPAS = [0.0, 0.5, 1.0, 2.0, 5.0]
CHURNS = [0.0, 0.03]
E3_SEEDS = (0, 1, 2, 3, 4)


def exp3_hier_vs_flat(outdir, plt, pd):
    """E3: iso-security comparison. For every architecture and attack scenario find the smallest
    audit rate p at which a colluding ring no longer profits from cheating (advantage <= 0), then
    compare the verification cost at that p (compute + kappa * coordination)."""
    base = Params(N=600, M=20, rounds=1000, f_att=0.10, D=10.0, lam=1.0, a=0.2, q=1.0)
    rows = []
    for churn in CHURNS:
        for sname, placement, dens in SCENARIOS:
            for label, arch, host in ARCHS:
                for p in P_GRID:
                    r = avg(base, seeds=E3_SEEDS, arch=arch, mgr_host=host, placement=placement,
                            density=dens, p=p, churn=churn)
                    r.update(scenario=sname, label=label, arch=arch, p=p, churn=churn)
                    rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e3_curves.csv", index=False)

    sec = []
    for (churn, sname, label), g in df.groupby(["churn", "scenario", "label"], sort=False):
        g = g.sort_values("p")
        ok = g[g.advantage <= 0]
        row = ok.iloc[0] if len(ok) else g.iloc[-1]
        rec = dict(churn=churn, scenario=sname, label=label, p_min=row.p if len(ok) else np.nan,
                   detect=row.detect, bad_per_1000=row.bad_per_1000, secure=bool(len(ok)))
        for k in KAPPAS:
            rec[f"cost_k{k}"] = cost_per_task(row, row.arch, k) if len(ok) else np.nan
        sec.append(rec)
    sec = pd.DataFrame(sec)
    sec.to_csv(f"{outdir}/e3_iso_security.csv", index=False)

    colors = {"flat": "k", "hier_local": "tab:red", "hier_cross": "tab:orange",
              "hier_cross_trusted_mgr": "tab:green"}
    fig, axs = plt.subplots(len(CHURNS), 3, figsize=(14, 7.4), sharey=True)
    for i, churn in enumerate(CHURNS):
        for j, (sname, _, _) in enumerate(SCENARIOS):
            ax = axs[i, j]
            for label, _, _ in ARCHS:
                g = df[(df.churn == churn) & (df.scenario == sname) & (df.label == label)].sort_values("p")
                ax.plot(g.p, g.advantage, "o-", color=colors[label], label=label, ms=3.5)
            ax.axhline(0, color="gray", lw=1)
            ax.set_xscale("log")
            ax.set_title(f"attackers: {sname} | manager churn {churn}", fontsize=10)
            if i == len(CHURNS) - 1:
                ax.set_xlabel("first-level audit probability p")
        axs[i, 0].set_ylabel("cheater advantage (profit/round)\nbelow 0 = honesty pays")
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e3_advantage_curves.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(len(CHURNS), 3, figsize=(14, 7.4), sharey=True)
    for i, churn in enumerate(CHURNS):
        for j, (sname, _, _) in enumerate(SCENARIOS):
            ax = axs[i, j]
            for label, _, _ in ARCHS:
                g = sec[(sec.churn == churn) & (sec.scenario == sname) & (sec.label == label)].iloc[0]
                if g.secure:
                    ax.plot(KAPPAS, [g[f"cost_k{k}"] for k in KAPPAS], "o-", color=colors[label],
                            label=f"{label} (p={g.p_min:.2f})")
                else:
                    ax.plot([], [], color=colors[label], label=f"{label} (not secure at p<=0.5)")
            ax.set_title(f"attackers: {sname} | manager churn {churn}", fontsize=10)
            ax.legend(fontsize=7)
            if i == len(CHURNS) - 1:
                ax.set_xlabel("coordination cost kappa (x audit compute)")
        axs[i, 0].set_ylabel("verification cost per task\nat the minimum secure audit rate")
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e3_cost_at_iso_security.png", dpi=150)
    plt.close(fig)
    print("E3 done")
    return df, sec


def exp4_monoculture(outdir, plt, pd):
    """E4: common-mode failure. At mid-run, genome 0 is exploited (its agents approve everything)."""
    base = Params(N=600, M=20, rounds=1200, f_att=0.10, D=10.0, p=0.15, a=0.2, exploit_round=600)
    rows = []
    for G in [1, 2, 4, 8]:
        for label, arch, host in ARCHS[:3]:
            r = avg(base, seeds=(0, 1, 2), G=G, arch=arch, mgr_host=host)
            rows.append(dict(G=G, label=label, detect_post=r["detect_post"],
                             bad_per_1000_post=r["bad_per_1000_post"]))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e4_monoculture.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    w = 0.25
    for i, (label, _, _) in enumerate(ARCHS[:3]):
        g = df[df.label == label]
        ax.bar(np.arange(4) + (i - 1) * w, g.detect_post, w, label=label)
    ax.set_xticks(range(4), [f"G={g}" for g in [1, 2, 4, 8]])
    ax.set_ylabel("detection rate after the exploit")
    ax.set_title("E4 - Genome diversity vs a common-mode exploit")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e4_monoculture.png", dpi=150)
    plt.close(fig)
    print("E4 done")
    return df


def exp5_manager_audit(outdir, plt, pd):
    """E5: ablation - what if nobody audits the managers (a = 0)? Corrupt managers (hosted on attacker
    nodes) suppress reports; the re-check layer (a > 0) is what catches and replaces them."""
    base = Params(N=600, M=20, rounds=1000, f_att=0.10, D=10.0, p=0.10, placement="clustered",
                  density=0.8, churn=0.03)
    rows = []
    for a in [0.0, 0.02, 0.05, 0.1, 0.2]:
        for label, arch, host in ARCHS:
            r = avg(base, seeds=(0, 1, 2), arch=arch, mgr_host=host, a=a)
            rows.append(dict(a=a, label=label, detect=r["detect"], adv=r["advantage"],
                             bad_per_1000=r["bad_per_1000"], mgr_replacements=r["mgr_replacements"],
                             cost_k0=cost_per_task(r, arch, 0.0)))
    df = pd.DataFrame(rows)
    df.to_csv(f"{outdir}/e5_manager_audit.csv", index=False)
    colors = {"flat": "k", "hier_local": "tab:red", "hier_cross": "tab:orange",
              "hier_cross_trusted_mgr": "tab:green"}
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for label, _, _ in ARCHS:
        g = df[df.label == label]
        ax.plot(g.a, g.detect, "o-", color=colors[label], label=label)
    ax.set_xlabel("re-check probability a (audit the auditors)")
    ax.set_ylabel("detection rate per cheated task")
    ax.set_title("E5 - Without auditing the managers, corrupt managers blind the hierarchy")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{outdir}/figures/e5_manager_audit.png", dpi=150)
    plt.close(fig)
    print("E5 done")
    return df


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    outdir = sys.argv[1] if len(sys.argv) > 1 else "results"
    os.makedirs(f"{outdir}/figures", exist_ok=True)
    only = set(sys.argv[2:]) if len(sys.argv) > 2 else {"e0", "e1", "e2", "e3", "e4", "e5"}
    t0 = time.time()
    summary = []
    if "e0" in only:
        summary.append(exp0_validation(outdir, plt, pd))
    if "e1" in only:
        exp1_damage_and_cooldown(outdir, plt, pd)
    if "e2" in only:
        exp2_verifier_dilemma(outdir, plt, pd)
    if "e3" in only:
        exp3_hier_vs_flat(outdir, plt, pd)
    if "e4" in only:
        exp4_monoculture(outdir, plt, pd)
    if "e5" in only:
        exp5_manager_audit(outdir, plt, pd)
    # ---- v2 experiments live in experiments_v2.py (imported lazily; `all2` = every v2 experiment) ----
    v2 = {"e0b", "e0c", "e3b", "e6", "e7", "e8", "e9", "e10", "e11", "e12"}
    if only & v2 or "all2" in only:
        import experiments_v2 as X
        X.run(outdir, plt, pd, only if "all2" not in only else v2)
    print(f"done in {time.time() - t0:.0f}s")
    return summary


if __name__ == "__main__":
    main()
