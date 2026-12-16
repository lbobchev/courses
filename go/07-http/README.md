# Module 07: HTTP & JSON

## `net/http` vs ASP.NET Core

Go's standard library has a complete HTTP server — no framework needed:

```go
http.HandleFunc("GET /api/todos", listHandler)
http.ListenAndServe(":8080", nil)
```

ASP.NET Core with controllers:

```csharp
app.MapGet("/api/todos", ListHandler);
app.Run();
```

Go's `net/http` is minimal but complete. There's no Model Binding, no Dependency Injection container, no Middleware pipeline (though you can build one). This is intentional — Go gives you the primitives and stays out of your way.

## `http.Handler` Interface

The core of Go's HTTP system is the `Handler` interface:

```go
type Handler interface {
    ServeHTTP(http.ResponseWriter, *http.Request)
}
```

Every HTTP handler implements this interface. `http.HandlerFunc` is a function adapter that lets you use plain functions as handlers:

```go
func listHandler(w http.ResponseWriter, r *http.Request) {
    w.Write([]byte("hello"))
}

http.Handle("GET /api/todos", http.HandlerFunc(listHandler))
// Or simpler:
http.HandleFunc("GET /api/todos", listHandler)
```

In C#, middleware and endpoints are built differently — `RequestDelegate` vs `HttpHandler`. Go's approach is unified: everything is a `Handler`.

## `http.ServeMux` Routing (Go 1.22+)

Go 1.22 added method-based routing patterns:

```go
mux := http.NewServeMux()
mux.HandleFunc("GET /api/todos", listHandler)
mux.HandleFunc("POST /api/todos", createHandler)
mux.HandleFunc("PUT /api/todos/{id}/complete", completeHandler)

// Access path parameter:
idStr := r.PathValue("id")
```

Before 1.22, routing required third-party libraries or manual method checking. Now the standard library is competitive with frameworks like Chi or Gorilla.

## Cross-Origin Protection (Go 1.25)

`http.CrossOriginProtection` rejects unsafe cross-origin requests from browsers. It uses the `Sec-Fetch-Site` header, so it needs no
token and no cookie. This is the Go answer to the anti-forgery token of ASP.NET Core.

## `encoding/json` and `encoding/json/v2` (Go 1.27)

Go 1.27 adds the packages `encoding/json/v2` and `encoding/json/jsontext`. The `encoding/json` package now uses the v2
implementation. The v1 API stays supported, and you do not have to migrate. The v2 rules are stricter: invalid UTF-8 and duplicate
object names are errors. To go back to the old implementation, build with `GOEXPERIMENT=nojsonv2`. The release notes say the
opt-out will go in a later release. This module uses `encoding/json`.

## Struct Tags for JSON

```go
type Task struct {
    ID        int    `json:"id"`
    Title     string `json:"title"`
    Completed bool   `json:"completed"`
}
```

C# equivalent:

```csharp
public class Task {
    [JsonPropertyName("id")]
    public int Id { get; set; }
    [JsonPropertyName("title")]
    public string Title { get; set; }
    [JsonPropertyName("completed")]
    public bool Completed { get; set; }
}
```

Both use attributes/tags for customization. Go tags are raw strings — no type safety but less ceremony.

## `json.Marshal` / `Unmarshal` vs `System.Text.Json`

```go
// Serialize
data, err := json.Marshal(task)

// Deserialize
var task Task
err := json.Unmarshal(data, &task)

// Stream from request body
var task Task
err := json.NewDecoder(r.Body).Decode(&task)

// Stream to response
json.NewEncoder(w).Encode(tasks)
```

C#:

```csharp
var data = JsonSerializer.Serialize(task);
var task = JsonSerializer.Deserialize<Task>(data);
```

`json.NewDecoder` and `json.NewEncoder` work with streams directly — useful for HTTP bodies and large payloads.

## Middleware Pattern

Go middleware is a function that takes and returns a `Handler`:

```go
func loggingMiddleware(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        log.Printf("%s %s", r.Method, r.URL.Path)
        next.ServeHTTP(w, r)
    })
}

// Usage:
handler := loggingMiddleware(mux)
http.ListenAndServe(":8080", handler)
```

This is the Go equivalent of ASP.NET Core middleware:

```csharp
app.Use(async (context, next) => {
    Log($"{context.Request.Method} {context.Request.Path}");
    await next();
});
```

## Exercises

1. Create a simple "Hello, World" HTTP server
2. Add route for GET /api/time that returns current time as JSON
3. Add a POST endpoint that reads JSON body and echoes it back
4. Build a logging middleware
5. Implement a JSON error response helper
6. Complete the todo REST API in `project/main.go`
7. Test with `curl` — `curl http://localhost:8080/api/todos`

## Sources

- https://go.dev/doc/go1.27 - `encoding/json/v2`, `encoding/json/jsontext`, and `encoding/json` backed by v2; `GOEXPERIMENT=nojsonv2` (checked 2026-12-16)
- https://go.dev/doc/go1.25 - `http.CrossOriginProtection` (checked 2026-12-16)
- https://go.dev/doc/go1.22 - method patterns in `http.ServeMux` (checked 2026-12-16)
