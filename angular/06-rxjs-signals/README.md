# Module 06: RxJS & Signals Interop

## Overview
Signals and RxJS serve different purposes in Angular. Signals are for **simple state** — values that change over time with synchronous updates. RxJS is for **event streams** — async sequences, user interactions, WebSocket messages. The two coexist beautifully.

## When to Use What

| Scenario | Tool |
|----------|------|
| UI state (counter, toggle, form values) | Signal |
| Derived state (computed values) | Computed signal |
| API call result | `httpResource()` / `toSignal()` |
| User input events (keyboard, mouse) | RxJS `fromEvent` |
| Debounced search | RxJS `debounceTime` + `switchMap` |
| WebSocket / real-time | RxJS `webSocket` |
| Cancelable async | RxJS `switchMap` |

## RxJS Basics

### Creation Functions

```typescript
import { of, from, interval, fromEvent } from 'rxjs';

const single = of(42);                    // emits 42, then completes
const array = from([1, 2, 3]);           // emits 1, 2, 3
const tick = interval(1000);             // emits 0, 1, 2... every second
const clicks = fromEvent(document, 'click');  // every click event
```

### Pipe Operators

Operators are analogous to LINQ methods:

```typescript
clicks.pipe(
  map((e: MouseEvent) => ({ x: e.clientX, y: e.clientY })),
  filter(p => p.x > 100),
  debounceTime(300)
);
```

| RxJS | LINQ |
|------|------|
| `map(x => y)` | `.Select(x => y)` |
| `filter(pred)` | `.Where(pred)` |
| `debounceTime(ms)` | — |
| `distinctUntilChanged()` | `.Distinct()` |
| `switchMap(fn)` | `.SelectMany()` (with cancellation) |

### switchMap — The Cancellation Operator

`switchMap` is the most important operator for async. It switches to a new observable and cancels the previous one:

```typescript
searchTerm$.pipe(
  debounceTime(300),
  distinctUntilChanged(),
  switchMap(term => this.http.get<Product[]>(`/api/search?q=${term}`))
);
```

This is like calling `CancellationTokenSource.Cancel()` before starting a new request — perfect for search-as-you-type.

## Interop: Signals ↔ RxJS

### toSignal() — Observable → Signal

```typescript
products$ = this.http.get<Product[]>('/api/products');
products = toSignal(this.products$, { initialValue: [] });
```

### toObservable() — Signal → Observable

```typescript
count$ = toObservable(this.count);
```

### rxResource() — Observable → Resource

If a loader returns an `Observable`, use `rxResource()` from `@angular/core/rxjs-interop`. It works like `resource()`, but it takes a `stream` function that returns an `Observable`. The Angular 22 release lists `resource()`, `rxResource()`, and `httpResource()` as stable ("Asynchronous Signals").

```typescript
results = rxResource({
  params: () => this.term(),
  stream: ({ params }) => this.http.get<Product[]>(`/api/search?q=${params}`)
});
```

Prefer this to a manual `Subject` + `subscribe()` when you only need the latest result for the latest input. `switchMap` is still the right tool for a debounced stream of user events.

## WebSocket with RxJS

```typescript
const ws = webSocket('ws://localhost:8080/updates');
ws.subscribe(msg => this.messages.set(msg));
```

## Exercise

1. Create a typeahead search component with debounce
2. Use `fromEvent` to capture keyboard input from a search box
3. Use `switchMap` to cancel previous search requests
4. Display results in a signal-driven list
5. Create a real-time service using RxJS `webSocket`
6. Convert between signals and observables using `toSignal` / `toObservable`

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/events/v22 — Angular v22 stabilizes Signal Forms, Asynchronous Signals, and Angular Aria (checked 2026-12-16)
- https://angular.dev/guide/signals/resource — `params` option for `resource()` (checked 2026-12-16)
- https://blog.ninja-squad.com/2026/06/03/what-is-new-angular-22.0 — third-party summary: `resource()`, `rxResource()`, `httpResource()` stable in v22 (checked 2026-12-16; not a primary source)
- The exact `rxResource` option names (`params`, `stream`) are not confirmed on an official page in this check. The code in `solution/` does not use `rxResource`.
