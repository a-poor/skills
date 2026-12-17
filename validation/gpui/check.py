#!/usr/bin/env python3
"""Compile and run selected Markdown recipes against the GPUI release."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


VERSION = "0.3.0"
REVISION = "531fd5df2f7fb9c6f8406f885c5254dfa5755ba9"  # v0.3.0
ROOT = Path(__file__).resolve().parents[2]
GPUI = ROOT / "skills/gpui/references"
EDITOR = ROOT / "skills/gpui-editor/references"
STYLE = ROOT / "skills/gpui-style/references"
RECIPES = {
    "entity_test": [(GPUI / "test-reference.md", "entity-test")],
    "event_test": [(GPUI / "test-reference.md", "event-test")],
    "async_test": [(GPUI / "test-reference.md", "async-test")],
    "timer_test": [(GPUI / "test-reference.md", "timer-test")],
    "deferred_test": [(GPUI / "test-reference.md", "deferred-test")],
    "data_subscription": [(GPUI / "entity-patterns.md", "data-subscription")],
    "search_range": [(EDITOR / "search.md", "search-range")],
    "theme": [
        (STYLE / "theme-module.md", "theme-module"),
        (STYLE / "authoring-themes.md", "theme-presets"),
        (STYLE / "theme-module.md", "theme-tests"),
    ],
    "button": [
        (STYLE / "component-recipes.md", "button-imports"),
        (STYLE / "component-recipes.md", "focus-ring"),
        (STYLE / "component-recipes.md", "button"),
    ],
    "simple_text": [
        (GPUI / "element-examples.md", "simple-text"),
        (GPUI / "element-examples.md", "simple-text-test"),
    ],
}


def revision(path):
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        capture_output=True, text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def extract(filename, name):
    document = filename.read_text()
    marker = f"<!-- gpui-check: {name} -->"
    if document.count(marker) != 1:
        raise ValueError(f"{filename}: expected exactly one {marker}")
    match = re.match(r"\s*```rust\n(.*?)\n```(?:\n|$)", document.split(marker)[1], re.S)
    if not match:
        raise ValueError(f"{filename}: {name} must precede a complete Rust fence")
    return match.group(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpui-checkout", type=Path, help="use a standalone checkout at the release tag")
    parser.add_argument("--target-dir", type=Path, default=ROOT / "validation/gpui/target")
    parser.add_argument("--online", action="store_true", help="allow Cargo to download missing dependencies")
    args = parser.parse_args()

    checkout = args.gpui_checkout
    dependency = f'version = "={VERSION}"'
    if checkout is not None:
        checkout = checkout.resolve()
        if revision(checkout) != REVISION or not (checkout / "crates/gpui/Cargo.toml").is_file():
            parser.error(f"--gpui-checkout must point to the GPUI repository root at {REVISION}")
        if subprocess.run(["git", "-C", str(checkout), "diff", "--quiet", "HEAD"]).returncode:
            parser.error("the GPUI checkout has tracked modifications; use a clean checkout")
        dependency = "path = " + json.dumps(str(checkout / "crates/gpui"))

    modules = []
    for name, blocks in RECIPES.items():
        source = "\n\n".join(extract(*block) for block in blocks)
        # The fixture uses only a subset of the shared styling API.
        attrs = "#[allow(dead_code, unused_imports)]\n" if name in {"theme", "button"} else ""
        modules.append(f"{attrs}mod {name} {{\n{source}\n}}")

    with tempfile.TemporaryDirectory(prefix="skills-gpui-check-") as directory:
        fixture = Path(directory)
        (fixture / "src").mkdir()
        (fixture / "src/lib.rs").write_text("\n\n".join(modules) + "\n")
        if checkout is not None:
            shutil.copyfile(checkout / "Cargo.lock", fixture / "Cargo.lock")
        manifest = '''[package]
name = "skills-gpui-validation"
version = "0.1.0"
edition = "2024"

[dependencies]
serde = { version = "1", features = ["derive"], optional = true }
gpui = { GPUI_SOURCE, default-features = false, features = ["test-support"] }

[profile.dev]
debug = 0
'''.replace("GPUI_SOURCE", dependency)
        (fixture / "Cargo.toml").write_text(manifest)
        command = [
            "cargo", "test", "--quiet", "--lib", "--manifest-path", str(fixture / "Cargo.toml"),
            "--target-dir", str(args.target_dir.resolve()),
        ]
        if not args.online:
            command.append("--offline")
        print(f"Checking {len(RECIPES)} Markdown recipes against GPUI {VERSION} ({checkout or 'crates.io'})", flush=True)
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
