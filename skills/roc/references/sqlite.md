# Store and query rows with SQLite

Save this as `notes.roc` and run it in a scratch directory. It creates `notes.db` in the working directory, inserts the supplied titles as one transaction, and prints the stored rows as JSON. Calling it with no arguments lists the rows.

```roc
app [main!] {
	cli: platform "https://github.com/roc-lang/basic-cli/releases/download/0.29.0/9WyaGWRAjfxQYBS6Q1BkXR3F1mauDvLUzQDaQmLVAWWC.tar.zst",
	roc: "0.1.0",
}

import cli.Sqlite
import cli.Sqlite.Decoder
import cli.Stdout

main! = |args| {
	db = Sqlite.open!("notes.db", {})?
	db.execute!("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT NOT NULL UNIQUE)")?
	db.transaction!(
		|| {
			for arg in args {
				title = arg.to_str_try()?
				db.execute!("INSERT INTO notes (title) VALUES (${String(title)})")?
			}
			Ok({})
		},
	)?

	decode = { id: Decoder.i64("id"), title: Decoder.str("title") }.Decoder
	notes = db.query_all!("SELECT id, title FROM notes ORDER BY id", decode)?
	db.close!()?
	Stdout.line!(Json.to_str(notes))
}
```

Try these commands in order with a fresh database. The first stores two titles, including an apostrophe. In the second, the duplicate title fails the uniqueness constraint. The third prints the original two rows because the transaction rolled back the insertion of `"Review"` as well.

```sh
roc notes.roc "Ada's draft" "Release notes"
roc notes.roc "Review" "Ada's draft"
roc notes.roc
```

## Bind parameters and decode results

- `execute!` expects a `Sqlite.Query`. In a query literal, `${String(title)}` binds a text parameter. Leave SQL quotes off the placeholder. Use `${Integer(id)}` for an integer. For runtime query construction, `Sqlite.Query.new(sql, params)` pairs SQL containing `?` markers with a list of typed values.
- `query_all!` returns a list, empty when nothing matches. `query_one!` requires exactly one row and returns `NoRows` or `TooManyRows` on a cardinality mismatch. Use `db.rows(query, decoder)` for an effectful stream of row results when the list would be too large.
- The `.Decoder` suffix combines the column decoders into a record decoder. Column names refer to the SQL result, so alias expressions with `AS`. A missing column yields `SqliteErr(ColumnNotFound(_))`, and an incompatible stored value yields `BadRow(_)`. Use `Decoder.str("title").nullable()` for nullable text.
- A basic-cli `Db` represents one connection. Use `Sqlite.open_in_memory!()` for an isolated fixture, and keep that handle for the duration of the test. [basic-cli SQLite API](https://github.com/roc-lang/basic-cli/blob/0.29.0/platform/Sqlite.roc)

For a basic-webserver app, open the platform’s SQLite pool once in `init!` and carry it in `Context`. Its transaction and query APIs differ from basic-cli’s. [Server-side SQLite example](https://github.com/roc-lang/basic-webserver/blob/02929fa1bd41494e90960cdff0fa5bc46410e555/examples/sqlite.roc)
