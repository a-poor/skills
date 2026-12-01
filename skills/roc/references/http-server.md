# Serve JSON over HTTP

Save this as `main.roc`. The `basic-webserver` platform owns the listener and calls the app’s `init!`, `respond!`, and `shutdown!` functions. The `http` package supplies the shared `Method` and `Response` types. Keeping `route` pure lets a test supply a method and target without opening a socket.

```roc
app [Context, program] {
	http: "https://github.com/roc-lang/http/releases/download/1.0.0/6ZUwqYhCS8PU9Mo6MF7oV82ET2o7KYb57CLKDq4cq4sS.tar.zst",
	pf: platform "https://github.com/roc-lang/basic-webserver/releases/download/0.22.0/BM2BUXA8mwbcoKPUfRV8cLtsUdnsSBPwjNLPRUJQAQ7Q.tar.zst",
	roc: "0.1.0",
}

import http.Method
import http.Response
import pf.Server

Context : {}

program = { init!, respond!, shutdown! }

route : Method, Server.Target -> { status : U16, body : Str }
route = |method, target| match (method, target) {
	(GET, Resource({ raw_path: "/greet/${name}", .. })) if name != "" and !name.contains("/") =>
		{ status: 200, body: Json.to_str({ greeting: "Hello, ${name}!" }) }
	_ => { status: 404, body: Json.to_str({ error: "not found" }) }
}

expect route(GET, Resource({ raw_path: "/greet/Ada", raw_query: Absent })) == {
	status: 200,
	body: "{\"greeting\":\"Hello, Ada!\"}",
}
expect route(GET, Resource({ raw_path: "/missing", raw_query: Absent })).status == 404

init! : () => Try({ config : Server.Config, context : Context }, [Exit(I64)])
init! = || Ok({ config: Server.default_config, context: {} })

respond! : Server.Request, Context => Try(Server.Outcome, [ServerErr(Str)])
respond! = |request, _context| {
	{ status, body } = route(request.method(), request.target())
	response = Response.from_status(status)
		.add_header("Content-Type", "application/json")
		.with_body(body.to_utf8())
	Ok(Server.respond(response))
}

shutdown! : Server.ShutdownReason, Context => Try({}, [Exit(I64)])
shutdown! = |_reason, _context| Ok({})
```

The string pattern captures the name. Its guard requires exactly one nonempty path segment. `raw_path` preserves percent escapes and excludes the query string, so `/greet/Ada?lang=en` greets Ada. `Json.to_str` handles JSON escaping, and `respond!` converts the text to the bytes that the HTTP response expects.

Check and test the app, then start the server in the foreground.

```sh
roc check main.roc
roc test main.roc
roc main.roc
```

From a second terminal, inspect the status, content type, and body. The first request returns `200` with `{"greeting":"Hello, Ada!"}`. The second returns `404` with `{"error":"not found"}`. Stop the server with Ctrl-C.

```sh
curl -i http://127.0.0.1:8000/greet/Ada
curl -i http://127.0.0.1:8000/missing
```

For request bodies, streaming, or configuration, start from the platform examples and keep their dependency pins together. [Upstream server examples](https://github.com/roc-lang/basic-webserver/tree/02929fa1bd41494e90960cdff0fa5bc46410e555/examples) · [basic-webserver 0.22.0](https://github.com/roc-lang/basic-webserver/releases/tag/0.22.0)
