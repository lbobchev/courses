# Module 03: Signals & Reactivity

## Overview
Signals are Angular's primitive for reactive state. They replace the need for manual change detection, `StateHasChanged`, or complex observable pipelines. A signal is a value wrapper that tracks who reads it and notifies them when it changes.

## C# Comparison

Think of signals like `IObservable<T>` + `INotifyPropertyChanged` combined:

```csharp
// C# — manual notification
private int _count;
public int Count {
  get => _count;
  set { _count = value; OnPropertyChanged(); }
}
```

```typescript
// Angular — automatic
count = signal(0);
```

No property-changed events, no manual raising — Angular's template automatically re-renders where `count()` is used.

## Core Signal API

### signal()

Creates a writable signal with an initial value:

```typescript
const count = signal(0);        // initial value
count.set(5);                    // replace value
count.update(v => v + 1);       // derive new value from current
```

### computed()

Creates a read-only signal that derives from other signals:

```typescript
const doubled = computed(() => count() * 2);
const isEven = computed(() => count() % 2 === 0);
```

Computed signals are lazy and memoized — they only recalculate when dependencies change. Like `Select` in LINQ.

### effect()

Runs side effects when signals change:

```typescript
effect(() => {
  console.log(`Count changed to ${count()}`);
});
```

Effects automatically track signal dependencies. Like subscribing to `INotifyPropertyChanged` but automatic.

Rules for `effect()` in Angular 22:

- Use `effect()` for side effects on non-reactive APIs, such as logging or a call to an outside library.
- To derive state from other state, use `computed()`, `linkedSignal()`, or `resource()`. Prefer these tools to an effect that sets another signal.
- An effect tracks only the signals that it reads before the first `await`. Read the signals first, then call `await`.
- Wrap a read in `untracked()` if the effect must not depend on it.

### linkedSignal()

A `linkedSignal` is a writable signal that resets when its source signals change. It is stable since Angular 20.

```typescript
const options = signal(['small', 'large']);
const selected = linkedSignal(() => options()[0]);
selected.set('large');   // the user chooses a value
options.set(['xl']);     // the source changes, so selected() is 'xl'
```

## Signal-Based Inputs & Outputs

Angular 22 recommends signals for component communication:

```typescript
// In the CHILD
product = input.required<Product>();     // required input
label = input('default label');          // input with default
addToCart = output<Product>();           // output emitter

// In the PARENT template
<app-product-card [product]="item" (addToCart)="onAdd($event)" />
```

This replaces the older `@Input()` / `@Output()` decorators. Use `model()` for a two-way binding: the parent writes `[(level)]="levelSignal"`.

### Signals and change detection in Angular 22

- Zoneless change detection is the default since Angular 21. A signal change that a template reads schedules the update. The `zone.js` package is not in these projects.
- The `OnPush` strategy is the default for components in Angular 22.
- If you change a plain property (not a signal) in a callback, the template does not update. Use a signal.
- `NgZone.onStable` and similar events never emit in a zoneless application. Use `afterNextRender` or `afterEveryRender` instead.

## Template Binding

```html
<p>Count: {{ count() }}</p>        <!-- auto-updates -->
<p>Doubled: {{ doubled() }}</p>    <!-- computed signal -->
<button (click)="count.update(c => c + 1)">+</button>
```

Signals in templates are auto-tracked — Angular knows exactly which bindings depend on which signals and only updates those DOM nodes.

## Why This Matters

In C#/Blazor, every `StateHasChanged()` call re-renders the entire component. Signals give fine-grained reactivity — only the specific DOM text node that reads `count()` gets updated. This means better performance with zero effort.

## Exercise

1. Create a `CounterComponent` with increment/decrement/reset buttons
2. Add computed signals: `doubled`, `squared`, `isPositive`
3. Use `effect()` to log changes to console
4. Create a `StatsComponent` that accepts signal-based inputs
5. Display min, max, average of a list of signals

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/guide/signals — `effect()` guidance, reads after `await` are not tracked, `untracked` (checked 2026-12-16)
- https://angular.dev/api/core/linkedSignal — stable since v20.0 (checked 2026-12-16)
- https://angular.dev/guide/components/inputs — `input.required()`, `model()` (checked 2026-12-16)
- https://angular.dev/guide/zoneless — "Zoneless is the default in Angular v21+"; `NgZone` events never emit; remove `zone.js` (checked 2026-12-16)
- https://angular.dev/api/core/ChangeDetectionStrategy — "OnPush is enabled by default" (checked 2026-12-16)
- The Angular version that made `input()`, `output()`, and `model()` stable is not confirmed.
