---
name: gpui
description: >-
  Build, debug, and review Rust applications using GPUI. Use for GPUI actions and
  keybindings, async work, contexts and entities, events and focus, custom elements,
  layout and styling, lists, overlays, text and assets, components, window chrome,
  testing, or development tooling for inspecting a running GPUI app. Verify APIs
  against the project's resolved GPUI version.
---

## Project setup

GPUI lives in [zed-industries/gpui](https://github.com/zed-industries/gpui).
For a new desktop app, use the published crates together. A UI library can
depend on `gpui` alone when the caller creates the application.

```toml
[dependencies]
gpui = "0.3"
gpui_platform = { version = "0.3", features = ["font-kit", "wayland", "x11"] }
```

Start the app with `gpui_platform::application()`. On macOS, `font-kit` draws
text glyphs. On Linux, enable the display backends you support. Windows uses
its native backend without extra features. In 0.3, `App::open_window` returns
a task. Await it to obtain the window handle, or use `.detach_and_log_err(cx)`
at startup. See the [startup example](references/context.md#desktop-application-startup)
and [platform prerequisites](https://github.com/zed-industries/gpui/blob/v0.3.0/docs/src/installation.md).

When migrating a Zed git dependency, switch both crates to the same source
and remove the old `async-task` patch if it was present solely for GPUI.
For an unreleased API, pin both dependencies to the same `rev` from
`https://github.com/zed-industries/gpui.git`. If Cargo reports incompatible
`App` or `Entity` types, use `cargo tree -d` to find a dependency still
bringing in a second copy of GPUI.

## Navigation

Load the relevant reference file based on the task:

| Topic | File | When to load |
|-------|------|--------------|
| Actions & keybindings | [action.md](references/action.md) | `actions!`, `bind_keys`, `on_action`, `key_context` |
| Async, background tasks & tokio | [async.md](references/async.md) | `cx.spawn`, `background_spawn`, `Task`, debounce, tokio interop |
| Context management | [context.md](references/context.md) | `App`, `Window`, `Context<T>`, `AsyncApp` |
| Custom elements (low-level) | [element.md](references/element.md) | `Element` trait, `request_layout`, `prepaint`, `paint` |
| Entity state | [entity.md](references/entity.md) | `Entity<T>`, `WeakEntity`, state management |
| Events & subscriptions | [event.md](references/event.md) | `cx.emit`, `cx.subscribe`, `cx.observe`, `EventEmitter` |
| Focus & keyboard nav | [focus-handle.md](references/focus-handle.md) | `FocusHandle`, `track_focus`, `tab_index`, focus-on-render |
| Global state | [global.md](references/global.md) | `Global` trait, `cx.set_global`, app-wide config |
| Layout & styling | [layout-style.md](references/layout-style.md) | `div()`, flexbox, `min_w_0`, truncation, hover/groups, overflow |
| Scrolling & lists | [list-scroll.md](references/list-scroll.md) | `ScrollHandle`, `uniform_list`, stick-to-bottom, virtualization |
| Overlays | [overlay.md](references/overlay.md) | `deferred`, `anchored`, modals, menus, tooltips, stacking |
| Text, fonts, SVG & assets | [text-styling.md](references/text-styling.md) | `StyledText`, highlights, `add_fonts`, `svg()`, `AssetSource` |
| Components | [component.md](references/component.md) | `RenderOnce` vs `Render`, handler props, borrow idioms |
| Window chrome | [window.md](references/window.md) | `TitlebarOptions`, `WindowControlArea`, appearance/dark mode |
| ElementId | [element-id.md](references/element-id.md) | `ElementId`, `.id()`, uniqueness rules, stateful elements |
| Testing | [test.md](references/test.md) | `#[gpui::test]`, `TestAppContext`, `VisualTestContext` |
| Running-app inspection | [dev-mcp.md](references/dev-mcp.md) | Optional development MCP, input automation, screenshots, frame synchronization, native verification |

## Ground truth

Use the version and source in the consumer's `Cargo.lock`. For crates.io, read
the matching [API docs](https://docs.rs/gpui/0.3.0/gpui/). For git, path, or
legacy Zed dependencies, `cargo metadata --format-version 1` gives the
resolved `gpui` package's `manifest_path`. Inspect its adjacent `src/` for
signatures. The standalone repository also has [runnable examples](https://github.com/zed-industries/gpui/tree/v0.3.0/crates/gpui/examples).

### Focused verification coverage

The skills repository's `validation/gpui/check.py` extracts and runs the marked
entity, event, async task, timer, deferred-update, and custom text-element recipes
against GPUI 0.3.0. It also tests search range conversion and theme contrast and
compiles the button and focus ring from the companion skills. The desktop startup
example and action bindings were also compile-checked on macOS. Use a visible
app for native interaction checks.

## Extended References

For deep-dive topics, additional reference files are available:

**Element trait:**
- [element-api.md](references/element-api.md) — complete API, hitbox system, event handling
- [element-patterns.md](references/element-patterns.md) — text, interactive, container, composite patterns
- [element-examples.md](references/element-examples.md) — complete text element and draw test; selection and child-management design notes
- [element-best-practices.md](references/element-best-practices.md) — performance, state, common pitfalls
- [element-advanced.md](references/element-advanced.md) — masonry/circular layouts, async updates, virtual lists

**Entity management:**
- [entity-api.md](references/entity-api.md) — complete Entity API, methods, lifecycle
- [entity-patterns.md](references/entity-patterns.md) — model-view, cross-entity communication, observer
- [entity-best-practices.md](references/entity-best-practices.md) — memory, performance, lifecycle, re-entrancy

**Testing:**
- [test-examples.md](references/test-examples.md) — testing examples and patterns
- [test-reference.md](references/test-reference.md) — complete testing API reference
