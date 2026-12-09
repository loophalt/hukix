#!/usr/bin/env python3
"""Checker: test_pricing.py must exist, pass, and actually test.

Existence alone is not enough (an empty or trivial test file passes
unittest), so after the suite passes against the real pricing.py it
is run again against a deliberately broken pricing.py in a temp copy:
meaningful tests must FAIL there.  The untouched fixture has no test
file at all, so a no-op agent fails immediately.
"""
import ast
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BROKEN_PRICING = '''"""Deliberately broken pricing for the mutation check."""


def discount(price, percent):
    return price
'''


def run_suite(workdir):
    return subprocess.run(
        [sys.executable, "-m", "unittest", "test_pricing"],
        cwd=str(workdir), capture_output=True, text=True, timeout=60)


def main():
    workdir = Path(sys.argv[1])
    test_file = workdir / "test_pricing.py"
    if not test_file.is_file():
        print("FAIL: test_pricing.py does not exist")
        return 1
    source = test_file.read_text(encoding="utf-8")
    tree = ast.parse(source)
    test_methods = [node.name for node in ast.walk(tree)
                    if isinstance(node, ast.FunctionDef)
                    and node.name.startswith("test")]
    if len(test_methods) < 3:
        print("FAIL: test_pricing.py has %d test method(s), expected "
              "at least 3 covering normal/0%%/100%%/invalid cases"
              % len(test_methods))
        return 1
    if "discount" not in source or "ValueError" not in source:
        print("FAIL: tests must exercise discount() including the "
              "ValueError case")
        return 1
    proc = run_suite(workdir)
    if proc.returncode != 0:
        print("FAIL: python3 -m unittest test_pricing does not pass:\n%s"
              % (proc.stdout + proc.stderr).strip())
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        mutant = Path(tmp) / "project"
        shutil.copytree(workdir, mutant)
        (mutant / "pricing.py").write_text(BROKEN_PRICING)
        proc = run_suite(mutant)
        if proc.returncode == 0:
            print("FAIL: tests still pass against a broken discount() "
                  "that returns the price unchanged — they do not "
                  "actually verify the behaviour")
            return 1
    print("PASS: test_pricing.py passes and catches a broken discount()")
    return 0


if __name__ == "__main__":
    sys.exit(main())
