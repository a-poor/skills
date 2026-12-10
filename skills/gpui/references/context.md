# Context Management

**Contents:** [Overview](#overview) · [Quick Start](#quick-start) · [Common Operations](#common-operations) · [Context Hierarchy](#context-hierarchy) · [cx.listener](#cxlistener--binding-callbacks-to-self) · [subscribe_in](#subscribe_in--subscribe-with-window-access) · [observe_window_activation](#observe_window_activation) · [observe_global](#observe_global) · [defer / defer_in](#defer-and-defer_in) · [Naming Convention](#context-naming-convention)

## Overview

GPUI uses different context types for different scenarios:

**Context Types:**
- **`App`**: Global app state, entity creation
- **`Window`**: Window-specific operations, painting, layout
- **`Context<T>`**: Entity-specific context for component `T`
- **`AsyncApp`**: Async context for foreground tasks
- **`AsyncWindowContext`**: Async context with window access

## Quick Start

### Context<T> - Component Context

```rust
impl MyComponent {
    fn update_state(&mut self, cx: &mut Context<Self>) {
        self.value = 42;
        cx.notify(); // Trigger re-render

        // Spawn async task
        cx.spawn(async move |_this, _cx| {
            // Async work
        }).detach();

        // Get current entity
        let entity = cx.entity();
    }
}
```

### Desktop application startup

```rust
use gpui::{AppContext, Context, IntoElement, QuitMode, Render, TaskExt, Window};

struct Greeting;

impl Render for Greeting {
    fn render(&mut self, _: &mut Window, _: &mut Context<Self>) -> impl IntoElement {
        "Hello, GPUI!"
    }
}

fn main() {
    let app = gpui_platform::application().with_quit_mode(QuitMode::LastWindowClosed);
    app.run(|cx| {
        cx.open_window(Default::default(), |_, cx| cx.new(|_| Greeting))
            .detach_and_log_err(cx);
        cx.activate(true);
    });
}
```

### Window - Window Context

```rust
impl Render for MyView {
    fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        // Window operations
        let is_active = window.is_window_active();
        let bounds = window.bounds();

        div().child("Content")
    }
}
```

### AsyncApp - Async Context

Here the spawning `cx` is `&mut App`, and `entity` is an owned `Entity` moved
into the task. From `Context<Self>`, use the two-argument entity form below.

```rust
cx.spawn(async move |cx: &mut AsyncApp| {
    let data = fetch_data().await;

    entity.update(cx, |state, inner_cx| {
        state.data = data;
        inner_cx.notify();
    }); // Strong Entity::update returns the closure result at the checked revision.
}).detach();
```

## Common Operations

### Entity Operations

```rust
// Create entity
let entity = cx.new(|cx| MyState::default());

// Update entity
entity.update(cx, |state, cx| {
    state.value = 42;
    cx.notify();
});

// Read entity
let value = entity.read(cx).value;
```

### Notifications and Events

```rust
// Trigger re-render
cx.notify();

// Emit event
cx.emit(MyEvent::Updated);

// Observe entity
cx.observe(&entity, |this, observed, cx| {
    // React to changes
}).detach();

// Subscribe to events
cx.subscribe(&entity, |this, source, event, cx| {
    // Handle event
}).detach();
```

### Window Operations

```rust
// Window state
let active = window.is_window_active();
let bounds = window.bounds();
let scale = window.scale_factor();

// Close window
window.remove_window();
```

### Async Operations

```rust
// From Context<Self>: weak entity handle plus async app context
cx.spawn(async move |this, cx| {
    let _ = this.update(cx, |state, cx| cx.notify());
}).detach();

// Spawn background task
cx.background_spawn(async move {
    // Heavy computation
}).detach();
```

## Context Hierarchy

These are access contexts, not a nested ownership or inheritance tree:

| Context | Relationship |
|---|---|
| `App` | Owns application state and entity storage. |
| `Context<T>` | Gives access to the current entity and dereferences to `App`; some methods have entity-specific callback signatures. |
| `Window` | Passed alongside `App` or `Context<T>` for window operations. |
| `AsyncApp` | A handle used across awaits; access entities through `read_with`/`update`. |
| `AsyncWindowContext` | Also identifies a window; use `update_in` for window-aware entity updates. |

In particular, `App::spawn` takes an async closure with one argument (`cx`), while
`Context<T>::spawn` takes two (`this`, `cx`). Check the receiver's type.

## cx.listener — Binding Callbacks to Self

`cx.listener` creates a callback that borrows `&mut self` (the current entity). Use it for `on_click`, `on_action`, and other element event handlers:

```rust
impl Render for MyView {
    fn render(&mut self, _: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        div()
            .on_action(cx.listener(Self::on_save))
            .child(
                Button::new("btn")
                    .on_click(cx.listener(|this, _event, _window, cx| {
                        this.count += 1;
                        cx.notify();
                    }))
            )
    }
}

impl MyView {
    fn on_save(&mut self, _: &Save, _window: &mut Window, cx: &mut Context<Self>) {
        cx.notify();
    }
}
```

`cx.listener(Self::method)` is equivalent to creating a closure that calls `self.method(...)`.

## subscribe_in — Subscribe with Window Access

Use `subscribe_in` (instead of `subscribe`) when the callback needs `&mut Window`:

```rust
let _subscription = cx.subscribe_in(&input, window, |this, state, event, window, cx| {
    match event {
        InputEvent::Change => {
            let val = state.read(cx).value();
            this.on_input_change(val, window, cx);
        }
        _ => {}
    }
});
// Store _subscription in struct to keep it alive
```

`subscribe` vs `subscribe_in`:
- `subscribe(&entity, |this, source, event, cx|)` — no window access
- `subscribe_in(&entity, window, |this, source, event, window, cx|)` — has window access

## observe_window_activation

React when the window gains or loses focus:

```rust
let _sub = cx.observe_window_activation(window, |this, window, cx| {
    if window.is_window_active() {
        this.resume(cx);
    } else {
        this.pause(cx);
    }
});
```

## observe_global

React when a global value changes:

```rust
// From Context<Self>; store the subscription or detach it.
cx.observe_global::<Theme>(|_this, cx| {
    // Theme changed — react
    cx.notify();
}).detach();
```

## defer and defer_in

Schedule work after the current update completes:

```rust
// App::defer (also available through Context<T>): one &mut App argument
cx.defer(|cx| {
    // Runs after the current update; reacquire an entity through its handle if needed.
});

// defer_in: runs after update, with window access
cx.defer_in(window, |this, window, cx| {
    // Can access window here
    // CAUTION: never call entity.update(cx) on *this same entity* inside defer_in
    // — it re-enters the lock and panics. Use the &mut self reference directly.
    this.some_method(window, cx);
});
```

## Context Naming Convention

Always name contexts `cx` regardless of type:

```rust
fn new(window: &mut Window, cx: &mut App) {}             // cx = App
impl Render for View {
    fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) {}  // cx = Context<Self>
}
cx.spawn(async move |this, cx: &mut AsyncApp| {})         // cx = AsyncApp
```
