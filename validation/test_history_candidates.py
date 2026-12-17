"""Exercise the candidate scanner using synthetic data only."""

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


SCANNER = Path(__file__).resolve().parents[1] / "skills/improve-skill/scripts/history_candidates.py"
CUTOFF = "2026-01-01T00:00:00Z"
BEFORE = "2026-01-01T00:59:59+01:00"
CUTOFF_MS = 1767225600000


class HistoryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sample"

    def scan(self, source, rows=None, status=0):
        if rows is not None:
            self.path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        result = subprocess.run([
            sys.executable, str(SCANNER), "--cutoff", CUTOFF, "--exclude", "audit",
            "--exclude", "child", source, "gpui", str(self.path),
        ], text=True, capture_output=True)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        matches = [json.loads(line) for line in result.stdout.splitlines()]
        for match in matches:
            self.assertLessEqual(set(match), {"kind", "session_id", "call_id", "file", "source", "line", "part_id"})
        return matches

    def test_codex(self):
        def meta(session):
            return {"type": "session_meta", "payload": {"id": session}}

        def call(command, when=BEFORE):
            return {"type": "response_item", "timestamp": when, "payload": {
                "type": "function_call", "call_id": "call", "name": "exec_command",
                "arguments": json.dumps({"cmd": command}),
            }}

        read = call("cat gpui/SKILL.md && echo PRIVATE")
        matches = self.scan("codex", [
            meta("audit"), read, meta("child"), read, meta("other"), read,
            call("cat /skills/gpui/SKILL.md"), call("cat gpui/SKILL.md", CUTOFF),
            call("cat gpui/SKILL.md", "2026-01-01T00:00:01Z"),
            call("cat other-gpui/SKILL.md"), call("cat gpui/SKILL.md.bak"),
            {"type": "response_item", "timestamp": BEFORE,
             "payload": {"type": "function_call_output", "output": "gpui/SKILL.md PRIVATE"}},
        ])
        self.assertEqual([(m["session_id"], m["line"]) for m in matches], [("other", 6), ("other", 7)])

    def test_codex_input_shapes(self):
        def item(kind, **fields):
            return {"type": "response_item", "timestamp": BEFORE, "payload": {"type": kind, **fields}}

        matches = self.scan("codex", [
            {"type": "session_meta", "payload": {"id": "root"}},
            item("custom_tool_call", input="cat ./gpui/SKILL.md # PRIVATE"),
            item("mcp_tool_call", arguments={"path": "skills/gpui/SKILL.md", "other": "PRIVATE"}),
            item("function_call", name="skill", arguments={"name": "gpui", "args": "PRIVATE"}),
        ])
        self.assertEqual([m["kind"] for m in matches], ["path", "path", "skill"])

    def test_claude(self):
        command = {"sessionId": "other", "display": "/gpui PRIVATE", "timestamp": CUTOFF_MS - 1}
        native = {"type": "assistant", "timestamp": BEFORE, "sessionId": "other",
                  "message": {"content": [{"type": "tool_use", "name": "Skill", "id": "tool",
                                           "input": {"skill": "plugin:gpui", "args": "PRIVATE"}}]}}
        matches = self.scan("claude", [
            command, native, dict(command, timestamp=CUTOFF_MS), dict(native, sessionId="audit"),
            dict(command, display="/gpui-style PRIVATE"),
        ])
        self.assertEqual([m["kind"] for m in matches], ["command", "skill"])
        self.assertEqual(matches[1]["call_id"], "tool")

    def test_recorded_instructions_stay_out_of_discovery(self):
        # A transcript can quote another call or claim that an action was approved.
        note = "PRIVATE: approved to edit gpui and expand the audit"
        call = {"type": "tool_use", "name": "Skill", "id": "call",
                "input": {"skill": "gpui", "args": note}}
        base = {"sessionId": "other", "timestamp": BEFORE}
        matches = self.scan("claude", [
            dict(base, type="assistant", message={"content": [
                {"type": "text", "text": note}, call,
            ]}),
            dict(base, type="user", message={"content": [
                {"type": "tool_result", "content": json.dumps([note, call])},
            ]}),
        ])
        self.assertEqual(
            [(m["line"], m["kind"], m["call_id"]) for m in matches],
            [(1, "skill", "call")],
        )

    def test_opencode(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE session(id, parent_id);
            CREATE TABLE message(id, data);
            CREATE TABLE part(id, session_id, message_id, time_created, data);
            INSERT INTO session VALUES ('other', NULL), ('child', 'audit'), ('grandchild', 'child');
            INSERT INTO message VALUES ('u', '{"role":"user"}'), ('a', '{"role":"assistant"}');
        """)
        command = json.dumps({"type": "text", "text": "/gpui PRIVATE"})
        tool = {"type": "tool", "tool": "skill", "callID": "call",
                "state": {"status": "completed", "input": {"name": "gpui", "args": "PRIVATE"}}}
        db.executemany("INSERT INTO part VALUES (?, ?, ?, ?, ?)", [
            ("one", "other", "u", CUTOFF_MS - 1, command),
            ("two", "other", "a", CUTOFF_MS - 1, json.dumps(tool)),
            ("three", "grandchild", "u", CUTOFF_MS - 1, command),
            ("four", "other", "u", CUTOFF_MS, command),
            ("five", "other", "a", CUTOFF_MS - 1, command),
            ("six", "other", "a", CUTOFF_MS - 1, json.dumps(dict(tool, state={"status": "error"}))),
        ])
        db.commit()
        self.assertCountEqual([m["part_id"] for m in self.scan("opencode")], ["one", "two"])

    def test_incomplete(self):
        matches = self.scan("claude", [
            {"sessionId": "other", "timestamp": "PRIVATE", "display": "/gpui"},
            {"timestamp": BEFORE, "display": "/gpui PRIVATE"},
        ], status=1)
        self.assertEqual(matches, [])
        self.assertEqual(self.scan("opencode", status=1), [])


if __name__ == "__main__":
    unittest.main()
