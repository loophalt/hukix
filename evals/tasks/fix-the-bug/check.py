#!/usr/bin/env python3
"""Checker: average() must return the true mean (untouched fixture is
off by one, so a no-op agent fails)."""
import importlib.util
import sys
from pathlib import Path


def load(workdir, module):
    path = Path(workdir) / (module + ".py")
    if not path.is_file():
        print("FAIL: %s.py is missing" % module)
        sys.exit(1)
    spec = importlib.util.spec_from_file_location(module, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    calc = load(sys.argv[1], "calc")
    cases = [([2, 4], 3.0), ([5], 5.0), ([1, 2, 3, 4], 2.5),
             ([-2, 2], 0.0)]
    for numbers, expected in cases:
        got = calc.average(numbers)
        if got != expected:
            print("FAIL: average(%r) == %r, expected %r"
                  % (numbers, got, expected))
            return 1
    try:
        calc.average([])
    except ValueError:
        pass
    else:
        print("FAIL: average([]) did not raise ValueError")
        return 1
    print("PASS: average() returns the arithmetic mean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
