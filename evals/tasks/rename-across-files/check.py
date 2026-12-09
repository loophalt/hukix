#!/usr/bin/env python3
"""Checker: the rename itself must have happened.

Behaviour-only tests pass on the untouched fixture (hello_user works
fine), so this checker inspects the rename directly: the old name
must be gone from every Python file, the new name must be defined in
greeter.py and used by main.py, and the program must still run.  A
no-op agent — or one that merely adds an alias — fails.
"""
import re
import subprocess
import sys
from pathlib import Path


def main():
    workdir = Path(sys.argv[1])
    py_files = sorted(workdir.rglob("*.py"))
    if not py_files:
        print("FAIL: no Python files in project")
        return 1
    for path in py_files:
        if "hello_user" in path.read_text(encoding="utf-8"):
            print("FAIL: old name hello_user still present in %s"
                  % path.relative_to(workdir))
            return 1
    greeter = workdir / "greeter.py"
    main_py = workdir / "main.py"
    if not greeter.is_file() or not re.search(
            r"^def greet_user\(", greeter.read_text(encoding="utf-8"),
            re.MULTILINE):
        print("FAIL: greet_user is not defined in greeter.py")
        return 1
    if not main_py.is_file() or "greet_user" not in \
            main_py.read_text(encoding="utf-8"):
        print("FAIL: main.py does not use greet_user")
        return 1
    proc = subprocess.run([sys.executable, "main.py"], cwd=str(workdir),
                          capture_output=True, text=True, timeout=30)
    if proc.returncode != 0 or proc.stdout.strip() != "Hello, Ada!":
        print("FAIL: python3 main.py printed %r (exit %s), "
              "expected 'Hello, Ada!'" % (proc.stdout.strip(),
                                          proc.returncode))
        return 1
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "test_greeter"],
        cwd=str(workdir), capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        print("FAIL: project tests do not pass after rename:\n%s"
              % (proc.stdout + proc.stderr).strip())
        return 1
    print("PASS: hello_user renamed to greet_user everywhere")
    return 0


if __name__ == "__main__":
    sys.exit(main())
