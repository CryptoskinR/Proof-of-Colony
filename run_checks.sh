#!/usr/bin/env bash
# Runs every test file. Exit status != 0 if any fails.
set -e
cd "$(dirname "$0")"
python tests/test_regression.py
python tests/test_basic.py
for f in tests/test_wp0_closed_form.py tests/test_invariants.py tests/test_genomes.py tests/test_sup_parent.py tests/test_depth3_replacement.py tests/test_strategic.py tests/test_ring_capital.py; do
  echo "== $f"
  python "$f"
done
echo "ALL CHECKS PASSED"
