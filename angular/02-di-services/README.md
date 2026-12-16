# Module 02: Dependency Injection & Services

## Overview
Angular's DI system is one of its defining features — it feels immediately familiar to C# developers. Services are singletons (by default), injectable into components, and follow the same "constructor injection" pattern as ASP.NET Core.

## C# vs Angular DI

| C# / ASP.NET Core | Angular |
|-------------------|---------|
| `services.AddSingleton<T>()` | `@Service()` or `@Injectable({ providedIn: 'root' })` |
| `services.AddScoped<T>()` | `providers: [T]` on a route (one instance for each route injector) |
| `services.AddTransient<T>()` | component-level `providers: [T]` (one instance for each component) |
| Constructor injection | `inject()` function (preferred) OR constructor injection |

`providedIn: 'any'` is not the same as `AddScoped`. It gives one instance for each lazy-loaded injector.

## Injectable Services

```typescript
@Injectable({ providedIn: 'root' })
export class LoggerService {
  log(message: string) { console.log(message); }
}
```

This is the Angular equivalent of:

```csharp
services.AddSingleton<LoggerService>();
```

The `providedIn: 'root'` makes the service available app-wide as a singleton.

### The @Service() decorator (Angular 22)

Angular 22 has a shorter form. The decorator `@Service()` is a shorthand for `@Injectable({ providedIn: 'root' })`.

```typescript
@Service()
export class LoggerService {
  log(message: string) { console.log(message); }
}
```

The angular.dev guide calls this "the recommended approach for most services". A service that uses `@Service()` gets its dependencies with `inject()`, not with constructor parameters. The services in this course use `@Injectable({ providedIn: 'root' })`. Both forms work in Angular 22.

## Injecting Services

### Constructor Injection (classic, most like C#, not preferred in Angular 22)

```typescript
@Component({ ... })
export class ProductListComponent {
  constructor(private logger: LoggerService) { }
  //                                      ^
  // TypeScript access modifier auto-creates a field — like `readonly` in C#
}
```

Compare to C#:

```csharp
public class ProductListComponent {
  private readonly LoggerService _logger;
  public ProductListComponent(LoggerService logger) {
    _logger = logger;
  }
}
```

### inject() Function (modern, less boilerplate)

```typescript
@Component({ ... })
export class ProductListComponent {
  private logger = inject(LoggerService);
}
```

The `inject()` function is the **functional** approach — no constructor needed. The Angular 22 style guide says: "Prefer using the inject function over injecting constructor parameters." The reasons are readability, type inference, and no split between a field and its assignment.

## Hierarchical Injectors

Each component gets its own child injector. If a service is provided at the component level, that component and its children get a new instance:

```typescript
@Component({
  providers: [LoggerService]  // new instance for this subtree
})
export class ProductListComponent { ... }
```

Compare to C# `AddScoped` — scoped per request. In Angular, it's scoped per component subtree.

## Services with Signals

Angular services can expose reactive state via signals:

```typescript
@Injectable({ providedIn: 'root' })
export class CartService {
  private itemsSignal = signal<Product[]>([]);
  readonly items = this.itemsSignal.asReadonly();

  addItem(product: Product) {
    this.itemsSignal.update(items => [...items, product]);
  }
}
```

Components consume this signal — any change auto-updates the template.

## Exercise

1. Create a `LoggerService` that logs messages to the console with timestamps
2. Create a `ConfigService` that provides app configuration values
3. Inject both services into a component using `inject()`
4. Create a `CartService` that maintains a signal-based product list
5. Display the cart count in a header component

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/guide/di — `@Service()` is a shorthand for `@Injectable({ providedIn: 'root' })`; `inject()` works in a field initializer or a constructor (checked 2026-12-16)
- https://angular.dev/style-guide — "Prefer using the inject function over injecting constructor parameters" (checked 2026-12-16)
- https://angular.dev/api/core/Injectable — `providedIn` accepts `'root'`, `'platform'`, `'any'`, a type, or `null` (checked 2026-12-16)
- The Angular version that added `@Service()` is not confirmed. The API page for `@Service` shows no stability label.
- The meaning of `'any'` (one instance for each lazy-loaded injector) is from the Angular documentation and is not re-checked on the pages above.
