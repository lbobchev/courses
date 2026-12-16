# React course updates (2026-12-16)

This update moves the course to React 19.3.1, Next.js 16.5.2, Vite 8.4.4, `@vitejs/plugin-react` 6.3.1, TypeScript 7.0.2, and Zod 4.6.7. The date of the update and of the version checks is 2026-12-16. The module list, the folder names, and the teaching order did not change.

TypeScript 7.0.2 works with Next.js 16.5.2 and Vite 8.4.4 in all 14 builds, so the course does not fall back to TypeScript 6. `engines.node` is `>=24.0.0`. Node.js 26 is the Active LTS line since 2026-10-28 and Node.js 24 is in Maintenance LTS. The course tests ran on Node.js 24.17 only (see "Verification").

| Module | Change | Why | Source (URL) |
|---|---|---|---|
| All (14 `package.json`) | `react`, `react-dom` to `^19.3.1`; `@types/react` to `^19.3.4`; `@types/react-dom` to `^19.3.0` | Current stable React line | https://react.dev/blog/2026/09/09/react-19-3 |
| 01-04, 06 | `vite` to `^8.4.4`, `@vitejs/plugin-react` to `^6.3.1` | Vite 8 uses Rolldown and Oxc; plugin 6 needs Vite 8 | https://vite.dev/blog/announcing-vite8 |
| All | `typescript` to `^7.0.2` | Native compiler is the `latest` tag on npm; builds pass | https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/ |
| 05, 07 | `next` to `^16.5.2` | Next.js 16 line | https://nextjs.org/docs/app/guides/upgrading/version-16 |
| 04, 07 | `@tanstack/react-query` to `^5.108.7`, `zustand` to `^5.1.0` | Current registry versions (peer ranges accept React 19) | https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5 |
| 06, 07 | `zod` to `^4.6.7` | Zod 4 | https://zod.dev/v4/changelog |
| 07 | `zod` moved from `devDependencies` to `dependencies` | The server actions import it at run time | https://zod.dev/v4/changelog |
| 07 | `@playwright/test` to `^1.66.0` | Current registry version | not confirmed on a release-notes page |
| 05, 07 | `@types/node` to `^24.19.5` | Match the `engines.node` floor | https://nodejs.org/en/about/previous-releases |
| All | `engines.node` set to `>=24.0.0` | Vite 8 needs Node 20.19 or 22.12+, Next.js 16 needs 20.9+; 24 and 26 are LTS lines | https://github.com/nodejs/Release (`schedule.json`) |
| 05, 07 | Removed the `lint` script | `next lint` does not exist in Next.js 16 | https://nextjs.org/docs/app/guides/upgrading/version-16 |
| 05, 07 | `next.config.ts` is an empty config object (removed `experimental.serverActions: {}`) | The empty option printed an "Experiments" line in the build | https://nextjs.org/docs/app/guides/upgrading/version-16 |
| 05, 07 | `tsconfig.json`: `jsx` is `react-jsx`; `include` has `.next/dev/types/**/*.ts` | Next.js 16 writes these values at the first build; `next dev` and `next build` use separate folders | https://nextjs.org/docs/app/guides/upgrading/version-16 |
| 01-04, 06 | `project/tsconfig.json`: `noUnusedLocals` and `noUnusedParameters` set to `false` | The TODO starters failed `tsc -b` on unused code; `solution/` keeps `true` | local `tsc` run |
| 03 | Added stub exports to `project/src/hooks/*.ts` | The starter imported names that did not exist, so it did not build | local `tsc` run |
| 04 | Added a default export stub to `project/src/App.tsx` | `main.tsx` imports it; the starter did not build | local `tsc` run |
| 06, 07 | `useFormStatus` imported from `react-dom` (not `react`) in `solution/` and in `06/project` | `useFormStatus` is a `react-dom` export; `tsc` reported TS2305 | https://react.dev/reference/react-dom/hooks/useFormStatus |
| 06 | `solution/src/actions.ts`, `RegistrationForm.tsx`: `z.email()`, `error.issues` | Zod 4 removed `ZodError.errors`; `z.string().email()` is deprecated | https://zod.dev/v4/changelog |
| 07 | `solution/actions/auth.ts`: `z.email()`, `error.issues`; `login` returns `Promise<{ error?: string }>` | Zod 4; `tsc` rejected the `void` union with `useActionState` | https://zod.dev/v4/changelog |
| 04 | `solution/src/App.tsx`: `<ThemeContext value>` | React 19 renders the context as the provider | https://react.dev/blog/2024/12/05/react-19 |
| 01 | README: removed `: JSX.Element`; added a note about `React.JSX.Element` | The global `JSX` namespace is not in `@types/react` 19 (local `tsc`: TS2503) | https://react.dev/blog/2024/12/05/react-19 |
| 01 | README: new "React Compiler" subsection; React 19 notes on `ref` prop, `<Context>`, ref cleanup; tooling notes | Compiler 1.0 changes the advice on `useMemo`, `useCallback`, `memo` | https://react.dev/blog/2025/10/07/react-compiler-1 |
| 02 | README: reason for the `cancelled` flag corrected; `set-state-in-effect` lint note; new `useEffectEvent` and `<Activity>` subsections | React 19.2 features; Next.js 16 lint config enables the rule | https://react.dev/blog/2025/10/01/react-19-2 |
| 03 | README: server rendering note and `browser()` (React 19.3) | `localStorage` read in the initializer breaks server rendering | https://react.dev/blog/2026/09/09/react-19-3 |
| 04 | README: `cacheTime` is `gcTime` (v5); v5 flags; `<Context>` provider; `use(Context)` | TanStack Query v5 and React 19 | https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5 |
| 05 | README: Server Components do not "send only HTML"; they send the RSC Payload | The statement was wrong | https://nextjs.org/docs/app/getting-started/server-and-client-components |
| 05 | README: Server Action security warning; new "Next.js 16 changes" section (async request APIs, Turbopack, `proxy`, no `next lint`, Cache Components and `"use cache"`, `revalidateTag`, `updateTag`) | Next.js 16 breaking changes | https://nextjs.org/docs/app/guides/upgrading/version-16 ; https://nextjs.org/docs/app/api-reference/directives/use-cache |
| 05 | README: new "Security: CVE-2025-55182 and later issues" section with fixed versions | Critical RCE in React Server Components; later DoS and source exposure fixes | https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components ; https://react.dev/blog/2025/12/11/denial-of-service-and-source-code-exposure-in-react-server-components |
| 06 | README: `useFormStatus` import; Zod 4 list; form reset and `onReset` | Fix of a wrong import; Zod 4 and React 19.3 changes | https://zod.dev/v4/changelog ; https://react.dev/blog/2026/09/09/react-19-3 |
| 07 | README: `await cookies()`; authorization notes; `npm run start`; standalone output note; no `lint` script; route group wording | Async request APIs; auth guidance; `.next/standalone` needs `output: 'standalone'` | https://nextjs.org/docs/app/guides/authentication ; https://nextjs.org/docs/app/getting-started/deploying |
| Course README | Versions, Node.js requirement, "Tested with" line | Currency | this file |

## Not changed

- `07-final/solution/e2e/login.spec.ts` and `playwright.config.ts` are unchanged. They were not run (see "Verification").
- React Compiler is not enabled in any module. The course text explains how to enable it.
- The "for C# engineers" framing is unchanged.
- `zustand` 5 migration notes were not read: the documentation host returned a certificate error.

## Verification

Environment: Node.js 24.17.0 and npm 11.13.0 on the host, on copies in the scratchpad folder, with one shared npm cache. The image `node:24-slim` started, but `npm install` inside the container did not finish (no network route to the registry), so the host Node.js 24.17 ran the checks. No lockfile was added. `node_modules`, `.next`, and `dist` were deleted after each run.

For each of the 14 folders, the commands were `npm install`, `npx tsc --noEmit`, and `npm run build`.

| Folder | `tsc --noEmit` exit | `npm run build` exit |
|---|---|---|
| 01-jsx-components `solution` / `project` | 0 / 0 | 0 / 0 |
| 02-hooks `solution` / `project` | 0 / 0 | 0 / 0 |
| 03-custom-hooks `solution` / `project` | 0 / 0 | 0 / 0 |
| 04-state-management `solution` / `project` | 0 / 0 | 0 / 0 |
| 05-server-components `solution` / `project` | 0 / 0 | 0 / 0 |
| 06-actions-forms `solution` / `project` | 0 / 0 | 0 / 0 |
| 07-final `solution` / `project` | 0 / 0 | 0 / 0 |

No build printed a warning. Run checks: `vite preview` on 01 `solution` answered HTTP 200; `next start` on 07 `solution` answered HTTP 200 on `/login` and HTTP 307 to `/login` on `/dashboard` without a cookie. The 05 build fetches posts from `jsonplaceholder.typicode.com`, so it needs network access.

Resolved versions in the 07 `solution` install: react 19.3.1, next 16.5.2, typescript 7.0.2, zod 4.6.7, @tanstack/react-query 5.108.7, zustand 5.1.0, @playwright/test 1.66.0, @types/react 19.3.4.

NOT RUN: the Playwright tests in `07-final/solution/e2e` (needs browser binaries, which this update did not install). NOT RUN: Node.js 26 and `npm run dev` for the Next.js modules.
