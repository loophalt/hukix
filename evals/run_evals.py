#!/usr/bin/env python3
"""Task-success eval harness for Nexvora (fixes #13).

The selftest proves the mechanics work (tool loop, guards, providers).
This harness measures the thing that actually matters: given a small
project and a plain-English instruction, does the agent leave the
project in a state that passes an independent checker?

Each task under ``evals/tasks/<name>/`` is self-contained:

    instruction.md   what the agent is asked to do
    fixture/         the starting project (copied to a temp dir)
    check.py         checker script: ``python3 check.py <workdir>``
                     exits 0 on pass, non-zero with a reason on fail

Checkers are written so an untouched fixture FAILS: a no-op agent
must never score a pass.  (The rename task is the cautionary tale —
its original tests passed before any rename happened, because they
only exercised behaviour, not the rename itself.  Every checker here
inspects the requested change directly, and the selftest verifies
fail-on-untouched / pass-on-solved for all five starter tasks.)

Usage:
    python3 evals/run_evals.py                 # all tasks, real agent
    python3 evals/run_evals.py --task fix-the-bug --task rename-across-files
    python3 evals/run_evals.py --list
    python3 evals/run_evals.py --agent-cmd 'my-agent --cwd {workdir} {instruction}'

The agent command is a template: ``{instruction}``, ``{workdir}`` and
``{task}`` are substituted per task (as single argv entries, never
through a shell).  If the template has no ``{instruction}``, the
instruction is appended as the last argument.  The default command
runs this repo's ``nexvora.py`` one-shot with ``--yes`` in the temp
copy, so a real run needs a configured provider (API key or Ollama);
tests substitute a scripted fake agent instead.

Exit codes: 0 = every selected task passed, 1 = at least one failed,
2 = usage error / no tasks selected.
"""

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
DEFAULT_TASKS_DIR = EVALS_DIR / "tasks"


def default_agent_cmd():
    return [sys.executable, str(REPO_ROOT / "nexvora.py"),
            "--yes", "--cwd", "{workdir}", "{instruction}"]


class Task:
    def __init__(self, path):
        self.path = Path(path)
        self.name = self.path.name
        self.instruction_file = self.path / "instruction.md"
        self.fixture_dir = self.path / "fixture"
        self.checker = self.path / "check.py"

    def is_valid(self):
        return (self.instruction_file.is_file()
                and self.fixture_dir.is_dir()
                and self.checker.is_file())

    def instruction(self):
        return self.instruction_file.read_text(encoding="utf-8").strip()


def discover_tasks(tasks_dir=DEFAULT_TASKS_DIR):
    """All valid tasks under tasks_dir, sorted by name."""
    tasks_dir = Path(tasks_dir)
    if not tasks_dir.is_dir():
        return []
    return [t for t in (Task(p) for p in sorted(tasks_dir.iterdir())
                        if p.is_dir()) if t.is_valid()]


def build_agent_argv(agent_cmd, task, workdir):
    """Substitute {instruction}/{workdir}/{task} in the command template.

    ``agent_cmd`` may be a list of argv entries or a shell-style string
    (split with shlex, never executed through a shell).  Substitution
    happens per-entry so an instruction with spaces stays one argument.
    """
    if isinstance(agent_cmd, str):
        argv = shlex.split(agent_cmd)
    else:
        argv = list(agent_cmd)
    values = {"instruction": task.instruction(),
              "workdir": str(workdir),
              "task": task.name}
    out = []
    saw_instruction = False
    for entry in argv:
        for key, value in values.items():
            token = "{%s}" % key
            if token in entry:
                if key == "instruction":
                    saw_instruction = True
                entry = entry.replace(token, value)
        out.append(entry)
    if not saw_instruction:
        out.append(values["instruction"])
    return out


def run_checker(task, workdir, timeout=60):
    """Run the task's checker against workdir. Returns (passed, output)."""
    try:
        proc = subprocess.run(
            [sys.executable, str(task.checker), str(workdir)],
            capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "checker timed out after %ss" % timeout
    output = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, output


def run_task(task, agent_cmd=None, timeout=600, keep_workdir=False):
    """Copy the fixture to a temp dir, run the agent, then the checker.

    Returns a result dict: name, passed, reason, agent_exit,
    checker_output, seconds, workdir (only when kept).
    """
    if agent_cmd is None:
        agent_cmd = default_agent_cmd()
    started = time.time()
    tmp = tempfile.mkdtemp(prefix="nexvora-eval-%s-" % task.name)
    workdir = Path(tmp) / "project"
    result = {"name": task.name, "passed": False, "reason": "",
              "agent_exit": None, "checker_output": "", "workdir": None}
    try:
        shutil.copytree(task.fixture_dir, workdir)
        argv = build_agent_argv(agent_cmd, task, workdir)
        env = dict(os.environ)
        env["NEXVORA_EVAL_TASK"] = task.name
        env["NEXVORA_EVAL_WORKDIR"] = str(workdir)
        try:
            proc = subprocess.run(argv, cwd=str(workdir), env=env,
                                  capture_output=True, text=True,
                                  timeout=timeout)
            result["agent_exit"] = proc.returncode
            agent_output = (proc.stdout + proc.stderr).strip()
        except subprocess.TimeoutExpired:
            result["reason"] = "agent timed out after %ss" % timeout
            return result
        except OSError as exc:
            result["reason"] = "agent command failed to start: %s" % exc
            return result
        if result["agent_exit"] != 0:
            tail = agent_output.splitlines()[-1] if agent_output else ""
            result["reason"] = "agent exited %s%s" % (
                result["agent_exit"], (": " + tail) if tail else "")
            return result
        passed, output = run_checker(task, workdir)
        result["checker_output"] = output
        result["passed"] = passed
        if not passed:
            result["reason"] = output.splitlines()[0] if output \
                else "checker failed with no output"
        return result
    finally:
        result["seconds"] = round(time.time() - started, 2)
        if keep_workdir:
            result["workdir"] = str(workdir)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


def run_evals(tasks, agent_cmd=None, timeout=600, keep_workdir=False,
              print_fn=print):
    """Run each task, print one line per task plus a summary."""
    results = []
    for task in tasks:
        result = run_task(task, agent_cmd=agent_cmd, timeout=timeout,
                          keep_workdir=keep_workdir)
        results.append(result)
        status = "PASS" if result["passed"] else "FAIL"
        line = "%s %s (%.2fs)" % (status, result["name"], result["seconds"])
        if not result["passed"] and result["reason"]:
            line += " — " + result["reason"]
        if result["workdir"]:
            line += " [kept: %s]" % result["workdir"]
        print_fn(line)
    passed = sum(1 for r in results if r["passed"])
    print_fn("%d/%d tasks passed" % (passed, len(results)))
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Run Nexvora task-success evals (see evals/README.md).")
    ap.add_argument("--task", action="append", default=[], metavar="NAME",
                    help="run only this task (repeatable)")
    ap.add_argument("--tasks-dir", default=str(DEFAULT_TASKS_DIR),
                    help="directory containing task folders")
    ap.add_argument("--agent-cmd", default=None, metavar="TEMPLATE",
                    help="agent command template; {instruction}, {workdir} "
                         "and {task} are substituted "
                         "(default: this repo's nexvora.py one-shot)")
    ap.add_argument("--timeout", type=int, default=600,
                    help="per-task agent timeout in seconds (default 600)")
    ap.add_argument("--keep-workdirs", action="store_true",
                    help="keep each task's temp project for inspection")
    ap.add_argument("--list", action="store_true",
                    help="list discovered tasks and exit")
    ap.add_argument("--json", action="store_true",
                    help="also print the results as one JSON object")
    args = ap.parse_args(argv)

    tasks = discover_tasks(args.tasks_dir)
    if args.task:
        wanted = set(args.task)
        unknown = wanted - {t.name for t in tasks}
        if unknown:
            print("error: unknown task(s): %s" % ", ".join(sorted(unknown)),
                  file=sys.stderr)
            return 2
        tasks = [t for t in tasks if t.name in wanted]
    if args.list:
        for task in tasks:
            print(task.name)
        return 0
    if not tasks:
        print("error: no eval tasks found in %s" % args.tasks_dir,
              file=sys.stderr)
        return 2

    results = run_evals(tasks, agent_cmd=args.agent_cmd,
                        timeout=args.timeout,
                        keep_workdir=args.keep_workdirs)
    if args.json:
        print(json.dumps({"results": results,
                          "passed": sum(1 for r in results if r["passed"]),
                          "total": len(results)}))
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
