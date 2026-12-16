# Module 07: Final — Ticket Management App

## Overview
This final module brings together everything from modules 1–6 into a complete, production-grade Angular application: a Ticket Management System with authentication, CRUD operations, real-time updates, server-side rendering, and testing.

## Architecture

```
src/
  app/
    auth/         Authentication service + guard
    tickets/      Ticket list, detail, form components
    dashboard/    Dashboard with statistics
    shared/       Shared UI components
    core/         HTTP interceptors, core services
  main.ts            Browser bootstrap
  main.server.ts     Server bootstrap
  server.ts          Express server (SSR)
  app.config.ts      App configuration + providers
  app.config.server.ts   Server providers + render modes
  app.routes.ts      Route definitions
  app.routes.server.ts   Render mode of each route
```

The `solution/` folder copies over `project/`. Run `npm install` in `project/` first. The `project/` folder has the Angular 22 build files, `server.ts`, and the starter code.

## What We're Building

- **Auth:** JWT-based login with route guards
- **Dashboard:** Statistics panel with signals and computed values
- **Ticket List:** Searchable, filterable, paginated ticket list
- **Ticket Detail:** Full ticket view with comments
- **Ticket Form:** Form for creating/editing tickets (the solution uses Reactive Forms; Signal Forms are stable in Angular 22)
- **Real-time:** WebSocket updates via RxJS
- **SSR:** Angular Server-Side Rendering with a render mode for each route and incremental hydration
- **Tests:** Unit tests with Vitest + TestBed (`ng test`), E2E with Playwright

## Key Angular Features

### Reactive Forms (used in `solution/`)

```typescript
const form = new FormGroup({
  title: new FormControl('', Validators.required),
  description: new FormControl(''),
  priority: new FormControl('medium')
});

const titleValue = form.controls.title.value;   // a plain value, not a signal
const isValid = form.valid;
```

### Signal Forms (stable since Angular 22.0)

A Signal Form takes its state from a model signal. Import from `@angular/forms/signals`.

```typescript
import { Component, signal } from '@angular/core';
import { form, FormField, required } from '@angular/forms/signals';

@Component({
  selector: 'app-ticket-form',
  imports: [FormField],
  template: `
    <input [formField]="ticketForm.title" />
    @if (ticketForm.title().touched() && ticketForm.title().invalid()) {
      @for (error of ticketForm.title().errors(); track error) {
        <p>{{ error.message }}</p>
      }
    }
    <button [disabled]="ticketForm().invalid()">Save</button>
  `
})
export class TicketFormComponent {
  model = signal({ title: '', description: '' });
  ticketForm = form(this.model, (path) => {
    required(path.title, { message: 'Title is required' });
  });
}
```

The `form()` function is stable since Angular 22.0. In Angular 22 the `touched` model binding for custom form controls is deprecated; the release notes name a `touch()` output instead (third-party summary, not confirmed on an official page).

### Server-Side Rendering

```bash
ng add @angular/ssr
```

SSR improves SEO and initial load time. In `angular.json` the build target has `server`, `outputMode: "server"`, and `ssr.entry` (the Express file `src/server.ts`). The option `security.allowedHosts` lists the host names that the server accepts. A request with another host name gets `400 Bad Request`. This project allows `localhost`. Add your own host name for a deployment.

Run the production build, then start the server:

```bash
npx ng build
PORT=4000 node dist/server/server.mjs
```

#### Render mode of each route

`app.routes.server.ts` sets a `RenderMode` for each route. The server config passes the list to `provideServerRendering(withRoutes(serverRoutes))`.

| Mode | Meaning |
|------|---------|
| `RenderMode.Prerender` | Build time: static HTML for the route. No user data. |
| `RenderMode.Server` | Request time: the server renders the page. |
| `RenderMode.Client` | The browser renders the page. This is the default. |

In `solution/`, `dashboard` is prerendered, `login` and the other public routes use the server, and `tickets/**` uses the browser because the data depends on the logged-in user.

Code that runs on the server must not call browser APIs without a check. `AuthService` reads `localStorage`, which does not exist on the server, so it tests `typeof localStorage` first.

#### Hydration

`provideClientHydration()` reuses the server HTML in the browser. In Angular 22, incremental hydration is on by default, and `withNoIncrementalHydration()` turns it off. With incremental hydration, a `@defer` block can hydrate on a trigger, such as `@defer (hydrate on viewport)`. The hydrate trigger syntax is not confirmed on an official page in this check.

Zoneless Angular needs no `zone.js` on the server. The `PendingTasks` service keeps the server render open until async work ends.

### Testing

`ng test` uses the `@angular/build:unit-test` builder with Vitest. The default DOM is `jsdom`, so no browser is needed. In CI, run `ng test --no-watch --no-progress`. The `describe` and `it` functions are globals; `tsconfig.spec.json` has `"types": ["vitest/globals"]`.

```typescript
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TicketListComponent } from './ticket-list.component';

describe('TicketListComponent', () => {
  it('should create', async () => {
    TestBed.configureTestingModule({
      imports: [TicketListComponent],
      providers: [provideRouter([])]
    });
    const fixture = TestBed.createComponent(TicketListComponent);
    await fixture.whenStable();
    expect(fixture.componentInstance).toBeTruthy();
  });
});
```

The file `solution/src/app/ticket-list.component.spec.ts` has this test. To run a test in a real browser, use Vitest browser mode, for example `ng test --browsers=chromiumHeadless`. For old Karma and Jasmine tests, the CLI has the migrations `migrate-karma-to-vitest` and `refactor-jasmine-vitest` (third-party summary, not confirmed on an official page).

## Exercise

1. Implement JWT authentication with login/register pages
2. Create an auth guard that protects ticket routes
3. Build a ticket dashboard with signal-driven statistics
4. Implement CRUD operations using `httpResource()`
5. Add real-time ticket updates via WebSocket
6. Create forms for ticket creation (Reactive Forms or Signal Forms)
7. Configure SSR with `@angular/ssr`
8. Write unit tests for the ticket service
9. Add E2E test with Playwright for login flow

## Files in this Module

- `project/` — starter code with `// TODO:` markers
- `solution/` — complete working solution

## Sources

- https://angular.dev/api/forms/signals/form — `form()` is stable since v22.0 (checked 2026-12-16)
- https://angular.dev/guide/forms/signals/models — `FormField` directive, `[formField]`, import from `@angular/forms/signals` (checked 2026-12-16)
- https://angular.dev/guide/forms/signals/validation — `required(path.field, { message })`, `errors()`, `invalid()` (checked 2026-12-16)
- https://angular.dev/guide/ssr — `RenderMode.Prerender`, `Server`, `Client`; `withRoutes`; `outputMode` (checked 2026-12-16)
- https://angular.dev/guide/hydration — `provideClientHydration()`, event replay, `withNoIncrementalHydration()` (checked 2026-12-16)
- https://angular.dev/best-practices/security — `allowedHosts`, a host that is not allowed gets `400 Bad Request` (checked 2026-12-16)
- https://angular.dev/guide/testing — Vitest default, `jsdom`, `ng test --no-watch --no-progress`, `@angular/build:unit-test` (checked 2026-12-16)
- https://angular.dev/guide/zoneless — `PendingTasks` for server stability; remove `zone.js` (checked 2026-12-16)
- https://blog.ninja-squad.com/2026/06/03/what-is-new-angular-22.0 — third-party summary of v22: incremental hydration default, `touch()` output, Vitest migrations (checked 2026-12-16; not a primary source)
