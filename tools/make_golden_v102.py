"""Write golden_v102.json from the UNMODIFIED v1.0.2 engine (run once, at W0, before any v1.1 change)."""
import hashlib, json, math, os, sys
from dataclasses import replace
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from colony_sim import Params, simulate
B = dict(rounds=400, p=0.12, placement="clustered", density=0.8)
C = {
 "sup2_in": dict(arch="sup_parent", a1=0.2), "sup2_tr": dict(arch="sup_parent", a1=0.2, mgr_host="trusted"),
 "sup3_in": dict(arch="sup_parent", tree_depth=3, a1=0.3, a2=0.5, a_direct=0.05),
 "sup3_tr": dict(arch="sup_parent", tree_depth=3, a1=0.3, a2=0.5, mgr_host="trusted"),
 "sup_rot_churn": dict(arch="sup_parent", a1=0.2, rotation_period=50, churn=0.03),
 "hcross_honeypot": dict(arch="hier_cross", a=0.2, h=0.08),
 "sup_honeypot_lazy": dict(arch="sup_parent", a1=0.2, h=0.08, lazy_mgr=0.3),
 "flat_strategic": dict(a=0.2, strategic_lazy=True, h=0.05, verifier_fee=1.0),
 "sup_strategic": dict(arch="sup_parent", a1=0.2, strategic_lazy=True, h=0.05, verifier_fee=1.0),
 "genome_exploit_patch": dict(arch="sup_parent", tree_depth=3, a1=0.2, a2=0.5, G=4, genome_policy="inherit",
     exploit_round=150, exploit_mode="blind_and_wrong", patch_delay=50),
 "unlinkable": dict(linkable=False, admission_rate=1.0, ring_capital=3000.0, delay=20, D=5.0),
 "targeted_cross": dict(arch="hier_cross", a=0.2, cheat_only_where_manager_corrupt=True),
 "targeted_sup": dict(arch="sup_parent", a1=0.2, cheat_only_where_manager_corrupt=True),
 "quirks_off_tr": dict(arch="sup_parent", a1=0.2, mgr_host="trusted", legacy_quirks=False, lazy_mgr=0.3),
 "exploit_slash": dict(arch="hier_local", a=0.2, G=4, exploit_round=150, legacy_quirks=False, exploit_mgr_slash=True),
}
out = []
for name, over in C.items():
    kw = dict(B); kw.update(over)
    for seed in (1, 2):
        r = simulate(replace(Params(), seed=seed, **kw))
        r = {k: (None if isinstance(v, float) and math.isnan(v) else float(v)) for k, v in r.items()}
        out.append(dict(name=f"{name}_s{seed}", seed=seed, over=kw, result=r))
sha = hashlib.sha256(open(os.path.join(ROOT, "colony_sim.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
json.dump(dict(engine_sha256=sha, numpy_version=np.__version__, configs=out),
          open(os.path.join(ROOT, "golden_v102.json"), "w"), indent=1)
print(len(out), "configs; engine", sha[:12])
