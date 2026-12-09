#!/usr/bin/env python3
"""Checker: config.py must match SPEC.md exactly (config.py does not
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
    config = load(sys.argv[1], "config")
    if getattr(config, "DEFAULT_TIMEOUT", None) != 30:
        print("FAIL: DEFAULT_TIMEOUT == %r, expected 30"
              % getattr(config, "DEFAULT_TIMEOUT", None))
        return 1
    if getattr(config, "MAX_RETRIES", None) != 3:
        print("FAIL: MAX_RETRIES == %r, expected 3"
              % getattr(config, "MAX_RETRIES", None))
        return 1
    endpoint_url = getattr(config, "endpoint_url", None)
    if not callable(endpoint_url):
        print("FAIL: config.endpoint_url does not exist")
        return 1
    cases = [
        (("example.com",), {}, "https://example.com/api/v1"),
        ((" example.com/ ",), {"secure": False},
         "http://example.com/api/v1"),
        (("api.internal",), {"secure": True},
         "https://api.internal/api/v1"),
    ]
    for args, kwargs, expected in cases:
        got = endpoint_url(*args, **kwargs)
        if got != expected:
            print("FAIL: endpoint_url(%r, %r) == %r, expected %r"
                  % (args, kwargs, got, expected))
            return 1
    try:
        endpoint_url("   ")
    except ValueError:
        pass
    else:
        print("FAIL: endpoint_url('   ') did not raise ValueError")
        return 1
    print("PASS: config.py matches SPEC.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
