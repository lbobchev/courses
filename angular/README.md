# Angular for C# Engineers — Learn-by-Doing

A progressive, project-based Angular curriculum for experienced C# developers. 7 modules covering Angular 22 with standalone components, signals, zoneless change detection, and modern best practices.

Tested with: Angular 22.3.3, Angular CLI 22.3.2, `@angular/build` 22.3.2, TypeScript 6.0.3, RxJS 7.8.2, Vitest 5.1.2, Node.js 24.17 (2026-12-16). See [UPDATES.md](UPDATES.md).

## Modules

| # | Module | Project | Key C# Contrast |
|---|--------|---------|-----------------|
| 1 | **Components & CLI** | Product list app | `@Component` decorator, `@Input`/`@Output`, CLI vs `dotnet new` |
| 2 | **DI & Services** | Logger + config service | Constructor DI = ASP.NET Core; `providedIn: 'root'` |
| 3 | **Signals** | Counter + derived stats | `signal()`/`computed()` — fine-grained reactivity |
| 4 | **HTTP & Resources** | Weather dashboard | `HttpClient` + `resource()` / `httpResource()` declarative async |
| 5 | **Control Flow & Routing** | Product catalog | `@if`/`@for`/`@defer` + lazy routes |
| 6 | **RxJS & Signals** | Typeahead search | `switchMap` + `debounceTime`, `toSignal()` bridge |
| 7 | **Final** | Ticket Management App | Standalone + signals + router + SSR + testing |

## Quick Start

You need Node.js `^22.22.3`, `^24.15.0`, or `>=26` (the Angular 22 requirement). Each `project/` folder has its own `package.json`. The `solution/` folders hold only `src/`.

```bash
cd 01-components-cli/project
npm install
npm start
```

`npm start` runs `ng serve` from the local install. To check a solution, copy it over the project:

```bash
cp -r ../solution/src/. src/
npm start
```

## Angular 22 defaults used in this course

- The build uses `@angular/build` (the application builder), not `@angular-devkit/build-angular`.
- Change detection is zoneless. The projects do not use `zone.js`.
- `OnPush` is the default change detection strategy, and `standalone` is the default for components.
- `ng test` runs Vitest with `jsdom` (module 07).
- TypeScript 6.0 is required by Angular 22.

## Sources

- https://angular.dev/reference/versions — supported Node.js, TypeScript, and RxJS versions for Angular 22 (checked 2026-12-16)
- https://angular.dev/reference/releases — Angular 22 released 2026-06-03; active support until 2027-06 (checked 2026-12-16)
- https://angular.dev/guide/zoneless — zoneless is the default since v21 (checked 2026-12-16)
- https://angular.dev/guide/testing — Vitest is the default test runner (checked 2026-12-16)
- https://angular.dev/events/v22 — v22 stabilizes Signal Forms and Asynchronous Signals (checked 2026-12-16)

