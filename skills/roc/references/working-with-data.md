# Working with data

## Parse text at the boundary

```roc
parse_codes : Str -> Try(List(U16), [BadNumStr])
parse_codes = |text| text.split_on(",").map(Str.trim).map_try(U16.from_str)

expect parse_codes("80, 443") == Ok([80, 443])
expect parse_codes("80,") == Err(BadNumStr)
```

`map_try` stops on the first `Err` and otherwise collects the unwrapped values. Ordinary `map` with the same parser produces a list of individual results. Here a trailing comma leaves an empty field, which deliberately fails parsing. For line-oriented input, decide whether empty lines or whitespace carry meaning before trimming or dropping them.

Number literals take their type from context and default to `Dec` (fixed-point decimal) when unconstrained. Specify an integer type with an annotation or a suffix such as `443.U16`. `U16.from_str` checks both syntax and range. Ordinary integer overflow crashes. Convert a number to text with `.to_str()`, including inside `"${n.to_str()}"`.

Compose fallible operations with `?` inside the function that should return the error. Its signature accounts for failure from either step.

```roc
next_id : Str -> Try(U16, [BadNumStr, Overflow])
next_id = |text| {
	n = U16.from_str(text)?
	n.plus_try(1)
}

expect next_id("41") == Ok(42)
expect next_id("-1") == Err(BadNumStr)
expect next_id("65535") == Err(Overflow)
```

A `Str` contains valid UTF-8. Use `.is_empty()` for emptiness and `.count_utf8_bytes()` for byte length. `Str.len` returns an explanatory tag. `'a'` is a numeric Unicode scalar literal, while `"a"` is a string. For byte parsing, `.to_utf8()` yields `List(U8)` and `Str.from_utf8(bytes)` validates on the way back. For a multiline literal, prefix each source line with `\\`. Use a grapheme-aware library when a count must reflect user-perceived characters. [Strings](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/strings.md)

## Collect and look up values

| Operation | Roc 0.1.0 behavior |
| --- | --- |
| `xs.get(i)` | Takes a zero-based `U64`, returns `Ok(item)` or `Err(OutOfBounds)`. |
| `xs.first()`, `xs.last()` | Return `Err(ListWasEmpty)` for an empty list. |
| `xs.keep_if(pred).map(f)` | Filters and transforms a homogeneous list in order. |
| `xs.sort_by(\|row\| row.name)` | Sorts by a projected key. `sort_with` takes a comparator returning `Before`, `Same`, or `After`. |
| `xs.fold(seed, step)` | Calls `step(state, item)` and returns the final state, or the seed for an empty list. |
| `Set.from_list(xs)` | Deduplicates elements. Use `.contains(x)` for membership. |

Dictionary operations return new values. Thread the returned dictionary through the fold. An `update` callback receives `Ok(old_value)` or `Err(Missing)`. Return `Ok(new_value)` to store, or `Err(Missing)` to remove the key.

```roc
tally : List(Str) -> Dict(Str, U64)
tally = |words| words.fold(Dict.empty(), |counts, word|
	counts.update(word, |old| Ok((old ?? 0) + 1)))

expect tally(["red", "blue", "red"]).get("red") == Ok(2)
expect tally([]).get("red") == Err(KeyNotFound)
```

This value-passing style also applies to `List.append` and `Set.insert`. Roc can reuse storage when a collection has a unique reference. If output order matters, choose an explicit ordering for keys before rendering them.

## Iterate with a stopping condition

```roc
prefix_before : List(I64), I64 -> I64
prefix_before = |values, stop| {
	var $total = 0
	for n in values {
		if n == stop {
			break
		}
		$total = $total + n
	}
	$total
}

expect prefix_before([3, -1, 0, 8], 0) == 2
```

`var` introduces a reassignable local with a `$` prefix. This function is still pure. A nested lambda captures a variable's value at definition time and cannot reassign it. Use a loop in the declaring function or carry the state as a fold argument.

For a range, `low..<high` excludes the upper end and `low..=high` includes it. Iterate directly with `for n in low..<high { … }`. Use `.iter()` for a lazy transformation chain and `.collect()` when a collection is needed. A `while condition { … }` loop can also use `break`.

```roc
expect (1..<5).iter().map(|n| n * 2).collect() == [2, 4, 6, 8]
```

## Decode JSON to a known type

Give `Json.parse` a result type so the compiler knows the expected fields and numeric widths. The builtin parser works on structural records and lists without a package dependency.

```roc
Manifest : { name : Str, ports : List(U16) }

parse_manifest : Str -> Try(Manifest, [InvalidJson(Str)])
parse_manifest = |text| Json.parse(text)

expect parse_manifest("{\"ports\":[80],\"name\":\"web\"}") == Ok({ name: "web", ports: [80] })
expect parse_manifest("{\"ports\":false}").is_err()
expect parse_manifest(Json.to_str({ name: "web", ports: [443.U16] })) == Ok({ name: "web", ports: [443] })
```

Use `Json.to_str(value)` for an encodable value. A nominal type can opt into derived parsing and encoding with `parser_for : _` and `encoder_for : _` in its associated-items block. If construction enforces an invariant, parse the representation and pass it through the validating constructor. [Parsing and encoding](https://github.com/roc-lang/roc/blob/0.1.0/docs/langref/parsers.md)
