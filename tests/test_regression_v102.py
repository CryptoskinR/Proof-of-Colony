"""v1.0.2 behaviour must be reproduced exactly with every v1.1 feature off (tolerance 1e-12, same key set)."""
import json, math, os, sys
from dataclasses import replace
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from colony_sim import Params, simulate


def test_regression_v102(tol=1e-12):
    g = json.load(open(os.path.join(ROOT, "golden_v102.json")))
    bad = []
    for c in g["configs"]:
        r = simulate(replace(Params(), seed=c["seed"], **c["over"]))
        if set(r) != set(c["result"]):
            bad.append((c["name"], "keys", set(r) ^ set(c["result"])))
            continue
        for k, want in c["result"].items():
            ok = math.isnan(r[k]) if want is None else abs(float(r[k]) - want) <= tol
            if not ok:
                bad.append((c["name"], k, r[k], want))
    assert not bad, bad[:10]
    print("ok  test_regression_v102", len(g["configs"]), "configs")


if __name__ == "__main__":
    test_regression_v102()
