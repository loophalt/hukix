# Error Handling and Resilience Skill

## Overview
Silent failures are the most insidious bugs in any autonomous coding agent or codebase. This skill defines the mandatory protocol for Hukix when managing failures, exceptions, and boundaries.

## When to Use
- Whenever writing tool integrations, network calls, filesystem operations, parser boundaries, or asynchronous worker threads.
- When wrapping external SDK exceptions or handling unexpected state transitions.

## Limits (When NOT to use)
- **Performance hot loops**: Do not wrap ultra-tight micro-benchmarked arithmetic loops in heavy exception catch blocks where every nanosecond counts (rely on pre-conditions instead).
- **Top-level application exit handlers**: Do not obscure deliberate interpreter exits or unrecoverable fatal abort signals intended for the host process manager.

## Workflow Protocol
1. **Fail Loud at Boundaries**: Never let an error pass quietly. Input validation boundaries and integration perimeters must raise or report immediately.
2. **Wrap with Rich Context**: When catching a lower-level exception, re-raise or log it with explicit context: *what* failed, *where* it occurred, and the *input data* that triggered it.
3. **Never Swallow Exceptions**: Blank `except:` or `except Exception: pass` blocks are strictly forbidden. Every error must be logged, tracked, or transformed.
4. **User-Facing vs. Log Detail**: Show clean, concise, actionable summaries to users; dump full stack traces, input payloads, and timestamps into internal logs.
5. **Retry Idempotent Operations Only**: Apply exponential backoff and jitter strictly to safe, idempotent calls (e.g., read-only GET requests, pure computations); never auto-retry non-idempotent operations (e.g., payment charges, destructive file overwrites).

## Worked Example

### Before (Fragile & Swallowed)
```python
def fetch_config(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:
        return {}  # BUG: Swallows missing files and malformed JSON silently!
```

### After (Robust, Contextual, Fail-Loud)
```python
import logging
from pathlib import Path

logger = logging.getLogger("hukix.config")

class ConfigError(Exception):
    """Raised when configuration loading fails with context."""
    pass

def fetch_config(path):
    target = Path(path)
    try:
        content = target.read_text(encoding="utf-8")
    except OSError as exc:
        logger.error("Failed reading config file at path=%s: %s", target, exc)
        raise ConfigError(f"Could not read configuration from {target}: {exc}") from exc

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        logger.error("Malformed JSON in config path=%s at line %d col %d: %s", 
                     target, exc.lineno, exc.colno, exc.msg)
        raise ConfigError(
            f"Configuration file {target} contains invalid JSON (line {exc.lineno}, col {exc.colno}): {exc.msg}"
        ) from exc
```

## Proof Check
- Run the repository test suite to verify no regressions: `python3 -m unittest tests.selftest`
- Inspect modified files for zero silent `pass` statements inside exception blocks.

*(Inspiration: Adapted from foundational ECC resilience concepts, rewritten entirely in original Hukix wording.)*
