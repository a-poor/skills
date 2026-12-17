# skills

[![skills.sh](https://skills.sh/b/a-poor/skills)](https://skills.sh/a-poor/skills)

A central place for me to store some reusable skills.

- [gpui](./skills/gpui/SKILL.md) — Build Rust apps with [GPUI](https://github.com/zed-industries/gpui)
- [gpui-editor](./skills/gpui-editor/SKILL.md): Skill for adding editor components to a [GPUI](https://gpui.rs/) app
- [gpui-style](./skills/gpui-style/SKILL.md): Skill for styling [GPUI](https://gpui.rs/) apps
- [automerge-rust](./skills/automerge-rust/SKILL.md): Skill for working with [Automerge](https://github.com/automerge/automerge) in Rust
- [roc](./skills/roc/SKILL.md) — Write and test Roc 0.1.0 programs, from pure functions to platform I/O
- [ratatui](./skills/ratatui/SKILL.md): Skill for working building TUIs in Rust with [Ratatui](https://github.com/ratatui/ratatui)
- [tanstack-start-stack](./skills/tanstack-start-stack/SKILL.md): Build React apps with TanStack Start, shadcn/ui, URL-driven queries and tables, and Drizzle on D1
- [smart-brevity](./skills/smart-brevity/SKILL.md): Skill for writing like Axios
- [improve-skill](./skills/improve-skill/SKILL.md): Skill for auditing how agent skills are used across local Claude Code, Codex, and OpenCode histories

## Validation

Run `ruby tools/check-skills.rb` for skill frontmatter, balanced fences, and local
file links, then `git diff --check` for whitespace. Link fragments and API
correctness require separate review. The [GPUI recipe harness](validation/gpui/README.md)
compiles and runs selected examples directly from the Markdown against the
published GPUI release or its matching source checkout.

Run `python3 validation/test_history_candidates.py` to check history discovery
against synthetic Claude Code, Codex, and OpenCode records. The tests use
temporary files and a local SQLite fixture.
