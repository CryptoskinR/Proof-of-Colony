#!/usr/bin/env bash
# Runs every test file. Exit status != 0 if any fails.
set -e
cd "$(dirname "$0")"
for f in tests/test_*.py; do
  echo "== $f"
  python "$f"
done
echo "ALL CHECKS PASSED"
