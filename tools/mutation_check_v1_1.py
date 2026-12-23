"""Break each v1.1 mechanism in a temporary copy and confirm that its test file fails."""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
M = [  # name, old, new, test file
    ("A: cross host may fall inside own subtree", "return ((ids + 1) * size + g.integers(0, N - size, ids.size)) % N",
     "return g.integers(0, N, ids.size)", "test_v11_cross.py"),
    ("A: super-manager collision not removed", "while (host[g * g2:(g + 1) * g2] == h[j]).any():", "while False:", "test_v11_cross.py"),
    ("A: k_host ignored", "w = P.k_host\n", "w = w\n", "test_v11_cross.py"),
    ("B: several sanctions per round", 'replace_agents("m", np.unique(exposed), patch_on, exploited)',
     'replace_agents("m", exposed, patch_on, exploited)', "test_v11_sanction.py"),
    ("B: learners assume lam*D", "S_learn = P.lam * P.D_m if learn_mgr else S_v", "S_learn = S_v", "test_v11_sanction.py"),
    ("B: trusted hosting slashed", "if hosted else np.zeros(ids.size, bool)\n        else:", "\n        else:", "test_v11_sanction.py"),
    ("B: bug slashed", "slash = (ring_h | (~comp_h & ~drift_h))", "slash = (ring_h | ~ring_h)", "test_v11_sanction.py"),
    ("C: mutation ignored", "mut = g.random(parent.size) < mu", "mut = g.random(parent.size) < 1.0", "test_v11_lineage_drift.py"),
    ("D: no inheritance", "child = np.repeat(dm, b)[ids] & inh[ids]", "child = False", "test_v11_lineage_drift.py"),
    ("D: scope ignored", 'glob_s = P.spread_scope == "global"', "glob_s = True", "test_v11_lineage_drift.py"),
    ("D: lineage quarantine stops at the agent", 'if dfeat and P.quarantine == "lineage" and drift_h.any():', "if False:", "test_v11_lineage_drift.py"),
    ("D: registry ignored", "spawn & ~rejected", "spawn", "test_v11_lineage_drift.py"),
    ("D: drifted verifier still checks", "ok &= ~dw[v] ", "pass ", "test_v11_lineage_drift.py"),
    ("D: drifted manager still checks", "corrupt = corrupt | drift_t", "pass", "test_v11_lineage_drift.py"),
]
bad = 0
for name, old, new, test in M:
    with tempfile.TemporaryDirectory() as d:
        for f in ("colony_sim.py", "golden_baseline.json", "golden_v102.json"):
            shutil.copy(os.path.join(ROOT, f), d)
        shutil.copytree(os.path.join(ROOT, "tests"), os.path.join(d, "tests"))
        p = os.path.join(d, "colony_sim.py")
        s = open(p, encoding="utf-8").read()
        assert s.count(old) == 1, (name, s.count(old))
        open(p, "w", encoding="utf-8").write(s.replace(old, new))
        try:
            code = subprocess.run([sys.executable, os.path.join(d, "tests", test)], capture_output=True, timeout=200).returncode
        except subprocess.TimeoutExpired:
            code = 1
        print(("caught " if code else "MISSED ") + name, flush=True)
        bad += code == 0
sys.exit(1 if bad else 0)
