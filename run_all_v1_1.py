"""Run everything for v1.1: environment check, all tests, all experiment tasks in parallel, verdicts, result zip.

    python run_all_v1_1.py                 full run (resumable: run the same command again after an interruption)
    python run_all_v1_1.py --workers 4     use fewer cores (maximum is 8)
    python run_all_v1_1.py --smoke         a few-minutes check that everything works (results are meaningless)
"""
import argparse, hashlib, os, platform, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
MAX_WORKERS = 8                                   # hard cap: never more than 8 cores busy
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
           NUMEXPR_NUM_THREADS="1", MPLBACKEND="Agg", PYTHONUTF8="1")

ap = argparse.ArgumentParser()
ap.add_argument("--workers", type=int, default=MAX_WORKERS)
ap.add_argument("--smoke", action="store_true")
ap.add_argument("--skip-tests", action="store_true")
a = ap.parse_args()
workers = max(1, min(a.workers, MAX_WORKERS, os.cpu_count() or 1))
out = os.path.join(ROOT, "results_smoke" if a.smoke else "results_v1_1")
logs = os.path.join(out, "logs")
os.makedirs(logs, exist_ok=True)


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(os.path.join(out, "run_log.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def sh(args, logname):
    with open(os.path.join(logs, logname + ".log"), "a", encoding="utf-8") as f:
        return subprocess.run([sys.executable] + args, cwd=ROOT, env=ENV, stdout=f, stderr=subprocess.STDOUT).returncode


import numpy, pandas, matplotlib
log(f"python {platform.python_version()} numpy {numpy.__version__} pandas {pandas.__version__} "
    f"matplotlib {matplotlib.__version__} | {platform.platform()} | cpus {os.cpu_count()} | workers {workers}")
for f in ("colony_sim.py", "experiments_v2.py", "experiments_v1_1.py", "docs/PREREG_v1_1.md"):
    data = open(os.path.join(ROOT, f), "rb").read().replace(b"\r\n", b"\n")
    log(f"sha256 {hashlib.sha256(data).hexdigest()}  {f}")

pool = ThreadPoolExecutor(workers)                # each thread only waits for one single-threaded subprocess

if not a.skip_tests:
    tests = sorted(f for f in os.listdir(os.path.join(ROOT, "tests")) if f.startswith("test_") and f.endswith(".py"))
    log(f"running {len(tests)} test files")
    codes = list(pool.map(lambda t: sh([os.path.join("tests", t)], "test_" + t[:-3]), tests))
    failed = [t for t, c in zip(tests, codes) if c]
    if failed:
        log(f"TESTS FAILED: {failed} -> see {logs}. Experiments were NOT started.")
        sys.exit(1)
    log("all tests passed")

sys.path.insert(0, ROOT)
tasks = subprocess.run([sys.executable, "experiments_v1_1.py", "--list"], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, check=True).stdout.split()
extra = ["--smoke"] if a.smoke else []
done = 0


def one(t):
    global done
    t0 = time.time()
    code = sh(["experiments_v1_1.py", "--task", t] + extra, t)
    done += 1
    log(f"[{done}/{len(tasks)}] {t}: {'ok' if code == 0 else 'FAILED (see logs/' + t + '.log)'} ({(time.time() - t0) / 60:.1f} min)")
    return code


start = time.time()
codes = list(pool.map(one, tasks))
if any(codes):
    log("some tasks failed; run the same command again, and send the logs folder if it fails twice")
    sys.exit(1)
code = sh(["experiments_v1_1.py", "--verdicts"] + extra, "verdicts")
log("verdicts written" if code == 0 else "VERDICTS FAILED (see logs/verdicts.log)")
if code:
    sys.exit(1)
log(f"total {(time.time() - start) / 3600:.2f} h")
zp = shutil.make_archive(out, "zip", ROOT, os.path.basename(out))
log(f"DONE. Send this file back: {zp}")
