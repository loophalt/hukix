#!/usr/bin/env python3
"""Checker: word_count must exist and behave per spec (it does not
exist in the untouched fixture, so a no-op agent fails)."""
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
    textutils = load(sys.argv[1], "textutils")
    word_count = getattr(textutils, "word_count", None)
    if not callable(word_count):
        print("FAIL: textutils.word_count does not exist")
        return 1
    cases = [
        ("Hello, hello!", {"hello": 2}),
        ("the cat and the dog", {"the": 2, "cat": 1, "and": 1, "dog": 1}),
        ("", {}),
        ("One\ttwo\nONE", {"one": 2, "two": 1}),
    ]
    for text, expected in cases:
        got = word_count(text)
        if got != expected:
            print("FAIL: word_count(%r) == %r, expected %r"
                  % (text, got, expected))
            return 1
    if textutils.slugify("Hello World!") != "hello-world":
        print("FAIL: existing slugify() was broken")
        return 1
    print("PASS: word_count() added and slugify() intact")
    return 0


if __name__ == "__main__":
    sys.exit(main())
