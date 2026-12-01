"""Shared helpers for the test files (stdlib + numpy only). Every test file can be run directly:
    python tests/test_xxx.py        or      pytest tests
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def run_all(namespace):
    n = 0
    for name, fn in list(namespace.items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok ", name)
            n += 1
    print(f"{n} tests passed")
