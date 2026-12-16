# Module 01: Components & Angular CLI

## Overview
Angular components are the building blocks of every UI. In the same way a C# class encapsulates data + behavior, an Angular component encapsulates template + logic + styles.

## Key Concepts

### Angular CLI vs .NET CLI

| C# / .NET | Angular |
|-----------|---------|
| `dotnet new sln` | `ng new my-app` |
| `dotnet new classlib` | `ng generate library` |
| `dotnet new webapi` | (just `ng new`) |
| `dotnet build` | `ng build` |
| `dotnet run` | `ng serve` |
| `dotnet test` | `ng test` (Vitest) |

`ng build` and `ng serve` use the `@angular/build` package (the application builder). `ng test` runs Vitest with `jsdom`, so the tests need no browser.

### @Component Decorator

Where C# uses `[ApiController]` attributes, Angular uses the `@Component` decorator to attach metadata to a class:

```typescript
@Component({
  selector: 'app-product-card',
  template: `...`,
  styles: [`...`]
})
export class ProductCardComponent { ... }
```

- **selector** — CSS tag name (like `<app-product-card>`)
- **template** — inline HTML or URL via `templateUrl`
- **styles** — inline or via `styleUrls`
- **standalone** — the default in Angular 22 (no NgModules needed). Do not write `standalone: true`.
- **change detection** — new components use the `OnPush` strategy by default in Angular 22. A component updates when a signal that its template reads changes.

### Component Communication

| C# Property | Angular |
|-------------|---------|
| `public string Name { get; set; }` | `name = input('')` (the older form is `@Input() name = ''`) |
| `public required string Id { get; init; }` | `id = input.required<string>()` |
| `public event Action<Guid> OnSelected;` | `selected = output<Guid>()` (the older form is `@Output() selected = new EventEmitter<Guid>()`) |

**Inputs** pass data IN to a child component. **Outputs** emit events OUT to a parent. The Angular 22 documentation recommends the signal-based `input()` function for new code. The decorators stay supported.

### Template Syntax

```html
<!-- Interpolation -->
<h1>{{ product.name }}</h1>

<!-- Property binding -->
<img [src]="product.imageUrl">

<!-- Event binding -->
<button (click)="addToCart()">Add</button>

<!-- Two-way binding -->
<input [(ngModel)]="product.name">
```

Angular 22 also has the control flow blocks `@if` and `@for` (available since Angular 17). They replace `*ngIf` and `*ngFor`. The `NgIf` directive is deprecated since Angular 20. Module 05 teaches the blocks.

### File Names

The Angular 22 style guide names a file after the class and drops the `.component` suffix: `user-profile.ts` holds `UserProfile`. The files in this course keep the older `.component.ts` names. Both styles work. `ng new` in Angular 22 creates `app.ts` and `app.html`, not `app.component.ts`.

### Component Lifecycle

Like ASP.NET middleware pipeline, Angular components have lifecycle hooks:

- `ngOnInit()` — after first binding (like `OnInitialized` in Blazor)
- `ngOnChanges()` — when inputs change
- `ngOnDestroy()` — cleanup (like `IDisposable.Dispose()`)

## Exercise

1. Run `ng new product-app` to scaffold a new project (or use `project/`, which already has the Angular 22 build files)
2. Generate `ProductListComponent` using `ng generate component`
3. Create a `ProductCardComponent` with `input.required<Product>()` named `product` and `output<Product>()` named `addToCart`
4. Use `@for` to render a list of products
5. Display product name, price, and an "Add to Cart" button

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/reference/versions — Angular 22 needs TypeScript >=6.0.0 <6.1.0 and Node.js ^22.22.3, ^24.15.0, or ^26.0.0 (checked 2026-12-16)
- https://angular.dev/guide/testing — `ng test` runs Vitest by default with `jsdom`; the test target uses `@angular/build:unit-test` (checked 2026-12-16)
- https://angular.dev/style-guide — file names without the `.component` suffix; prefer `inject()` (checked 2026-12-16)
- https://angular.dev/guide/components/inputs — `input()`, `input.required()`, `model()`; the guide recommends signal inputs for new projects (checked 2026-12-16)
- https://angular.dev/api/core/ChangeDetectionStrategy — "OnPush is enabled by default" (checked 2026-12-16)
- https://angular.dev/api/common/NgIf — `NgIf` is deprecated since v20.0 (checked 2026-12-16)
- https://angular.dev/reference/migrations/control-flow — built-in control flow available since Angular v17 (checked 2026-12-16)
- The year in which `standalone` became the default is not confirmed on the pages above.
