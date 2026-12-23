"""External-review fixes: censoring text follows the seed count, H12d rule, cache hash."""
import os
import shutil
import tempfile

import pandas as pd

from _common import run_all
import experiments_v1_1 as X

ROOT = X.ROOT


def test_experiments_v2_has_no_hard_coded_seed_count_in_censoring():
    s = open(os.path.join(ROOT, "experiments_v2.py"), encoding="utf-8").read()
    assert "n_censored)}/10" not in s and '* 2 >= 10' not in s
    assert s.count("n_censored)}/{len(SEEDS10)}") == 4 and '["n_censored"] * 2 >= len(SEEDS10)' in s


def test_insecure_rule_is_unchanged_with_10_seeds_and_scales_with_30():
    for k in range(11):
        assert (k * 2 >= len(range(10))) == (k * 2 >= 10)
    assert not 14 * 2 >= len(X.SEEDS) and 15 * 2 >= len(X.SEEDS)


def _cost(insecure=()):
    rows = []
    for scen in ("spread", "clustered_80"):
        for stack, c in (("flat", 0.24), ("sup2_cross", 0.17)):
            rows.append(dict(stack=stack, scenario=scen, insecure=(stack, scen) in insecure,
                             per_seed_cost=";".join(str(c + 0.001 * (i % 3)) for i in range(30))))
    return pd.DataFrame(rows)


def test_h12d_inconclusive_when_either_stack_is_insecure_in_either_scenario():
    assert X.h12d(_cost())[2] == "supported"
    for stack in ("flat", "sup2_cross"):
        for scen in ("spread", "clustered_80"):
            assert X.h12d(_cost({(stack, scen)}))[2] == "inconclusive", (stack, scen)


def test_code_hash_covers_all_three_files():
    files = ("colony_sim.py", "experiments_v2.py", "experiments_v1_1.py")
    for changed in files:
        with tempfile.TemporaryDirectory() as d:
            for f in files:
                shutil.copy(os.path.join(ROOT, f), d)
            assert X.code_hash(d) == X.code_hash()
            with open(os.path.join(d, changed), "a", encoding="utf-8") as h:
                h.write("\n# changed\n")
            assert X.code_hash(d) != X.code_hash(), changed


if __name__ == "__main__":
    run_all(globals())
