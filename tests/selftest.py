#!/usr/bin/env python3
"""Selftest for Nexvora — no network, no API key needed.

A scripted mock provider drives the real agent loop and the real tools:
it writes an insecure file, scans it with a fake Loophalt scanner, fixes
the finding with edit_file, re-scans clean, and finishes. Unit checks
cover the path-escape guard, edit_file uniqueness, grep and shell
approval.

Run: python3 -m unittest tests.selftest   (from the repo root)
  or: python3 tests/selftest.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import nexvora as la


class ScriptedProvider:
    """Returns a fixed script of responses, one per chat() call."""

    name = "mock"

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    def chat(self, system, messages):
        self.calls += 1
        if not self.script:
            return {"text": "(script exhausted)", "tool_calls": []}
        return self.script.pop(0)


def call(cid, name, args):
    return {"id": cid, "name": name, "args": args}


FAKE_SCANNER = '''#!/usr/bin/env python3
import json, sys
# argv: scan <target> --json <outfile>
target, outfile = sys.argv[2], sys.argv[4]
findings = []
p = Path = None
import pathlib
for f in pathlib.Path(target).rglob("*.py"):
    for i, line in enumerate(f.read_text().splitlines(), 1):
        if "eval(" in line:
            findings.append({"rule_id": "EVAL001", "severity": "critical",
                             "title": "eval() on dynamic input",
                             "path": str(f), "line": i, "snippet": line.strip()})
json.dump({"findings": findings}, open(outfile, "w"))
'''


class AgentLoopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # the fake scanner lives OUTSIDE the project root — its own source
        # contains the literal text it scans for, so it must not be scanned
        self.scan_tmp = tempfile.TemporaryDirectory()
        self.scanner = Path(self.scan_tmp.name) / "fake_loophalt.py"
        self.scanner.write_text(FAKE_SCANNER)
        self.printed = []
        self.ctx = la.Context(self.root, auto_yes=True, scanner=str(self.scanner),
                              print_fn=self.printed.append)

    def tearDown(self):
        self.tmp.cleanup()
        self.scan_tmp.cleanup()

    def test_full_loop_write_scan_fix_rescan(self):
        script = [
            {"text": "Writing the file.", "tool_calls": [
                call("1", "write_file", {"path": "app.py",
                                         "content": "x = eval(input())\n"})]},
            {"text": "Scanning it.", "tool_calls": [
                call("2", "loophalt_scan", {"path": "."})]},
            {"text": "Fixing the finding.", "tool_calls": [
                call("3", "edit_file", {"path": "app.py",
                                        "old_text": "x = eval(input())",
                                        "new_text": "x = int(input())"})]},
            {"text": "Re-scanning.", "tool_calls": [
                call("4", "loophalt_scan", {"path": "."})]},
            {"text": "Done — eval removed, scan clean.", "tool_calls": []},
        ]
        provider = ScriptedProvider(script)
        messages = []
        final = la.agent_turn(provider, self.ctx, messages, "write app.py that reads a number")
        self.assertEqual(final, "Done — eval removed, scan clean.")
        self.assertEqual((self.root / "app.py").read_text(), "x = int(input())\n")
        tool_results = [m["content"] for m in messages if m["role"] == "tool"]
        self.assertTrue(any("EVAL001" in r for r in tool_results),
                        "first scan must report EVAL001: %r" % tool_results)
        self.assertTrue(any("0 findings" in r for r in tool_results),
                        "second scan must be clean: %r" % tool_results)
        self.assertEqual(provider.calls, 5)

    def test_scan_unavailable_is_honest(self):
        ctx = la.Context(self.root, auto_yes=True, scanner=None,
                         print_fn=self.printed.append)
        # point the finder at nothing: no env, no sibling, no PATH entry
        old = os.environ.pop("LOOPHALT_SCANNER", None)
        try:
            result = la.run_tool(ctx, "loophalt_scan", {"path": "."})
        finally:
            if old is not None:
                os.environ["LOOPHALT_SCANNER"] = old
        if "not found" in result:
            self.assertIn("NOT scanned", result)


class ToolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ctx = la.Context(self.root, auto_yes=True, print_fn=lambda s: None)

    def tearDown(self):
        self.tmp.cleanup()

    def test_path_escape_blocked(self):
        result = la.run_tool(self.ctx, "read_file", {"path": "../secret.txt"})
        self.assertIn("escapes the project root", result)

    def test_write_and_read_roundtrip(self):
        la.run_tool(self.ctx, "write_file", {"path": "a/b.py", "content": "one\ntwo\n"})
        out = la.run_tool(self.ctx, "read_file", {"path": "a/b.py"})
        self.assertIn("1\tone", out)
        self.assertIn("2\ttwo", out)

    def test_write_file_refuses_same_size_external_change_and_reread_recovers(self):
        path = self.root / "conflict.txt"
        path.write_text("base", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "conflict.txt"})
        path.write_text("user", encoding="utf-8")

        checkpoint_count = len(self.ctx.checkpoints)
        refused = la.run_tool(self.ctx, "write_file", {
            "path": "conflict.txt", "content": "agent",
        })
        self.assertIn("changed on disk", refused)
        self.assertIn("re-read", refused)
        self.assertEqual(path.read_text(encoding="utf-8"), "user")
        self.assertEqual(len(self.ctx.checkpoints), checkpoint_count)

        la.run_tool(self.ctx, "read_file", {"path": "conflict.txt"})
        written = la.run_tool(self.ctx, "write_file", {
            "path": "conflict.txt", "content": "first",
        })
        self.assertTrue(written.startswith("wrote "))
        second = la.run_tool(self.ctx, "write_file", {
            "path": "conflict.txt", "content": "second",
        })
        self.assertTrue(second.startswith("wrote "))
        self.assertEqual(path.read_text(encoding="utf-8"), "second")

    def test_edit_file_refuses_external_change_without_checkpoint(self):
        path = self.root / "edit-conflict.txt"
        path.write_text("old|tail", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "edit-conflict.txt"})
        path.write_text("old|user", encoding="utf-8")

        checkpoint_count = len(self.ctx.checkpoints)
        refused = la.run_tool(self.ctx, "edit_file", {
            "path": "edit-conflict.txt", "old_text": "old", "new_text": "new",
        })
        self.assertIn("changed on disk", refused)
        self.assertEqual(path.read_text(encoding="utf-8"), "old|user")
        self.assertEqual(len(self.ctx.checkpoints), checkpoint_count)

        la.run_tool(self.ctx, "read_file", {"path": "edit-conflict.txt"})
        path.write_text("external", encoding="utf-8")
        stale_without_match = la.run_tool(self.ctx, "edit_file", {
            "path": "edit-conflict.txt", "old_text": "old", "new_text": "new",
        })
        self.assertIn("changed on disk", stale_without_match)
        self.assertEqual(path.read_text(encoding="utf-8"), "external")
        self.assertEqual(len(self.ctx.checkpoints), checkpoint_count)

    def test_force_overrides_stale_write_and_edit_checks(self):
        path = self.root / "force.txt"
        path.write_text("initial", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "force.txt"})
        path.write_text("external", encoding="utf-8")
        written = la.run_tool(self.ctx, "write_file", {
            "path": "force.txt", "content": "forced", "force": True,
        })
        self.assertTrue(written.startswith("wrote "))
        self.assertEqual(path.read_text(encoding="utf-8"), "forced")

        la.run_tool(self.ctx, "read_file", {"path": "force.txt"})
        path.write_text("external", encoding="utf-8")
        edited = la.run_tool(self.ctx, "edit_file", {
            "path": "force.txt", "old_text": "external", "new_text": "edited",
            "force": True,
        })
        self.assertEqual(edited, "edited force.txt")
        self.assertEqual(path.read_text(encoding="utf-8"), "edited")

        specs = {spec["name"]: spec for spec in la.TOOL_SPECS}
        for name in ("write_file", "edit_file"):
            self.assertEqual(specs[name]["properties"]["force"]["type"], "boolean")
            self.assertNotIn("force", specs[name]["required"])

    def test_new_file_creation_and_context_versions_are_isolated(self):
        path = self.root / "shared.txt"
        path.write_text("base", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "shared.txt"})

        other = la.Context(self.root, auto_yes=True, print_fn=lambda s: None)
        created = la.run_tool(other, "write_file", {
            "path": "new.txt", "content": "new",
        })
        self.assertTrue(created.startswith("wrote "))
        other_write = la.run_tool(other, "write_file", {
            "path": "shared.txt", "content": "other context",
        })
        self.assertTrue(other_write.startswith("wrote "))

        stale = la.run_tool(self.ctx, "write_file", {
            "path": "shared.txt", "content": "first context",
        })
        self.assertIn("changed on disk", stale)
        self.assertEqual(path.read_text(encoding="utf-8"), "other context")

    def test_canonical_paths_share_versions_and_deleted_file_conflicts(self):
        path = self.root / "canonical.txt"
        path.write_text("base", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "nested/../canonical.txt"})
        path.write_text("user", encoding="utf-8")
        alias_write = la.run_tool(self.ctx, "write_file", {
            "path": "canonical.txt", "content": "agent",
        })
        self.assertIn("changed on disk", alias_write)
        self.assertEqual(path.read_text(encoding="utf-8"), "user")

        la.run_tool(self.ctx, "read_file", {"path": "canonical.txt"})
        replacement = self.root / "replacement.txt"
        replacement.write_text("swap", encoding="utf-8")
        replacement.replace(path)
        replaced = la.run_tool(self.ctx, "write_file", {
            "path": "canonical.txt", "content": "agent",
        })
        self.assertIn("changed on disk", replaced)
        self.assertEqual(path.read_text(encoding="utf-8"), "swap")

        la.run_tool(self.ctx, "read_file", {"path": "canonical.txt"})
        path.unlink()
        checkpoint_count = len(self.ctx.checkpoints)
        deleted = la.run_tool(self.ctx, "write_file", {
            "path": "canonical.txt", "content": "not recreated",
        })
        self.assertIn("deleted or replaced since it was read", deleted)
        self.assertFalse(path.exists())
        self.assertEqual(len(self.ctx.checkpoints), checkpoint_count)
        forced = la.run_tool(self.ctx, "write_file", {
            "path": "canonical.txt", "content": "recreated", "force": True,
        })
        self.assertTrue(forced.startswith("wrote "))
        self.assertEqual(path.read_text(encoding="utf-8"), "recreated")

    def test_edit_file_reports_deletion_after_read(self):
        path = self.root / "deleted.txt"
        path.write_text("old", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "deleted.txt"})
        path.unlink()
        checkpoint_count = len(self.ctx.checkpoints)
        result = la.run_tool(self.ctx, "edit_file", {
            "path": "deleted.txt", "old_text": "old", "new_text": "new",
        })
        self.assertIn("deleted or replaced since it was read", result)
        self.assertFalse(path.exists())
        self.assertEqual(len(self.ctx.checkpoints), checkpoint_count)

    def test_sequential_edits_and_undo_refresh_file_version(self):
        path = self.root / "undo-version.txt"
        path.write_text("one", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "undo-version.txt"})
        first = la.run_tool(self.ctx, "edit_file", {
            "path": "undo-version.txt", "old_text": "one", "new_text": "two",
        })
        second = la.run_tool(self.ctx, "edit_file", {
            "path": "undo-version.txt", "old_text": "two", "new_text": "three",
        })
        self.assertEqual(first, "edited undo-version.txt")
        self.assertEqual(second, "edited undo-version.txt")
        self.assertEqual(path.read_text(encoding="utf-8"), "three")

        self.assertIn("restored", self.ctx.undo_last())
        self.assertEqual(path.read_text(encoding="utf-8"), "two")
        after_undo = la.run_tool(self.ctx, "write_file", {
            "path": "undo-version.txt", "content": "four",
        })
        self.assertTrue(after_undo.startswith("wrote "))
        self.assertEqual(path.read_text(encoding="utf-8"), "four")

    def test_undo_restored_version_does_not_allow_later_external_change(self):
        path = self.root / "undo-stale.txt"
        path.write_text("base", encoding="utf-8")
        la.run_tool(self.ctx, "read_file", {"path": "undo-stale.txt"})
        la.run_tool(self.ctx, "write_file", {
            "path": "undo-stale.txt", "content": "agent",
        })
        path.write_text("external", encoding="utf-8")

        self.assertIn("restored", self.ctx.undo_last())
        self.assertEqual(path.read_text(encoding="utf-8"), "base")
        path.write_text("agent", encoding="utf-8")
        refused = la.run_tool(self.ctx, "write_file", {
            "path": "undo-stale.txt", "content": "overwrite",
        })
        self.assertIn("changed on disk", refused)
        self.assertEqual(path.read_text(encoding="utf-8"), "agent")

    def test_edit_requires_unique_match(self):
        la.run_tool(self.ctx, "write_file", {"path": "x.py", "content": "dup\ndup\n"})
        result = la.run_tool(self.ctx, "edit_file",
                             {"path": "x.py", "old_text": "dup", "new_text": "y"})
        self.assertIn("appears 2 times", result)

    def test_grep_finds_lines(self):
        la.run_tool(self.ctx, "write_file", {"path": "m.py", "content": "alpha\nbeta needle\n"})
        out = la.run_tool(self.ctx, "grep", {"pattern": "needle"})
        self.assertIn("m.py:2", out)

    def test_list_files_skips_noise(self):
        la.run_tool(self.ctx, "write_file", {"path": "keep.py", "content": ""})
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules" / "junk.js").write_text("")
        out = la.run_tool(self.ctx, "list_files", {})
        self.assertIn("keep.py", out)
        self.assertNotIn("junk.js", out)

    def test_shell_declined_without_approval(self):
        answers = iter(["n"])
        ctx = la.Context(self.root, auto_yes=False,
                         input_fn=lambda prompt: next(answers),
                         print_fn=lambda s: None)
        out = la.run_tool(ctx, "run_shell", {"command": "echo should-not-run"})
        self.assertEqual(out, "user declined to run this command")

    def test_shell_runs_with_approval(self):
        ctx = la.Context(self.root, auto_yes=True, print_fn=lambda s: None)
        out = la.run_tool(ctx, "run_shell", {"command": "echo hello-agent"})
        self.assertIn("exit code 0", out)
        self.assertIn("hello-agent", out)

    def test_unknown_tool(self):
        self.assertIn("unknown tool", la.run_tool(self.ctx, "nope", {}))


class ProviderConvertTest(unittest.TestCase):
    MSGS = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "working",
         "tool_calls": [{"id": "t1", "name": "read_file", "args": {"path": "a.py"}}]},
        {"role": "tool", "tool_call_id": "t1", "name": "read_file", "content": "body"},
    ]

    def test_anthropic_shape(self):
        p = la.AnthropicProvider("k", "m")
        out = p._convert(self.MSGS)
        self.assertEqual(out[0], {"role": "user", "content": "hi"})
        blocks = out[1]["content"]
        self.assertEqual(blocks[1]["type"], "tool_use")
        self.assertEqual(blocks[1]["input"], {"path": "a.py"})
        self.assertEqual(out[2]["content"][0]["type"], "tool_result")
        self.assertEqual(out[2]["content"][0]["tool_use_id"], "t1")

    def test_openai_shape(self):
        p = la.OpenAIProvider("k", "m")
        out = p._convert("sys", self.MSGS)
        self.assertEqual(out[0]["role"], "system")
        self.assertEqual(out[2]["tool_calls"][0]["function"]["name"], "read_file")
        self.assertEqual(json.loads(out[2]["tool_calls"][0]["function"]["arguments"]),
                         {"path": "a.py"})
        self.assertEqual(out[3]["role"], "tool")
        self.assertEqual(out[3]["tool_call_id"], "t1")

    def test_no_key_is_a_clean_error(self):
        old = {k: os.environ.pop(k, None) for k in
               ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "LOOPHALT_AGENT_PROVIDER", "NEXVORA_PROVIDER")}
        try:
            with self.assertRaises(la.ToolError):
                la.make_provider()
        finally:
            for k, v in old.items():
                if v is not None:
                    os.environ[k] = v

    def test_ollama_needs_no_key(self):
        old = {k: os.environ.pop(k, None) for k in
               ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "LOOPHALT_AGENT_MODEL", "NEXVORA_MODEL", "OLLAMA_BASE_URL")}
        try:
            p = la.make_provider("ollama")
            self.assertEqual(p.base_url, "http://localhost:11434/v1")
            self.assertEqual(p.model, "qwen2.5-coder")
            self.assertEqual(p.api_key, "ollama")
        finally:
            for k, v in old.items():
                if v is not None:
                    os.environ[k] = v


class TestV03Features(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ctx = la.Context(self.tmp, auto_yes=True,
                              input_fn=lambda prompt="": "y",
                              print_fn=lambda *a: None)

    def tearDown(self):
        import shutil as _sh
        _sh.rmtree(self.tmp, ignore_errors=True)

    def test_scaffold_html(self):
        out = la.run_tool(self.ctx, "scaffold_project", {"template": "html", "name": "My Bakery"})
        self.assertIn("Scaffolded", out)
        idx = Path(self.tmp) / "my-bakery" / "index.html"
        self.assertTrue(idx.is_file())
        self.assertIn("My Bakery", idx.read_text(encoding="utf-8"))

    def test_scaffold_refuses_nonempty(self):
        la.run_tool(self.ctx, "scaffold_project", {"template": "flask", "name": "App One"})
        out = la.run_tool(self.ctx, "scaffold_project", {"template": "flask", "name": "App One"})
        self.assertIn("refusing to overwrite", out)

    def test_scaffold_unknown_template(self):
        out = la.run_tool(self.ctx, "scaffold_project", {"template": "rails", "name": "X"})
        self.assertIn("unknown template", out)

    def test_binary_read_guard(self):
        p = Path(self.tmp) / "blob.bin"
        p.write_bytes(b"\x00\x01\x02binary")
        out = la.run_tool(self.ctx, "read_file", {"path": "blob.bin"})
        self.assertIn("binary file", out)

    def test_text_extractor(self):
        html = ("<html><head><title>Hi</title><style>x{}</style></head><body>"
                "<h1>Head</h1><p>Some text</p><script>evil()</script>"
                "<a href='/about'>About</a></body></html>")
        title, text, links = la._TextExtractor().extract(html)
        self.assertEqual(title, "Hi")
        self.assertIn("Some text", text)
        self.assertNotIn("evil", text)
        self.assertIn("/about", links)

    def test_meta_map(self):
        metas = la._meta_map('<meta name="description" content="A bakery site">'
                             '<meta property="og:site_name" content="Bakery">')
        self.assertEqual(metas["description"], "A bakery site")
        self.assertEqual(metas["og:site_name"], "Bakery")

    def test_plan_mode_blocks_writes(self):
        self.ctx.plan_mode = True
        out = la.run_tool(self.ctx, "write_file", {"path": "x.txt", "content": "hi"})
        self.assertIn("plan mode is ON", out)
        self.assertFalse((Path(self.tmp) / "x.txt").exists())
        out2 = la.run_tool(self.ctx, "list_files", {})
        self.assertNotIn("plan mode", out2)

    def test_checkpoint_undo(self):
        la.run_tool(self.ctx, "write_file", {"path": "a.txt", "content": "v1"})
        la.run_tool(self.ctx, "edit_file", {"path": "a.txt", "old_text": "v1", "new_text": "v2"})
        self.assertEqual((Path(self.tmp) / "a.txt").read_text(encoding="utf-8"), "v2")
        msg = self.ctx.undo_last()
        self.assertIn("restored", msg)
        self.assertEqual((Path(self.tmp) / "a.txt").read_text(encoding="utf-8"), "v1")
        self.ctx.undo_last()
        self.assertFalse((Path(self.tmp) / "a.txt").exists())
        recreated = la.run_tool(self.ctx, "write_file", {
            "path": "a.txt", "content": "v3",
        })
        self.assertTrue(recreated.startswith("wrote "))

    def test_todo_write(self):
        out = la.run_tool(self.ctx, "todo_write",
                          {"items": [{"text": "step one", "status": "in_progress"},
                                     {"text": "step two"}]})
        self.assertIn("step one", out)
        self.assertEqual(len(self.ctx.todos), 2)

    def test_allowlist_skips_prompt(self):
        asked = []
        ctx = la.Context(self.tmp, auto_yes=False,
                         input_fn=lambda prompt="": asked.append(1) or "n",
                         print_fn=lambda *a: None,
                         allow_shell=["echo"])
        out = la.run_tool(ctx, "run_shell", {"command": "echo allowed-ran"})
        self.assertIn("allowed-ran", out)
        self.assertEqual(asked, [])

    def test_config_roundtrip(self):
        (Path(self.tmp) / ".nexvora.json").write_text(
            json.dumps({"provider": "ollama", "bogus": 1}), encoding="utf-8")
        cfg = la.load_config(self.tmp)
        self.assertEqual(cfg.get("provider"), "ollama")
        self.assertNotIn("bogus", cfg)

    def test_memory_and_commands(self):
        (Path(self.tmp) / "NEXVORA.md").write_text("Project rules here", encoding="utf-8")
        name, text = la.load_memory(self.tmp)
        self.assertEqual(name, "NEXVORA.md")
        self.assertIn("Project rules", text)
        d = Path(self.tmp) / ".nexvora" / "commands"
        d.mkdir(parents=True)
        (d / "review.md").write_text("Review $ARGUMENTS carefully", encoding="utf-8")
        cmds = la.load_commands(self.tmp)
        self.assertIn("review", cmds)

    def test_context_guard_trims(self):
        msgs = [{"role": "user", "content": "hi"},
                {"role": "tool", "tool_call_id": "1", "name": "read_file",
                 "content": "x" * 900000}]
        la._guard_context(msgs, budget=1000)
        self.assertIn("trimmed", msgs[1]["content"])

    def test_session_roundtrip(self):
        msgs = [{"role": "user", "content": "hello"}]
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = self.tmp
        try:
            la.save_session("test-one", msgs)
            loaded = la.load_session("test-one")
        finally:
            if old_home is not None:
                os.environ["HOME"] = old_home
        self.assertEqual(loaded, msgs)


class _StubProvider:
    """Minimal provider stub for compaction tests."""
    name = "stub"
    model = "stub-1"

    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def chat(self, system, messages):
        self.calls += 1
        if self.fail:
            raise RuntimeError("summariser down")
        return {"text": "SUMMARY: task in progress; a.py created; 1 error fixed.",
                "tool_calls": [], "usage": {}}


def _long_transcript(n_tool_pairs=14):
    msgs = [{"role": "user", "content": "Build the thing."},
            {"role": "assistant", "content": "On it."}]
    for i in range(n_tool_pairs):
        msgs.append({"role": "assistant", "content": "",
                     "tool_calls": [{"id": "t%d" % i, "name": "read_file",
                                     "args": {"path": "f%d.py" % i}}]})
        msgs.append({"role": "tool", "tool_call_id": "t%d" % i,
                     "name": "read_file", "content": "x" * 900})
    msgs.append({"role": "user", "content": "Now the next step."})
    msgs.append({"role": "assistant", "content": "Doing it."})
    return msgs


class TestCompaction(unittest.TestCase):
    def test_compacts_middle_keeps_head_and_tail(self):
        msgs = _long_transcript()
        stub = _StubProvider()
        self.assertTrue(la._compact_context(stub, "sys", msgs, budget=100))
        self.assertEqual(msgs[0]["content"], "Build the thing.")
        self.assertIn("context compacted", msgs[2]["content"])
        self.assertIn("SUMMARY:", msgs[2]["content"])
        self.assertEqual(msgs[-1]["content"], "Doing it.")
        self.assertLess(len(msgs), 20)

    def test_no_orphan_tool_results(self):
        msgs = _long_transcript()
        stub = _StubProvider()
        la._compact_context(stub, "sys", msgs, budget=100, keep_tail=9)
        for i, m in enumerate(msgs):
            if m["role"] == "tool":
                prev = msgs[i - 1]
                self.assertTrue(
                    prev.get("tool_calls") or prev["role"] == "tool",
                    "orphan tool result at %d" % i)

    def test_fallback_when_summariser_fails(self):
        msgs = _long_transcript()
        stub = _StubProvider(fail=True)
        self.assertTrue(la._compact_context(stub, "sys", msgs, budget=100))
        self.assertIn("structural summary", msgs[2]["content"])

    def test_under_budget_is_noop(self):
        msgs = _long_transcript()
        stub = _StubProvider()
        self.assertFalse(la._compact_context(stub, "sys", msgs, budget=10 ** 9))
        self.assertEqual(stub.calls, 0)


class TestMediaTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nexvora-media-")
        self.ctx = la.Context(self.tmp, print_fn=lambda s: None)
        self.saved_env = dict(os.environ)
        self.bindir = Path(self.tmp) / "bin"
        self.bindir.mkdir()

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved_env)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _fake_bin(self, name, body):
        p = self.bindir / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755)
        os.environ["PATH"] = str(self.bindir)

    def test_make_audio_with_engine(self):
        self._fake_bin("edge-tts",
                       "#!/bin/sh\nout=\"\"\nprev=\"\"\nfor a in \"$@\"; do "
                       "if [ \"$prev\" = \"--write-media\" ]; then out=\"$a\"; fi; "
                       "prev=\"$a\"; done\nprintf 'FAKEAUDIO' > \"$out\"\n")
        out = la.run_tool(self.ctx, "make_audio", {"text": "hello", "out": "n.mp3"})
        self.assertIn("audio written: n.mp3", out)
        self.assertEqual(Path(self.tmp, "n.mp3").read_bytes(), b"FAKEAUDIO")

    def test_make_audio_no_engine(self):
        os.environ["PATH"] = str(self.bindir)  # empty bin dir
        out = la.run_tool(self.ctx, "make_audio", {"text": "hello", "out": "n.mp3"})
        self.assertTrue(out.startswith("error: no TTS engine available"))

    def test_make_video_with_reelforge(self):
        fake = Path(self.tmp) / "reelforge.py"
        fake.write_text(
            "import sys\n"
            "out = sys.argv[sys.argv.index('--out') + 1]\n"
            "open(out, 'wb').write(b'FAKEVIDEO')\n"
            "print('rendered ok')\n", encoding="utf-8")
        os.environ["REELFORGE_PATH"] = str(fake)
        Path(self.tmp, "script.txt").write_text("scene one\n", encoding="utf-8")
        out = la.run_tool(self.ctx, "make_video",
                          {"script_file": "script.txt", "out": "v.mp4"})
        self.assertIn("video written: v.mp4", out)
        self.assertEqual(Path(self.tmp, "v.mp4").read_bytes(), b"FAKEVIDEO")

    def test_make_video_missing_engine_and_plan_block(self):
        os.environ.pop("REELFORGE_PATH", None)
        os.environ["PATH"] = str(self.bindir)
        out = la.run_tool(self.ctx, "make_video",
                          {"script_file": "s.txt", "out": "v.mp4"})
        self.assertTrue(out.startswith("error: ReelForge not found"))
        self.ctx.plan_mode = True
        blocked = la.run_tool(self.ctx, "make_video",
                              {"script_file": "s.txt", "out": "v.mp4"})
        self.assertTrue(blocked.startswith("error: plan mode is ON"))


class TestReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nexvora-review-")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.env = env
        subprocess.run(["git", "init", "-q", self.tmp], check=True, env=env)
        Path(self.tmp, "app.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", self.tmp, "add", "."], check=True, env=env)
        subprocess.run(["git", "-C", self.tmp, "commit", "-qm", "init"],
                       check=True, env=env)
        Path(self.tmp, "app.py").write_text("x = 2\n", encoding="utf-8")
        Path(self.tmp, "new.py").write_text("y = 3\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_gather_review(self):
        diff, files, untracked = la.gather_review(Path(self.tmp))
        self.assertIn("-x = 1", diff)
        self.assertIn("+x = 2", diff)
        self.assertEqual(files, ["app.py"])
        self.assertEqual(untracked, ["new.py"])

    def test_run_review_readonly_and_prompt(self):
        seen = {}

        class Stub:
            name = "stub"
            model = "m"
            def chat(self, system, messages):
                seen["system"] = system
                seen["prompt"] = messages[-1]["content"]
                seen["plan"] = ctx.plan_mode
                return {"text": "VERDICT: approve", "tool_calls": [],
                        "usage": {"input": 0, "output": 0}}

        ctx = la.Context(self.tmp, print_fn=lambda s: None)
        out = la.run_review(Stub(), ctx)
        self.assertEqual(out, "VERDICT: approve")
        self.assertIn("+x = 2", seen["prompt"])
        self.assertIn("new.py", seen["prompt"])
        self.assertTrue(seen["plan"])       # forced read-only during review
        self.assertFalse(ctx.plan_mode)     # restored afterwards
        self.assertIn("code-review mode", seen["system"])

    def test_not_a_repo(self):
        plain = tempfile.mkdtemp(prefix="nexvora-norepo-")
        try:
            with self.assertRaises(la.ToolError):
                la.gather_review(Path(plain))
        finally:
            shutil.rmtree(plain, ignore_errors=True)


class TestSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nexvora-skills-")
        base = Path(self.tmp) / ".nexvora" / "skills"
        (base / "seo-audit").mkdir(parents=True)
        (base / "seo-audit" / "SKILL.md").write_text(
            "---\nname: seo-audit\ndescription: Audit a site's SEO\n---\n"
            "Step 1: check titles.\nStep 2: check headings.\n", encoding="utf-8")
        (base / "release.md").write_text(
            "Just release instructions, no frontmatter.\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_load_both_layouts(self):
        skills = la.load_skills(self.tmp)
        self.assertEqual(sorted(skills), ["release", "seo-audit"])
        self.assertEqual(skills["seo-audit"]["description"], "Audit a site's SEO")
        self.assertIn("Step 1: check titles.", skills["seo-audit"]["body"])
        self.assertEqual(skills["release"]["description"], "")

    def test_use_skill_tool(self):
        ctx = la.Context(self.tmp, print_fn=lambda s: None)
        ctx.skills = la.load_skills(self.tmp)
        out = la.run_tool(ctx, "use_skill", {"name": "seo-audit"})
        self.assertIn("Step 2: check headings.", out)
        missing = la.run_tool(ctx, "use_skill", {"name": "nope"})
        self.assertTrue(missing.startswith("error: no skill named"))

    def test_catalogue(self):
        cat = la.skills_catalogue(la.load_skills(self.tmp))
        self.assertIn("- seo-audit: Audit a site's SEO", cat)
        self.assertEqual(la.skills_catalogue({}), "")


class TestStreaming(unittest.TestCase):
    def test_anthropic_stream(self):
        p = la.AnthropicProvider("k", "m")
        events = [
            {"type": "message_start", "message": {"usage": {"input_tokens": 11}}},
            {"type": "content_block_start", "content_block": {"type": "text"}},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hel"}},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "lo"}},
            {"type": "content_block_stop"},
            {"type": "content_block_start",
             "content_block": {"type": "tool_use", "id": "t1", "name": "grep"}},
            {"type": "content_block_delta",
             "delta": {"type": "input_json_delta", "partial_json": "{\"pat"}},
            {"type": "content_block_delta",
             "delta": {"type": "input_json_delta", "partial_json": "tern\": \"x\"}"}},
            {"type": "content_block_stop"},
            {"type": "message_delta", "usage": {"output_tokens": 7}},
        ]
        chunks = []
        out = p._parse_stream(events, chunks.append)
        self.assertEqual(out["text"], "Hello")
        self.assertEqual("".join(chunks), "Hello")
        self.assertEqual(out["tool_calls"],
                         [{"id": "t1", "name": "grep", "args": {"pattern": "x"}}])
        self.assertEqual(out["usage"], {"input": 11, "output": 7})

    def test_openai_stream(self):
        p = la.OpenAIProvider("k", "m")
        events = [
            {"choices": [{"delta": {"content": "Hi "}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "id": "c1", "function": {"name": "read_file",
                                                      "arguments": "{\"pa"}}]}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "function": {"arguments": "th\": \"a.py\"}"}}]}}]},
            {"choices": [], "usage": {"prompt_tokens": 3, "completion_tokens": 4}},
        ]
        chunks = []
        out = p._parse_stream(events, chunks.append)
        self.assertEqual(out["text"], "Hi ")
        self.assertEqual(out["tool_calls"],
                         [{"id": "c1", "name": "read_file", "args": {"path": "a.py"}}])
        self.assertEqual(out["usage"], {"input": 3, "output": 4})

    def test_gemini_stream(self):
        p = la.GeminiProvider("k", "m")
        events = [
            {"candidates": [{"content": {"parts": [{"text": "par"}]}}],
             "usageMetadata": {"promptTokenCount": 2, "candidatesTokenCount": 1}},
            {"candidates": [{"content": {"parts": [
                {"text": "tial"},
                {"functionCall": {"name": "grep", "args": {"pattern": "y"}}}]}}],
             "usageMetadata": {"promptTokenCount": 2, "candidatesTokenCount": 3}},
        ]
        chunks = []
        out = p._parse_stream(events, chunks.append)
        self.assertEqual(out["text"], "partial")
        self.assertEqual(out["tool_calls"][0]["name"], "grep")
        self.assertEqual(out["usage"], {"input": 2, "output": 3})

    def test_agent_turn_streams_and_falls_back(self):
        class Streamy:
            name = "streamy"
            model = "m"
            def __init__(self, fail=False):
                self.fail = fail
                self.chat_called = False
            def chat_stream(self, system, messages, on_text):
                if self.fail:
                    raise RuntimeError("boom")
                on_text("streamed")
                return {"text": "streamed", "tool_calls": [],
                        "usage": {"input": 1, "output": 1}}
            def chat(self, system, messages):
                self.chat_called = True
                return {"text": "plain", "tool_calls": [],
                        "usage": {"input": 0, "output": 0}}

        tmp = tempfile.mkdtemp(prefix="nexvora-stream-")
        try:
            shown = []
            ctx = la.Context(tmp, print_fn=lambda s: None)
            ctx.stream_fn = shown.append
            prov = Streamy()
            msgs = []
            la.agent_turn(prov, ctx, msgs, "hi", system="sys")
            self.assertEqual("".join(shown), "streamed\n")
            self.assertFalse(prov.chat_called)
            # stream dies before any text -> plain chat fallback
            shown.clear()
            prov2 = Streamy(fail=True)
            msgs2 = []
            la.agent_turn(prov2, ctx, msgs2, "hi", system="sys")
            self.assertTrue(prov2.chat_called)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestGemini(unittest.TestCase):
    def setUp(self):
        self.p = la.GeminiProvider("test-key", "gemini-3-flash-preview")

    def test_convert_merges_and_maps_roles(self):
        msgs = [
            {"role": "user", "content": "build it"},
            {"role": "assistant", "content": "",
             "tool_calls": [{"id": "gemini-0", "name": "read_file",
                             "args": {"path": "a.py"}}]},
            {"role": "tool", "tool_call_id": "gemini-0", "name": "read_file",
             "content": "print(1)"},
            {"role": "tool", "tool_call_id": "gemini-1", "name": "list_files",
             "content": "a.py"},
        ]
        contents = self.p._convert(msgs)
        self.assertEqual([c["role"] for c in contents], ["user", "model", "user"])
        fc = contents[1]["parts"][0]["functionCall"]
        self.assertEqual(fc["name"], "read_file")
        # both tool results merged into ONE user turn, matched by name
        responses = contents[2]["parts"]
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["functionResponse"]["name"], "read_file")
        self.assertEqual(responses[1]["functionResponse"]["name"], "list_files")

    def test_parse_text_and_calls(self):
        data = {"candidates": [{"content": {"parts": [
            {"text": "working on it"},
            {"functionCall": {"name": "grep", "args": {"pattern": "x"}}},
        ]}}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5}}
        out = self.p._parse(data)
        self.assertEqual(out["text"], "working on it")
        self.assertEqual(out["tool_calls"][0]["name"], "grep")
        self.assertEqual(out["tool_calls"][0]["args"], {"pattern": "x"})
        self.assertEqual(out["usage"], {"input": 10, "output": 5})

    def test_thought_signature_round_trip(self):
        # Gemini 3 attaches a thoughtSignature to each functionCall and
        # demands it back on the next turn (HTTP 400 without it).
        data = {"candidates": [{"content": {"parts": [
            {"functionCall": {"name": "write_file", "args": {"path": "a.txt"}},
             "thoughtSignature": "sig-abc"},
        ]}}], "usageMetadata": {}}
        out = self.p._parse(data)
        self.assertEqual(out["tool_calls"][0]["thought_signature"], "sig-abc")
        msgs = [
            {"role": "user", "content": "go"},
            {"role": "assistant", "content": "", "tool_calls": out["tool_calls"]},
        ]
        contents = self.p._convert(msgs)
        part = contents[1]["parts"][0]
        self.assertEqual(part["functionCall"]["name"], "write_file")
        self.assertEqual(part["thoughtSignature"], "sig-abc")

    def test_make_provider_gemini(self):
        saved = dict(os.environ)
        try:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ["GEMINI_API_KEY"] = "k"
            prov = la.make_provider("gemini")
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIsInstance(prov, la.GeminiProvider)
        self.assertEqual(prov.model, "gemini-3-flash-preview")


class TestMcp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nexvora-mcp-")
        self.out = []
        self.ctx = la.Context(self.tmp, input_fn=lambda prompt: "y",
                              print_fn=self.out.append)
        self.servers = []

    def tearDown(self):
        for srv in self.servers:
            srv.close()
        del la.DYNAMIC_TOOLS[:]
        la.MCP_DISPATCH.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _config(self):
        fake = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "fake_mcp_server.py")
        return {"mcp_servers": {"fake": {"command": [sys.executable, fake]}}}

    def test_connect_registers_and_calls(self):
        self.servers = la.connect_mcp_servers(self._config(),
                                              print_fn=self.out.append)
        self.assertEqual(len(self.servers), 1)
        names = [t["name"] for t in la.all_tool_specs()]
        self.assertIn("mcp__fake__echo_upper", names)
        result = la.run_tool(self.ctx, "mcp__fake__echo_upper", {"text": "abc"})
        self.assertEqual(result, "ABC")

    def test_plan_mode_blocks_mcp(self):
        self.servers = la.connect_mcp_servers(self._config(),
                                              print_fn=self.out.append)
        self.ctx.plan_mode = True
        result = la.run_tool(self.ctx, "mcp__fake__echo_upper", {"text": "abc"})
        self.assertTrue(result.startswith("error: plan mode is ON"))

    def test_bad_server_is_skipped(self):
        servers = la.connect_mcp_servers(
            {"mcp_servers": {"nope": {"command": ["/nonexistent/binary-xyz"]}}},
            print_fn=self.out.append)
        self.assertEqual(servers, [])

    def test_spec_schema_normalises_both_shapes(self):
        flat = {"properties": {"a": {}}, "required": ["a"]}
        nested = {"input_schema": {"properties": {"b": {}}, "required": []}}
        self.assertEqual(la._spec_schema(flat), ({"a": {}}, ["a"]))
        self.assertEqual(la._spec_schema(nested), ({"b": {}}, []))
        # every built-in spec must normalise without raising
        for spec in la.TOOL_SPECS:
            props, req = la._spec_schema(spec)
            self.assertIsInstance(props, dict)
            self.assertIsInstance(req, list)


class TestSubAgents(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.printed = []
        self.ctx = la.Context(self.root, auto_yes=True,
                              print_fn=self.printed.append)

    def tearDown(self):
        self.tmp.cleanup()

    def test_spawn_agent_round_trip(self):
        # script order: parent asks to spawn -> child answers -> parent wraps up
        provider = ScriptedProvider([
            {"text": "", "tool_calls": [call("c1", "spawn_agent",
                                             {"task": "count the files"})]},
            {"text": "There are 3 files.", "tool_calls": []},
            {"text": "Done — the sub-agent reports 3 files.", "tool_calls": []},
        ])
        messages = []
        final = la.agent_turn(provider, self.ctx, messages, "delegate it")
        self.assertIn("3 files", final)
        tool_msgs = [m for m in messages if m["role"] == "tool"]
        self.assertEqual(len(tool_msgs), 1)
        self.assertIn("[sub-agent result]", tool_msgs[0]["content"])
        self.assertIn("There are 3 files.", tool_msgs[0]["content"])

    def test_depth_cap(self):
        self.ctx.depth = 1
        self.ctx.provider = ScriptedProvider([])
        out = la.tool_spawn_agent(self.ctx, "anything")
        self.assertIn("depth cap", out)

    def test_no_provider_is_clean_error(self):
        out = la.tool_spawn_agent(self.ctx, "anything")
        self.assertIn("no provider", out)


class TestAutomations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="nexvora-auto-")
        self.root = Path(self.tmp)
        self.ctx = la.Context(self.tmp, auto_yes=True, print_fn=lambda s: None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _spec(self, name):
        p = self.root / ".nexvora" / "automations" / (name + ".json")
        return json.loads(p.read_text(encoding="utf-8"))

    def _create(self, name="pr-watch", schedule="15m",
                task="Check for new PRs and merge the verified ones."):
        return la.run_tool(self.ctx, "make_automation",
                           {"name": name, "schedule": schedule, "task": task})

    def test_create_spec_fields(self):
        out = self._create()
        self.assertIn("saved", out)
        spec = self._spec("pr-watch")
        self.assertEqual(spec["name"], "pr-watch")
        self.assertEqual(spec["schedule"], "15m")
        self.assertEqual(spec["task"],
                         "Check for new PRs and merge the verified ones.")
        self.assertTrue(spec["enabled"])
        self.assertIsNone(spec["last_run"])
        self.assertIn("created_at", spec)

    def test_schedule_label_normalises(self):
        self.assertIn("saved", self._create(name="two-hours", schedule="120m"))
        self.assertEqual(self._spec("two-hours")["schedule"], "2h")
        self.assertIn("saved", self._create(name="daily", schedule="09:30"))
        self.assertEqual(self._spec("daily")["schedule"], "09:30")

    def test_list_shows_jobs_and_due_state(self):
        empty = la.run_tool(self.ctx, "list_automations", {})
        self.assertIn("no automations", empty)
        self._create()
        self._create(name="morning-report", schedule="09:30",
                     task="Summarise yesterday's changes.")
        out = la.run_tool(self.ctx, "list_automations", {})
        self.assertIn("pr-watch", out)
        self.assertIn("morning-report", out)
        self.assertIn("09:30", out)
        self.assertIn("DUE NOW", out)  # a never-run interval job is due

    def test_bad_schedule_rejected(self):
        for bad in ("every hour", "25:00", "9:99", "0m", "", "weekly"):
            out = self._create(name="x-job", schedule=bad)
            self.assertTrue(out.startswith("error:"), bad)
        self.assertEqual(la._load_automations(self.ctx), [])

    def test_bad_name_rejected(self):
        for bad in ("Bad Name", "../evil", "UPPER", "has space", "-lead", ""):
            out = self._create(name=bad)
            self.assertTrue(out.startswith("error:"), bad)
        self.assertEqual(la._load_automations(self.ctx), [])

    def test_empty_task_rejected(self):
        out = self._create(task="   ")
        self.assertTrue(out.startswith("error:"))
        self.assertEqual(la._load_automations(self.ctx), [])

    def test_duplicate_name_rejected(self):
        self.assertIn("saved", self._create())
        out = self._create()
        self.assertIn("already exists", out)

    def test_remove(self):
        self._create(name="gone")
        out = la.run_tool(self.ctx, "remove_automation", {"name": "gone"})
        self.assertIn("removed", out)
        self.assertFalse(
            (self.root / ".nexvora" / "automations" / "gone.json").exists())
        again = la.run_tool(self.ctx, "remove_automation", {"name": "gone"})
        self.assertTrue(again.startswith("error:"))

    def test_due_interval(self):
        now = datetime(2026, 12, 4, 12, 0, 0)
        spec = {"name": "a", "schedule": "15m", "enabled": True, "last_run": None}
        self.assertTrue(la.automation_is_due(spec, now))          # never run
        spec["last_run"] = "2026-12-04T11:50:00"
        self.assertFalse(la.automation_is_due(spec, now))         # 10m < 15m
        spec["last_run"] = "2026-12-04T11:40:00"
        self.assertTrue(la.automation_is_due(spec, now))          # 20m > 15m
        self.assertEqual(la.automation_next_due(spec, now),
                         datetime(2026, 12, 4, 11, 55, 0))

    def test_due_daily(self):
        spec = {"name": "d", "schedule": "09:30", "enabled": True, "last_run": None}
        self.assertFalse(la.automation_is_due(spec, datetime(2026, 12, 4, 9, 0)))
        self.assertTrue(la.automation_is_due(spec, datetime(2026, 12, 4, 10, 0)))
        spec["last_run"] = "2026-12-04T09:35:00"
        self.assertFalse(la.automation_is_due(spec, datetime(2026, 12, 4, 10, 0)))
        self.assertEqual(la.automation_next_due(spec, datetime(2026, 12, 4, 10, 0)),
                         datetime(2026, 12, 5, 9, 30))
        self.assertTrue(la.automation_is_due(spec, datetime(2026, 12, 5, 9, 45)))

    def test_disabled_never_due(self):
        spec = {"name": "off", "schedule": "15m", "enabled": False, "last_run": None}
        self.assertFalse(la.automation_is_due(spec, datetime(2026, 12, 4, 12, 0)))
        self.assertIn("saved", la.run_tool(
            self.ctx, "make_automation",
            {"name": "off-job", "schedule": "15m", "task": "do it",
             "enabled": False}))
        provider = ScriptedProvider([{"text": "should not happen", "tool_calls": []}])
        ran = la.run_due_automations(provider, self.ctx,
                                     now=datetime(2026, 12, 4, 12, 0))
        self.assertEqual(ran, [])
        self.assertEqual(provider.calls, 0)

    def test_run_due_with_stub_provider(self):
        self._create()
        provider = ScriptedProvider(
            [{"text": "Checked: 2 PRs, nothing to merge.", "tool_calls": []}])
        now = datetime(2026, 12, 4, 12, 0, 0)
        ran = la.run_due_automations(provider, self.ctx, now=now)
        self.assertEqual([r["name"] for r in ran], ["pr-watch"])
        self.assertEqual(ran[0]["status"], "ok")
        self.assertEqual(self._spec("pr-watch")["last_run"], "2026-12-04T12:00:00")
        log = self.root / ".nexvora" / "automations" / "logs" / "pr-watch.log"
        self.assertTrue(log.is_file())
        text = log.read_text(encoding="utf-8")
        self.assertIn("status=ok", text)
        self.assertIn("nothing to merge", text)
        # same moment again: the 15m interval has not elapsed -> not due
        ran2 = la.run_due_automations(provider, self.ctx, now=now)
        self.assertEqual(ran2, [])

    def test_plan_mode_blocks_create(self):
        self.ctx.plan_mode = True
        out = self._create(name="blocked")
        self.assertTrue(out.startswith("error: plan mode is ON"))
        self.assertEqual(la._load_automations(self.ctx), [])

    def test_design_automation_from_model_json(self):
        provider = ScriptedProvider([
            {"text": 'Here is the design: {"name": "inbox-watch", "schedule": "1h", '
                     '"task": "Check the inbox and flag anything urgent.", '
                     '"enabled": true}', "tool_calls": []}])
        spec = la.design_automation(provider, self.ctx,
                                    "check my inbox every hour for urgent mail")
        self.assertEqual(spec["name"], "inbox-watch")
        self.assertEqual(spec["schedule"], "1h")
        self.assertTrue(
            (self.root / ".nexvora" / "automations" / "inbox-watch.json").is_file())

    def test_design_automation_garbage_saves_nothing(self):
        provider = ScriptedProvider([{"text": "Sure thing, done!", "tool_calls": []}])
        with self.assertRaises(la.ToolError):
            la.design_automation(provider, self.ctx, "do something hourly")
        self.assertEqual(la._load_automations(self.ctx), [])


class TestMoonshotProvider(unittest.TestCase):
    def test_make_provider_moonshot(self):
        saved = dict(os.environ)
        try:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ.pop("GEMINI_API_KEY", None)
            os.environ["MOONSHOT_API_KEY"] = "k"
            prov = la.make_provider("moonshot")
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIsInstance(prov, la.OpenAIProvider)
        self.assertEqual(prov.base_url, "https://api.moonshot.ai/v1")
        self.assertEqual(prov.model, "kimi-k3")


class TestGroqProvider(unittest.TestCase):
    def test_make_provider_groq(self):
        saved = dict(os.environ)
        try:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ.pop("GEMINI_API_KEY", None)
            os.environ["GROQ_API_KEY"] = "k"
            prov = la.make_provider("groq")
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIsInstance(prov, la.OpenAIProvider)
        self.assertEqual(prov.base_url, "https://api.groq.com/openai/v1")
        self.assertEqual(prov.model, "openai/gpt-oss-120b")
        self.assertEqual(prov.name, "groq")


class TestOpenRouterProvider(unittest.TestCase):
    def test_make_provider_openrouter(self):
        saved = dict(os.environ)
        try:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ.pop("GEMINI_API_KEY", None)
            os.environ["OPENROUTER_API_KEY"] = "k"
            prov = la.make_provider("openrouter")
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIsInstance(prov, la.OpenAIProvider)
        self.assertEqual(prov.base_url, "https://openrouter.ai/api/v1")
        self.assertEqual(prov.model, "nvidia/nemotron-3-ultra-550b-a55b:free")
        self.assertEqual(prov.name, "openrouter")


class TestMistralProvider(unittest.TestCase):
    def test_make_provider_mistral(self):
        saved = dict(os.environ)
        try:
            os.environ.pop("ANTHROPIC_API_KEY", None)
            os.environ.pop("OPENAI_API_KEY", None)
            os.environ.pop("GEMINI_API_KEY", None)
            os.environ["MISTRAL_API_KEY"] = "k"
            prov = la.make_provider("mistral")
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIsInstance(prov, la.OpenAIProvider)
        self.assertEqual(prov.base_url, "https://api.mistral.ai/v1")
        self.assertEqual(prov.model, "codestral-latest")
        self.assertEqual(prov.name, "mistral")


class TestConnectorKey(unittest.TestCase):
    def test_unknown_connector_returns_none(self):
        self.assertIsNone(la._connector_key("custom.does-not-exist-xyz"))


class TestWebSearch(unittest.TestCase):
    def test_registered(self):
        self.assertIn("web_search", la.TOOL_FUNCS)
        names = [t["name"] for t in la.TOOL_SPECS]
        self.assertIn("web_search", names)

    def test_empty_query_rejected(self):
        with self.assertRaises(la.ToolError):
            la.tool_web_search(None, "")
        with self.assertRaises(la.ToolError):
            la.tool_web_search(None, "   ")

    def test_formats_results_and_clamps_limit(self):
        payload = {"results": [
            {"title": "One", "url": "https://a.example", "description": "first"},
            {"title": "Two", "url": "https://b.example", "description": "second"},
            {"title": "Three", "url": "https://c.example", "description": "third"},
        ]}

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(payload).encode()

        orig_open = la.urllib.request.urlopen
        orig_key = os.environ.get("YEP_API_KEY")
        os.environ["YEP_API_KEY"] = "test-key"
        la.urllib.request.urlopen = lambda req, timeout=0: FakeResp()
        try:
            out = la.tool_web_search(None, "anything", limit=2)
        finally:
            la.urllib.request.urlopen = orig_open
            if orig_key is None:
                os.environ.pop("YEP_API_KEY", None)
            else:
                os.environ["YEP_API_KEY"] = orig_key
        self.assertIn("1. One", out)
        self.assertIn("2. Two", out)
        self.assertNotIn("Three", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
