# Types and patterns

## Choose the data shape

Use a tuple like `(row, col)` for a positional pair (destructure it or use `.0` and `.1`), a record for named fields, and a tag union for alternatives with different payloads. Uppercase names denote types or tags. Lowercase names in a pattern bind values. In a type annotation, a lowercase name denotes a type variable. For example, `List(a), a -> a` takes a list and a fallback of its element type.

```roc
Job : { label : Str, state : [Queued, Running(U8), Done] }

advance : Job -> Job
advance = |job| {
	next = match job.state {
		Queued => Running(0)
		Running(n) if n < 99 => Running(n + 1)
		Running(_) | Done => Done
	}
	{ ..job, state: next }
}

expect advance({ label: "index", state: Running(99) }) == { label: "index", state: Done }
```

`Job : …` names the existing record shape. The first matching branch wins. All branches of a `match` or an `if … else` expression must produce compatible types. A guard narrows a pattern, and `|` joins alternatives that bind the same names. Name each domain case so that adding a state reveals which branches need updating. For lists, `[]` matches an empty list, `[only]` matches exactly one item, and `[head, .. as tail]` splits any nonempty list into its first item and the remaining list. Use `and`, `or`, and prefix `!` in Boolean expressions.

The spread in `{ ..job, state: next }` copies the other fields into the updated value. Use `{ label, state }` to construct a record from like-named bindings. For a single field use `{ label, }` or `{ label: label }`, since `{ label }` evaluates a block.

## Accept extra fields or a missing field

```roc
host_of : { host : Str, .. } -> Str
host_of = |{ host, .. }| host
expect host_of({ host: "local", port: 80 }) == "local"

caption : { label ?: Str } -> Str
caption = |row| row.?label ?? "untitled"
expect caption({}) == "untitled"
```

The `..` in the type and pattern allows callers to supply additional fields. Plain `{ host }` in a record **pattern** matches exactly one field. The optional field `label ?: Str` may be absent at runtime. Access with `.?label` to get `Ok(value)` or `Err(MissingField)`. Similarly, `[Known, ..]` as an input type accepts additional tags, which a match must handle.

## Give a type identity and methods

Use `Name := …` for a nominal type with a public representation. It can have associated functions and refer to itself recursively, e.g. `Tree := [Leaf(Str), Branch(List(Tree))]`. Use `Name :: …` to keep construction and unpacking inside the defining scope. In a **type module**, the nominal type's name must match the filename. Save this example as `Port.roc`.

```roc
Port :: U16.{
	from_str : Str -> Try(Port, [BadPort, ZeroPort])
	from_str = |text| {
		n = U16.from_str(text) ? |_| BadPort
		if n == 0 {
			Err(ZeroPort)
		} else {
			Ok(Port.(n))
		}
	}

	number : Port -> U16
	number = |Port.(n)| n
}
```

`Port.(n)` wraps the representation, and the same syntax in a parameter pattern unwraps it. The space around `?` in the constructor matters. Postfix `expr?` unwraps success or returns the original `Err` from the enclosing function. In `expr ? handler`, the handler produces the new error **payload**. Use `result.map_ok(f)` to transform the success value and `result.map_err(f)` to transform the error. Both preserve the other branch. Use `result ?? fallback` when a failure should yield a default value.

In a sibling `main.roc`, import the type and handle its public errors. The caller can use the constructor without repeating its validation.

```roc
import Port

describe : Str -> Str
describe = |text| match Port.from_str(text) {
	Ok(port) => port.number().to_str()
	Err(ZeroPort) => "zero is reserved"
	Err(BadPort) => "expected 1 to 65535"
}

expect describe("443") == "443"
expect describe("0") == "zero is reserved"
expect describe("65536") == "expected 1 to 65535"

main! = |args| {
	echo!(describe(args.first() ?? ""))
	Ok({})
}
```

## Read a generic signature

A method call dispatches on the receiver's type at compile time. To annotate a generic function that calls a method, state the required method in a `where` clause. Each call to a generic function can choose its own element type. An ordinary non-function binding has one inferred type across all its uses. Here the type must support conversion to `Str`.

```roc
join_labels : List(a) -> Str where [a.to_str : a -> Str]
join_labels = |items| Str.join_with(items.map(|item| item.to_str()), " / ")

expect join_labels([3.U16, 7]) == "3 / 7"
expect join_labels(["dev", "web"]) == "dev / web"
```

Operators also use associated functions. For example, `==` uses `is_eq`. A nominal type can ask for derived structural equality by putting `is_eq : _` in its associated-items block. For a custom dictionary key, provide both `is_eq` and `to_hash` consistent with that equality. A plain function value cannot be compared for equality. [Types](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/types.md) · [Static dispatch](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/static-dispatch.md)
