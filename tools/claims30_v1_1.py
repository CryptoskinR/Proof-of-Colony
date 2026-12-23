"""POST-HOC: apply the unchanged v1.0 claim rules (C1-C3 and the overall claim) to the 30-seed replication CSVs.

    python tools/claims30_v1_1.py [results_folder]      # writes claim_verdicts_30seeds.csv there
"""
import glob, os, sys
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import experiments_v2 as E2

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results_v1_1")
rep = glob.glob(os.path.join(out, "replication30_*"))
if len(rep) != 1:
    sys.exit(f"expected exactly one replication30_* folder in {out}, found {len(rep)}")
E2.SEEDS10 = list(range(30))        # only used in the evidence text ("censored n/30")
res = E2.claim_verdict(rep[0], pd)
res.to_csv(os.path.join(out, "claim_verdicts_30seeds.csv"), index=False, lineterminator="\n")
print(res[["part", "verdict"]].to_string(index=False))
