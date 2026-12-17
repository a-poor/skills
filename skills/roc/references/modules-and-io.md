# Modules and platform I/O

## Organize a program

- **Local type module.** Put `Port :: …` or `Port := …` in `Port.roc`. Public methods, constants, and nested types go inside its `.{ … }` block. Other top-level definitions in the file are private. For a namespace of functions with no instances, use a void type such as `TextUtil :: [].{ … }`. [Complete Port module and caller](types-and-patterns.md)
- **Imports.** `import Port` finds a sibling file. `import Net/Port as Port` finds a file in a subdirectory. `import Port exposing [from_str]` brings an associated function into scope directly. In `import net.Port`, lowercase `net` is a package shorthand from the root header. After a type name, a dot selects a nested item.
- **Package.** To share the Port module, put `package [Port] { roc: "0.1.0" }` in `pkg/main.roc` alongside `pkg/Port.roc`. A sibling app directory can use `app [main!] { net: "../pkg/main.roc", roc: "0.1.0" }` and `import net.Port`. That app still uses the Echo platform. A dependency can also be a published, content-hashed bundle URL. Use the exact URL supplied by the publisher. `roc deps main.roc` shows the resolved dependency tree.
- **Compile-time input.** `import "sample.txt" as sample : Str` embeds a source-relative file. A pure top-level value derived from it can be computed during compilation. For files chosen by the running user, pass a path to the platform.

## Use the platform's entry point

An app's platform supplies its I/O and specifies the entry point in its `requires` clause. Start from the project's header. `cli` in the example below is a local name for **basic-cli 0.29.0**. Another project may call the same dependency `pf`. The optional `roc` entry records the compiler version and produces a warning on mismatch.

Save this as `main.roc` and run `roc main.roc sample.txt` with an existing UTF-8 file. It prints the byte count. A read failure exits with status 1 and the wrong number of arguments exits with status 2.

```roc
app [main!] {
	cli: platform "https://github.com/roc-lang/basic-cli/releases/download/0.29.0/9WyaGWRAjfxQYBS6Q1BkXR3F1mauDvLUzQDaQmLVAWWC.tar.zst",
	roc: "0.1.0",
}

import cli.Path
import cli.Stderr
import cli.Stdout

main! = |args| match args {
	[arg] => {
		path = Path.from_os_str(arg)
		match path.read_utf8!() {
			Ok(text) => Stdout.line!(text.count_utf8_bytes().to_str())
			Err(_) => {
				Stderr.line!("Cannot read ${path.display()} as UTF-8")?
				Err(Exit(1))
			}
		}
	}
	_ => {
		Stderr.line!("Usage: byte-count FILE")?
		Err(Exit(2))
	}
}
```

Here `args` is a `List(OsStr)` containing just the program arguments. `Path.from_os_str` preserves the OS path, and `.display()` supplies text for messages. The built-in Echo platform supplies `List(Str)`. [basic-cli 0.29.0 source](https://github.com/roc-lang/basic-cli/tree/0.29.0)

`Stdout.line!` and `Stderr.line!` return a `Try`. The success branch returns that value directly. The error branches use `?` to propagate a failed diagnostic write before returning the intended exit status. For repeated effects, use a `for` loop or an effect-aware helper such as `List.map_try!` for a fallible effectful callback. Keep parsing and transformation in pure functions so top-level `expect`s can exercise them with ordinary values.

When checking a library module that needs the root's dependency shorthands, use `roc check --main=main.roc Module.roc` or check the root. For platform API details, inspect the definitions at the pinned version or generate docs from its source with `roc docs --output=DIR path/to/platform/main.roc`. [Module reference](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/modules.md) · [Packages](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/packages.md)
