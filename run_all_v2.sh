#!/usr/bin/env bash
# Full v2 run: legacy E0-E5, then every v2 experiment, sequentially, with timings. Output: results/ and run_all_v2.log (the log of the original full run is kept in docs/run_all_v2.log)
# (delete results/.cache to force a complete recomputation; the cache only stores finished deterministic cells.)
cd "$(dirname "$0")"
{
  echo "# run_all_v2.log - started $(date -u +%FT%TZ)"
  python --version
  python -c "import numpy, pandas, matplotlib; print('numpy', numpy.__version__, '| pandas', pandas.__version__, '| matplotlib', matplotlib.__version__)"
  t_all=$(date +%s)
  for e in "e0 e1 e2 e3 e4 e5" e0b e0c e3b e6 e7 e9 e8 e10 e12 e11; do
    s=$(date +%s)
    echo "---- python colony_sim.py results $e"
    python -u colony_sim.py results $e
    echo "==== [$e] wall time $(( $(date +%s) - s )) s"
  done
  echo "# total wall time $(( $(date +%s) - t_all )) s; finished $(date -u +%FT%TZ)"
} 2>&1 | grep --line-buffered -v "RuntimeWarning\|return {k: float" | tee run_all_v2.log
