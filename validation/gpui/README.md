# GPUI recipe validation

Run from the repository root with Python 3 and Cargo. The default validates the
published `gpui = "=0.3.0"` crate offline. On the first run, allow Cargo to
fetch the dependencies.

```sh
python3 validation/gpui/check.py --online
python3 validation/gpui/check.py
```

To check the release source, pass a clean [standalone GPUI checkout](https://github.com/zed-industries/gpui/tree/v0.3.0).

```sh
python3 validation/gpui/check.py --gpui-checkout /path/to/gpui
```

This mode checks HEAD against `v0.3.0` (`531fd5df2f7fb9c6f8406f885c5254dfa5755ba9`),
rejects tracked changes, and copies the upstream lockfile into the temporary
consumer. Both modes extract the same Rust fences from the skill references.
The harness was exercised on macOS with Rust 1.100.1.
Build outputs go to the ignored `validation/gpui/target` directory; use
`--target-dir /path/to/target` to reuse another cache. Generated source and the
consumer manifest are removed after the run, including on failure.

Coverage:

- Entity creation, updates, and reads without a window.
- Self-subscription and a second entity receiving a data source's events.
- Conversion of a UTF-8 search match after an emoji to a UTF-16 replacement.
- Light and dark theme contrast, including pressed buttons and tinted error
  backgrounds. The button and focus ring compile against the same theme module.
  Keyboard interaction and visual focus treatment need a visible app.
- Awaited and detached tasks updating their owner.
- Timers remaining pending until the test clock reaches the deadline.
- Deferred selection updates occurring after the current borrow ends.
- A complete text element's layout, prepaint, and paint phases, with ASCII and
  multibyte text and matching text/hitbox geometry.

The `gpui-check` comments identify the exact fences compiled; there are no
separate copies of those recipes. Add a marked block to `RECIPES` in `check.py`
when expanding coverage. Missing or duplicate markers fail validation.

This harness does not validate every GPUI reference, rendering pixels, native
window movement, or platform controls. An earlier audit on Zed revision
`4c7244790a075e862eeb4e5ccc12d6c8f5da6f7e` also covered actions, themes,
globals, model/view notifications, and modal keyboard navigation in temporary
fixtures. Follow the
[native checklist](../../skills/gpui/references/window.md#platform-differences-and-native-verification)
in a visible consumer app for titlebar changes. The window reference records the
separate native probe's passing checks and remaining verification gaps.
