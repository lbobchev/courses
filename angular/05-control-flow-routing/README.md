# Module 05: Control Flow & Routing

## Overview
Angular 22 has a built-in control flow syntax (`@if`, `@for`, `@switch`; available since Angular 17) that replaces structural directives like `*ngIf`. The `NgIf` directive is deprecated since Angular 20. Combined with the Router, these make up the core of Angular app navigation and rendering.

## New Control Flow

### @if / @else

```html
@if (isLoggedIn()) {
  <app-dashboard />
} @else {
  <app-login />
}
```

Compare to C#:

```csharp
@if (isLoggedIn) {
  <Dashboard />
} else {
  <Login />
}
```

### @for

```html
@for (product of products(); track product.id) {
  <app-product-card [product]="product" />
} @empty {
  <p>No products found.</p>
}
```

Every `@for` needs a `track` expression — like React's `key` prop, it helps Angular identify items for efficient updates. Use a unique property such as `id`. Use `$index` only for a list that does not change. The `@empty` block is shown when the collection is empty.

### @switch

```html
@switch (status()) {
  @case ('loading') { <app-spinner /> }
  @case ('error')   { <app-error /> }
  @default          { <app-content /> }
}
```

Add `@default never;` to make the compiler check that the `@switch` covers every case. Assign the value to a `@let` variable first. The check does not work with a signal call.

```html
@let current = status();
@switch (current) {
  @case ('loading') { <app-spinner /> }
  @case ('error')   { <app-error /> }
  @default never;
}
```

### @let

`@let` declares a read-only variable in a template: `@let total = price() * quantity();`.

### @defer (Lazy Loading)

Deferred blocks lazy-load their content when a condition is met:

```html
@defer (on viewport) {
  <app-heavy-component />
} @placeholder {
  <p>Loading...</p>
} @loading (minimum 500ms) {
  <app-spinner />
} @error {
  <p>Failed to load.</p>
}
```

Triggers are `on idle` (the default), `on viewport`, `on interaction`, `on hover`, `on timer(5s)`, and `on immediate`. A `when` condition also works. Separate triggers with a semicolon; they work as OR. Add `prefetch on idle` to download the code early: `@defer (on interaction; prefetch on idle)`. `on idle(500)` sets a timeout.

For server rendering, a `@defer` block can use a `hydrate` trigger (incremental hydration). Module 07 shows the route-level render mode.

## Router

### Defining Routes

```typescript
export const routes: Routes = [
  { path: '', redirectTo: 'products', pathMatch: 'full' },
  { path: 'products', loadComponent: () => import('./product-list.component').then(m => m.ProductListComponent) },
  { path: 'products/:id', loadComponent: () => import('./product-detail.component').then(m => m.ProductDetailComponent) },
  { path: 'cart', loadComponent: () => import('./cart.component').then(m => m.CartComponent) },
  { path: '**', redirectTo: 'products' }
];
```

`loadComponent` lazy-loads the component only when the route is navigated to — like lazy loading in ASP.NET MVC areas.

### Router Link

```html
<a [routerLink]="['/products', product.id]">View Details</a>
<button (click)="router.navigate(['/cart'])">Cart</button>
```

### Route Parameters

```typescript
id = input.required<string>();  // auto-populated from route param ':id'
```

This needs `provideRouter(routes, withComponentInputBinding())` in `bootstrapApplication`.

### Route Guards

```typescript
export const authGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  return auth.isLoggedIn() ? true : inject(Router).createUrlTree(['/login']);
};
```

## Exercise

1. Create routes for products list, product detail, cart, and a catch-all
2. Use `@for` with `track` to render products
3. Use `@defer` to lazy-load a heavy analytics component "on viewport"
4. Implement a route guard that redirects unauthenticated users
5. Read route parameters with the `input()` function

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/guide/templates/control-flow — `@if`, `@for` with `track`, `@empty`, `@switch`, `@default never;` (checked 2026-12-16)
- https://angular.dev/reference/migrations/control-flow — control flow is available since v17; migration `ng generate @angular/core:control-flow` (checked 2026-12-16)
- https://angular.dev/api/common/NgIf — `NgIf` is deprecated since v20.0 (checked 2026-12-16)
- https://angular.dev/guide/templates/defer — triggers, `prefetch`, `when`, `on idle(500)` (checked 2026-12-16)
- `@let` and `withComponentInputBinding()`: not confirmed on an official page in this check.
