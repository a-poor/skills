"""Find candidate locators in explicitly selected local history files."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import sys


def timestamp(value):
    # Claude history and OpenCode store Unix milliseconds. Reject ambiguous units.
    if isinstance(value, int) and 10**12 <= value < 10**13:
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            return parsed
    raise ValueError("expected a timestamp with a timezone")


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:-]+", value) is not None


def as_dict(value):
    return value if isinstance(value, dict) else {}


def contains_path(value, pattern):
    if isinstance(value, dict):
        return any(contains_path(item, pattern) for item in value.values())
    if isinstance(value, list):
        return any(contains_path(item, pattern) for item in value)
    return isinstance(value, str) and pattern.search(value) is not None


def tool_kind(tool, args, target, pattern):
    if isinstance(args, str) and args.lstrip().startswith(("{", "[", '"')):
        args = json.loads(args)
    if str(tool).lower() == "skill":
        name = as_dict(args).get("skill") or as_dict(args).get("name")
        if isinstance(name, str) and name.split(":")[-1] == target:
            return "skill"
    elif contains_path(args, pattern):
        return "path"


def json_lines(path, source):
    rollout = None
    with path.open("rb") as stream:
        for line, raw in enumerate(stream, 1):
            try:
                row = json.loads(raw)
                if not isinstance(row, dict):
                    raise ValueError
            except (ValueError, RecursionError):
                yield None, None, {}, {}
                continue
            if source == "codex":
                payload = as_dict(row.get("payload"))
                if row.get("type") == "session_meta":
                    rollout = payload.get("id")
                    continue
                if row.get("type") != "response_item" or payload.get("type") not in (
                    "function_call", "custom_tool_call", "mcp_tool_call"
                ):
                    continue
                session = rollout
            else:
                session = row.get("sessionId") or row.get("session_id")
            yield session, row.get("timestamp"), {"line": line}, row


def parts(path, excluded, cutoff):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        rows = db.execute("""
            WITH RECURSIVE omit(id) AS (
                SELECT value FROM json_each(?)
                UNION
                SELECT s.id FROM session s JOIN omit ON s.parent_id = omit.id
            )
            SELECT p.session_id, p.time_created, p.id, json_extract(m.data, '$.role'), p.data
            FROM part p JOIN message m ON p.message_id = m.id
            WHERE p.session_id NOT IN (SELECT id FROM omit)
              AND (p.time_created < ? OR typeof(p.time_created) != 'integer')
        """, (json.dumps(sorted(excluded)), cutoff.timestamp() * 1000))
        for session, created, part_id, role, part in rows:
            yield session, created, {"part_id": part_id}, (role, part)


def matches(source, row, target, pattern):
    if source == "codex":
        call = row["payload"]
        args = call.get("arguments") or call.get("input")
        yield tool_kind(call.get("name"), args, target, pattern), call.get("call_id") or call.get("id")
        return
    if source == "opencode":
        role, data = row
        part = json.loads(data)
        if role == "assistant" and part["type"] == "tool":
            state = part["state"]
            if state["status"] == "completed":
                yield tool_kind(part["tool"], state["input"], target, pattern), part.get("callID")
        text = part.get("text") if role == "user" and part["type"] == "text" else None
    else:
        if row.get("type") == "assistant":
            for item in as_dict(row.get("message")).get("content", []):
                if as_dict(item).get("type") == "tool_use":
                    yield tool_kind(item["name"], item["input"], target, pattern), item.get("id")
            return
        text = row.get("display") or row.get("input")
    if isinstance(text, str) and re.match(rf"^/{target}(?:\s|$)", text, re.I):
        yield "command", None


def scan(path, args, pattern):
    excluded = set(args.exclude)
    if args.source == "opencode":
        records = parts(path, excluded, args.cutoff)
    else:
        records = json_lines(path, args.source)

    filename = str(path).replace(str(Path.home()), "~", 1)
    incomplete = 0
    for session, created, locator, row in records:
        try:
            if not valid_id(session) or ("part_id" in locator and not valid_id(locator["part_id"])):
                raise ValueError
            if session in excluded or timestamp(created) >= args.cutoff:
                continue
            for kind, call in matches(args.source, row, args.target, pattern):
                if not kind:
                    continue
                result = dict(locator, session_id=session, kind=kind, source=args.source, file=filename)
                if valid_id(call):
                    result["call_id"] = call
                print(json.dumps(result))
        except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
            # Never include a parser error or input fragment in the diagnostic.
            incomplete += 1
    return incomplete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("claude", "codex", "opencode"))
    parser.add_argument("target")
    parser.add_argument("--cutoff", required=True, type=timestamp)
    parser.add_argument("--exclude", required=True, action="append", help="audit session ID, repeat for lineage")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.target) or not all(map(valid_id, args.exclude)):
        parser.error("expected a lowercase skill name and nonempty session IDs")
    pattern = re.compile(rf"(?<![\w.-]){args.target}/SKILL\.md(?![\w.-])", re.I)
    incomplete = 0
    for path in args.files:
        try:
            incomplete += scan(path, args, pattern)
        except (OSError, sqlite3.Error):
            incomplete += 1
    if incomplete:
        print(f"Incomplete scan: {incomplete} unreadable files or records", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
