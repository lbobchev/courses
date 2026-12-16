# Angular course updates

This update moves the course to Angular 22.3 on 2026-12-16. The target versions are Angular 22.3.3, Angular CLI 22.3.2, `@angular/build` 22.3.2, TypeScript 6.0.3, RxJS 7.8.2, and Node.js 24 (`^22.22.3 || ^24.15.0 || >=26`). The old `package.json` files mixed `@angular/*` 21 with TypeScript 5.6 and `zone.js` 0.14. Angular 22 supports TypeScript `>=6.0.0 <6.1.0` only (not TypeScript 7), so every module pins `typescript` to `~6.0.3`.

| Module | Change | Why | Source (URL) |
|--------|--------|-----|--------------|
| all | `package.json`: `@angular/*` `^22.3.3`, CLI `^22.3.2`, `typescript` `~6.0.3`, `rxjs` `~7.8.2`, `tslib` `^2.9.1`, `engines.node` set | Angular 22 supports TypeScript 6.0 only and Node.js `^22.22.3 \|\| ^24.15.0 \|\| ^26.0.0` | https://angular.dev/reference/versions |
| all | Removed `@angular-devkit/build-angular`; added `@angular/build`; `angular.json` builders are `@angular/build:application` and `@angular/build:dev-server` | `ng new` in Angular 22 generates these builders | Output of `ng new` with CLI 22.3.2; https://angular.dev/guide/testing (`@angular/build:unit-test`) |
| all | Removed `zone.js`, `@angular/animations`, `@angular/platform-browser-dynamic`, and the `polyfills: ["zone.js"]` option | Zoneless is the default since v21; the guide says to remove ZoneJS. npm marks `animations` and `platform-browser-dynamic` as deprecated and no code imports them | https://angular.dev/guide/zoneless |
| all | `tsconfig.json`: removed `baseUrl`, `outDir`, `downlevelIteration`; `module` is `preserve`; added `isolatedModules` | Options that TypeScript 6 deprecates or `ng new` no longer generates | `ng new` output (CLI 22.3.2); https://angular.dev/reference/versions |
| all | `angular.json`: removed the `assets` entry for the missing `src/favicon.ico` and the empty `scripts` option | The file does not exist in any module | Output of `ng new` with CLI 22.3.2 (assets come from `public/`) |
| 01-06 | Removed the `test` script | The projects have no `test` target and no spec files, so `ng test` failed | https://angular.dev/guide/testing |
| all | Removed `standalone: true` from every component | Standalone is the default in Angular 22 | Output of `ng new` with CLI 22.3.2 (generated components omit it); the version that made it the default is not confirmed |
| 01 | README: version line, `input.required`, `OnPush` default, file names without `.component`, `NgIf` deprecated since v20, `ng test` row | Old text named Angular 21+ and used the `@Input`/`@Output` decorators as the main form | https://angular.dev/guide/components/inputs , https://angular.dev/style-guide , https://angular.dev/api/common/NgIf , https://angular.dev/api/core/ChangeDetectionStrategy |
| 02 | README: `@Service()` section; `inject()` is preferred; `AddScoped` row corrected | `@Service()` is the recommended form in the v22 guide; `providedIn: 'any'` is not `AddScoped` | https://angular.dev/guide/di , https://angular.dev/style-guide , https://angular.dev/api/core/Injectable |
| 03 | README: `effect()` rules, `linkedSignal`, `model()`, zoneless and `NgZone` notes; `input.required` for a required input | `input<T>()` without a default is not a required input | https://angular.dev/guide/signals , https://angular.dev/api/core/linkedSignal , https://angular.dev/guide/zoneless |
| 04 | README: `resource()` uses `params` and `loader: ({ params })`; the loader returns a `Promise`; status values; stability notes | The old option `request` is not in the v22 guide | https://angular.dev/guide/signals/resource , https://angular.dev/api/core/resource , https://angular.dev/api/common/http/httpResource |
| 04 | `weather-dashboard.component.ts`: `params` / `loader: ({ params })` with `firstValueFrom(...)` | The loader returned an `Observable`, but `resource()` needs a `Promise` | https://angular.dev/guide/signals/resource |
| 04 | `weather.service.ts` (solution): removed the unused imports `resource` and `toSignal`; starter: added the `inject` import | The starter did not build (`Cannot find name 'inject'`) | Build output |
| 05 | README: control flow since v17, `@default never;`, `@let`, `@defer` triggers and `prefetch`, `.then(m => m.X)` in `loadComponent`, `withComponentInputBinding()` | The `import()` without `.then` did not return a component; route params need input binding | https://angular.dev/guide/templates/control-flow , https://angular.dev/guide/templates/defer , https://angular.dev/reference/migrations/control-flow |
| 05 | `solution/src/main.ts`: `provideRouter(routes, withComponentInputBinding())`; starter TODO text updated | `input.required` for a route parameter needs input binding; the detail page failed at run time without it | https://angular.dev/guide/components/inputs |
| 05 | `solution/product-list.component.ts`: import `LazyHeavyComponent`; `solution/product-detail.component.ts`: removed the unused `RouterLink` | `<app-lazy-heavy>` was an unknown element (build error NG8001); unused import warning | Build output |
| 05 | `lazy-heavy.component.ts` (project and solution): `@@defer` is now `&#64;defer` | `@defer` in a template starts a block (build error NG5002) | Build output; https://angular.dev/guide/templates/defer |
| 05, 06, 07 | Starters: stubs for members that the template uses (`products`, `goBack`, `results`, `isSearching`, `isEditing`, `onSubmit`) | The starters did not build | Build output |
| 06 | README: `rxResource()` subsection | The module compares RxJS and signals; `rxResource` is the bridge for loaders | https://angular.dev/events/v22 , https://blog.ninja-squad.com/2026/06/03/what-is-new-angular-22.0 (third-party) |
| 07 | `main.server.ts`: removed `import 'zone.js/node'`; new `BootstrapContext` form | `zone.js` is not a dependency; Angular 22 server bootstrap takes a context | `ng new --ssr` output (CLI 22.3.2) |
| 07 | `project/`: `src/server.ts`, `outputMode: "server"`, `ssr.entry`, `security.allowedHosts: ["localhost"]`; `express` and `@types/express` added | Without `ssr.entry` the build emitted no server; a host that is not allowed gets `400` | https://angular.dev/best-practices/security , https://angular.dev/guide/ssr |
| 07 | `solution/`: new `app.config.ts`, `app.config.server.ts`, `app.routes.server.ts`, `main.server.ts`; `main.ts` uses `appConfig` | The solution had no server entry, so SSR did not work. Route-level render modes added (`dashboard` prerender, `login` server, `tickets/**` client) | https://angular.dev/guide/ssr |
| 07 | `auth.service.ts` (solution): test `typeof localStorage` before use | `localStorage` does not exist on the server | https://angular.dev/guide/hydration (browser APIs on the server) |
| 07 | `tsconfig.json` split into `tsconfig.app.json` and `tsconfig.spec.json`; `angular.json` has a `test` target (`@angular/build:unit-test`); `vitest` `^5.1.2`, `jsdom` `^31.3.0`, `@playwright/test` `^1.66.0`; new `solution/src/app/ticket-list.component.spec.ts` | `vitest` ^2 does not match the Angular 22 builder (`^4.0.8 \|\| ^5.0.0`); the `test` target did not exist | https://angular.dev/guide/testing |
| 07 | README: the "Signal Forms" example was a Reactive Forms example. It now shows both; Signal Forms are stable since v22.0 | The old text was wrong | https://angular.dev/api/forms/signals/form , https://angular.dev/guide/forms/signals/models , https://angular.dev/guide/forms/signals/validation |
| 07 | README: SSR render modes, `allowedHosts`, incremental hydration default, Vitest instructions | Old text did not match the v22 SSR and test setup | https://angular.dev/guide/ssr , https://angular.dev/guide/hydration , https://angular.dev/guide/testing |
| course | README: Angular 22, "Tested with", `npm start`, how to copy a solution, Node.js requirement | `ng serve` needs a global CLI; `npm start` uses the local one | https://angular.dev/reference/versions |

## Not changed

- File names keep the `.component.ts` suffix. The v22 style guide drops it. The README of module 01 says so.
- The solution of module 07 keeps Reactive Forms and does not use `httpResource`. The README now shows Signal Forms as a separate example.
- `ChangeDetectionStrategy.OnPush` is not set in the code: it is the default in Angular 22 (the API page says "OnPush is enabled by default").
- The module 07 README lists a real-time WebSocket feature and a Playwright test. The `solution/` folder has neither. The `e2e` script and `@playwright/test` stay in `package.json`; no `playwright.config.ts` exists.

## Verification

Date: 2026-12-16. Work ran on copies outside the repo. `npm install` ran on the host (Node.js 24.17, npm 11.13) because `npm` inside the `node:24-slim` container fails with `SELF_SIGNED_CERT_IN_CHAIN` (company network). The builds and tests ran in the container `node:24-slim` (Node.js 24.24.0, npm 11.21.3) on the installed `node_modules`.

Installed versions in every module: `@angular/core` 22.3.3, `typescript` 6.0.3, no `zone.js`.

For each module the check was: `npx ng build` in `project/`, then copy `solution/src` over `src/` and run `npx ng build` again. The result was `Application bundle generation complete` with no ERROR and no WARNING for the solution in all 7 modules. The starters build (the starters show `NG8113` unused-import warnings; this is expected for unfinished code).

| Module | project/ | solution/ |
|--------|----------|-----------|
| 01-components-cli | builds | builds, no warning |
| 02-di-services | builds | builds, no warning |
| 03-signals | builds | builds, no warning |
| 04-http-resources | builds | builds, no warning |
| 05-control-flow-routing | builds | builds, no warning |
| 06-rxjs-signals | builds | builds, no warning |
| 07-final | builds, `Prerendered 1 static route` | builds, `Prerendered 1 static route` |

Module 07 solution: `ng test --no-watch --no-progress` printed `Test Files  1 passed (1)` and `Tests  1 passed (1)` (Vitest 5.1.2, `jsdom`, no browser, no `zone.js`).

Module 07 solution, run on the host: `PORT=4871 node dist/server/server.mjs`, then `curl` returned HTTP 200 for `/dashboard`, `/login`, and `/tickets`, and the server HTML had `<h2>Dashboard` and `<h2>Login`. Before `allowedHosts: ["localhost"]` was set, every request returned `400`.

NOT RUN: the `solution/` apps in a browser (no browser run of the 01-06 apps); `ng serve`; the Playwright `e2e` script (no `playwright.config.ts` and no browsers installed). The weather module calls a public API at run time (`api.open-meteo.com`); the build does not call it.
