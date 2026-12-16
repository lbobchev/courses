# Module 04: HTTP & Resources

## Overview
Angular provides a rich set of tools for HTTP communication — from the familiar `HttpClient` to modern declarative APIs like `resource()` and `httpResource()`.

## HttpClient vs .NET HttpClient

The Angular `HttpClient` is remarkably similar to `System.Net.Http.HttpClient`:

| C# | Angular |
|----|---------|
| `client.GetAsync(url)` | `client.get(url)` |
| `client.PostAsync(url, body)` | `client.post(url, body)` |
| `await response.Content.ReadAsAsync<T>()` | `firstValueFrom(client.get<T>(url))` |
| `DefaultRequestHeaders` | `HttpHeaders` or interceptors |
| `DelegatingHandler` (middleware) | `HttpInterceptorFn` |

## Modern Angular HTTP Approaches

### resource() (stable since Angular 22.0)

A declarative way to handle async data with built-in loading/error states. The `params` function reads signals. When a signal changes, the loader runs again and Angular cancels the old call through `abortSignal`.

```typescript
productResource = resource({
  params: () => ({ id: this.id() }),
  loader: ({ params, abortSignal }) =>
    fetch(`/api/products/${params.id}`, { signal: abortSignal }).then(r => r.json() as Promise<Product>)
});
```

The loader must return a `Promise`. If your code has an `Observable`, wrap it with `firstValueFrom()`, or use `rxResource()`. If `params` returns `undefined`, the loader does not run and the status is `'idle'`.

Reactive state: `productResource.value()`, `productResource.status()`, `productResource.error()`, `productResource.isLoading()`. The status is `'idle'`, `'loading'`, `'reloading'`, `'resolved'`, `'local'`, or `'error'`. Call `reload()` to run the loader again. If the status is `'error'`, `value()` throws, so check `hasValue()` first.

Use `resource()` to read data, not to change data. A write call (`POST`) must not run in a loader.

### httpResource() (stable since Angular 22.0)

Even simpler — dedicated for HTTP. It goes through `HttpClient`, so your interceptors run:

```typescript
productsResource = httpResource<Product[]>(() => '/api/products');
```

The function can read signals. When a signal changes, the request runs again. `httpResource` reads JSON by default. Use `httpResource.text()` for a text response.

### toSignal()

Bridge between RxJS Observables and Signals:

```typescript
products$ = this.http.get<Product[]>('/api/products');
products = toSignal(this.products$, { initialValue: [] });
```

## HttpClient Interceptors

Interceptors are functions that transform outgoing requests or incoming responses — like `DelegatingHandler` in .NET:

```typescript
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = inject(AuthService).getToken();
  const clone = req.clone({
    headers: req.headers.set('Authorization', `Bearer ${token}`)
  });
  return next(clone);
};
```

Register in `bootstrapApplication`:

```typescript
bootstrapApplication(AppComponent, {
  providers: [provideHttpClient(withInterceptors([authInterceptor]))]
});
```

## Error Handling

```typescript
http.get<Product[]>('/api/products').pipe(
  retry(2),
  catchError(err => {
    this.error.set(err.message);
    return of([]);
  })
);
```

This parallels C#'s Polly retry policies.

## Exercise

1. Create a `WeatherService` that fetches forecast data from a public API
2. Use `httpResource()` to load weather data declaratively
3. Display loading spinner, error message, and data states
4. Add an interceptor that logs all HTTP requests
5. Implement retry logic for failed requests

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/guide/signals/resource — `params` and `loader`, the status values, `reload()`, SSR note on resource `id` (checked 2026-12-16)
- https://angular.dev/api/core/resource — `resource` is stable since v22.0; it is for read operations (checked 2026-12-16)
- https://angular.dev/api/common/http/httpResource — `httpResource` is stable since v22.0; JSON by default; `httpResource.text` (checked 2026-12-16)
- The old option names `request` and `loader: ({ request })` are not in the current guide. The guide uses `params`. The version that renamed them is not confirmed.
