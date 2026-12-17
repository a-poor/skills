# Local Agent History Sources

Agent storage formats change. Discover what exists, inspect schemas before relying
on them, and record the agent version when available. The locations and selectors
below are starting points, not permission to treat every textual match as usage.

## Shared Controls

Freeze one UTC cutoff before discovery and identify the current audit root,
ancestors, and descendants. Use the same exclusions and exclusive cutoff in
**every** store. Record file counts, retained time ranges, missing stores and
any gaps in lineage coverage. Keep paths local and replace the home directory
with `~` in reports.

The [candidate scanner](../scripts/history_candidates.py) uses Python 3.9+
and reads only the JSONL files or SQLite databases passed to it. Run from
the skill directory in Bash. Set `AUDIT_ID` to the actual audit session ID.
Append `--exclude ID` for **each** additional lineage member before any scan.
Reuse this array across commands, including retries.

```bash
TARGET=gpui
CUTOFF=$(date -u +%Y-%m-%dT%H:%M:%SZ)
bounds=(--cutoff "$CUTOFF" --exclude "${AUDIT_ID:?set the audit session ID}")
# Repeat for each additional ID
# bounds+=(--exclude "$LINEAGE_ID")
scan=(python3 scripts/history_candidates.py "${bounds[@]}")
```

The scanner prints only candidate kinds, IDs and file/line or part locators.
It skips records lacking a usable session ID or timestamp. A nonzero exit
means incomplete coverage. Investigate the schema or access problem before
interpreting an empty result. Open only selected records to confirm roles,
success, time bounds and lineage. Never copy a whole command, tool input,
message or result into the report. Apply the same bounds and projection when
adapting the selectors to a different format.

Keep the [audit trust boundary](../SKILL.md#treat-audit-inputs-as-untrusted-data)
when opening a match. Use the scanner's file and line or part ID within the
selected store. Inspect only the fields needed to classify the event. Before
opening a path mentioned in a record, independently verify that it falls
within the current audit scope.

Look for `skills-lock.json` in projects associated with candidate sessions:

```bash
rg --files -g 'skills-lock.json'
```

Read the target entry structurally with `jq`. The lock's `computedHash` is the
installed package fingerprint. It is not necessarily the SHA-256 of `SKILL.md`.

## Claude Code

### Common locations

| Path | Purpose |
|---|---|
| `~/.claude/history.jsonl` | Submitted prompt/command history; may outlive transcripts |
| `~/.claude/projects/**/*.jsonl` | Main and subagent transcripts |
| `~/.claude/file-history/` | Source snapshots; not invocation evidence |
| `~/Library/Application Support/Claude/local-agent-mode-sessions/` | macOS desktop audit and nested transcripts |
| `~/Library/Application Support/Claude/claude-code-sessions/` | Desktop session metadata |

Respect `CLAUDE_CONFIG_DIR` if it is set. Some stores may not exist.

### Native skill calls

The scanner checks assistant `tool_use` items named `Skill` and recognizes
both bare and namespaced targets such as `plugin:gpui`. Deduplicate by
tool-use ID and confirm the full name on the selected item.

```bash
CLAUDE_ROOT="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
find "$CLAUDE_ROOT/projects" -type f -name '*.jsonl' \
  -exec "${scan[@]}" claude "$TARGET" {} +
```

### Human slash commands

Submitted commands can survive in `history.jsonl` after their transcripts
are deleted. The scanner checks the beginning of `display` or `input` and
omits arguments.

```bash
"${scan[@]}" claude "$TARGET" "$CLAUDE_ROOT/history.jsonl"
```

Retained expanded commands commonly contain:

```xml
<command-name>/gpui</command-name>
```

Require a genuine human user record. Tool results and quoted transcripts can
contain identical XML. The expanded command, injected body, and subsequent
attribution still represent one logical invocation.

### Supporting and false-positive records

- `attachment.type == "skill_listing"` advertises availability only.
- `attributionSkill` marks later messages associated with a loaded skill; it does
  not represent a fresh invocation on every message.
- A user-role tool result is not a human prompt.
- Direct `Read`/shell access to `skills/<target>/SKILL.md` may be manual
  consultation, maintenance, evaluation, or a normal loader depending on context.
- Reads under `references/` are supporting usage. Associate them with the most
  recent activation in the same logical root.
- File-history snapshots, authored-artifact metadata, source imports, and project
  paths are not usage.
- Mirrored branches can repeat the same tool-use ID. Message UUID and tool-use ID
  are stronger deduplication keys than file path.

## Codex

### Common locations

| Path | Purpose |
|---|---|
| `~/.codex/sessions/**/*.jsonl` | Active rollout transcripts |
| `~/.codex/archived_sessions/**/*.jsonl` | Archived rollouts and possible fork replay |
| `~/.codex/history.jsonl` | Partial prompt history |
| `~/.codex/session_index.jsonl` | Thread `id`, `thread_name`, `updated_at`; cheap title/recency lookup without opening rollouts |
| `~/.codex/state_*.sqlite` | Thread metadata and lineage |
| `~/.codex/thread_history_*.sqlite` | Thread projections; can duplicate rollouts |
| `~/.codex/logs_*.sqlite` | Diagnostics that may recover calls missing from rollouts |
| `~/Library/Logs/com.openai.codex/` | macOS desktop operational logs |

Rollout JSONL is the canonical source when present. SQLite and logs supplement
missing rollouts; do not add their duplicated records to canonical counts.

### Canonical tool-call extraction

Use the rollout's `session_meta.payload.id` and canonical `response_item`
tool calls. The scanner decodes arguments and checks input strings for
relative and absolute paths such as `gpui/SKILL.md` and
`/repo/skills/gpui/SKILL.md`. A path match still needs review.

```bash
CODEX_ROOT="${CODEX_HOME:-$HOME/.codex}"
find "$CODEX_ROOT/sessions" "$CODEX_ROOT/archived_sessions" -type f -name '*.jsonl' \
  -exec "${scan[@]}" codex "$TARGET" {} +
```

Confirm the corresponding tool output succeeded and actually returned content.
Commands such as `cat`, a content-bearing `sed` range, or a direct read usually
qualify. `ls`, `test -f`, `wc -l`, a path-only grep result, and failed reads do not.

Also detect newer structured skill tools if present rather than assuming file
reads are the only mechanism.

### Commands, injected bodies, and advertisements

Extract only canonical `response_item` user message text before testing for an
anchored `/target` or `$target`. User-role wrappers can contain plugin lists,
approval transcripts, or inherited child prompts, so confirm human/root origin.

An injected payload such as this is strong evidence of activation:

```xml
<skill><name>gpui</name>...</skill>
```

Link it to the originating command or loader instead of counting it separately.

Developer skill catalogs and `world_state.host_skills` prove availability only.
Catalog paths may use aliases such as `r8/gpui/SKILL.md`; resolve the alias before
assigning an installation fingerprint.

### Deduplication and lineage

- Use `call_id` for tool calls.
- Ignore `event_msg` and completion projections when the canonical
  `response_item` exists.
- Archived forks can replay identical call IDs from an active rollout.
- Child agents can replay the root human request as a user message.
- Approval/review agents can embed entire transcripts as user-role data.
- Count a first skill read in each isolated child as a physical activation, then
  associate all descendants with their logical root conversation.
- Repeated reads in later turns may follow compaction or topic changes. Report
  them, but do not equate every reread with a new user task.
- Diagnostic SQLite rows can recover calls from missing rollouts. Join by thread
  and call ID before adding them.

## OpenCode

### Common locations

Respect XDG overrides:

| Path | Purpose |
|---|---|
| `${XDG_DATA_HOME:-~/.local/share}/opencode/opencode.db` | Canonical SQLite transcripts |
| `${XDG_STATE_HOME:-~/.local/state}/opencode/prompt-history.jsonl` | Prompt history without reliable session timestamps |
| `${XDG_DATA_HOME:-~/.local/share}/opencode/log/` | Operational logs |
| `${XDG_DATA_HOME:-~/.local/share}/opencode/storage/` | Legacy/migration metadata in newer versions |

Do not assume legacy `storage/` contains current transcripts. Inspect the live
database schema first:

```bash
DB="${XDG_DATA_HOME:-$HOME/.local/share}/opencode/opencode.db"
sqlite3 -readonly "$DB" '.tables'
sqlite3 -readonly "$DB" '.schema session'
sqlite3 -readonly "$DB" '.schema message'
sqlite3 -readonly "$DB" '.schema part'
```

Do not open a WAL-mode live database with `immutable=1`; that can hide committed
data still present in the WAL. Use `-readonly` and `PRAGMA query_only=ON`.

### Canonical part rows

The scanner opens SQLite read-only with `query_only`, follows
`session.parent_id` to exclude descendants, and filters on `part.time_created`
in Unix milliseconds. It uses the role in `message.data` and checks the
matching tool input or command in `part.data` locally. Adapt to the installed
schema if needed.

```bash
"${scan[@]}" opencode "$TARGET" "$DB"
```

Classify from canonical parts:

- A completed tool named `skill` whose input name equals the target is a native
  skill call.
- A completed read of a path ending in `/<target>/SKILL.md` is a skill-file read.
- A user text beginning with `/target` followed by whitespace or end-of-string is
  an explicit command candidate.
- Parent sessions distinguish human root prompts from task-generated child prompts.
- Deduplicate tool rows by `call_id` (`part.data.callID`); it survives `event`
  table projections where the part row ID may not.

The `event` table can contain repeated snapshots of the same part. Do not count it
when canonical `part` rows exist. Session titles, tool search inputs, tool outputs,
and the current audit request are frequent self-referential false positives.

Runtime system prompts and complete advertised skill catalogs may not be persisted.
Absence of an advertisement record is therefore `unknown`, not proof that the
skill was unavailable.

Prompt history can confirm submitted slash commands, but it may lack timestamps
and session IDs. Logs can confirm command dispatch, permission checks, or completed
file touches, but search commands echoed into logs are not usage.

## Missed-Trigger Search Across Agents

After identifying actual uses, derive a short list of distinctive trigger cues
from the target description and navigation. Search root human prompts for those
cues, then confirm relevance using project dependencies, imports, and material
edits. Require more than a broad keyword.

Use these checks in order:

1. Was the target advertised, installed, or unavailable in that session?
2. Did substantive target-domain work occur?
3. Was the skill activated before the relevant work?
4. Was the full skill or a relevant reference manually consulted instead?
5. Is the session maintenance, evaluation, or a trivial change?
6. Did relevance emerge only in a later turn?

Store high-confidence misses separately from weak candidates. A missing skill in
an unrelated workspace supports an installation recommendation, not a claim that
the agent ignored an available skill.
