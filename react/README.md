# React for C# Engineers — Learn-by-Doing

A progressive, project-based React curriculum for experienced C# developers. 7 modules covering React 19.3 with TypeScript 7, Vite 8, Next.js 16, hooks, Server Components, and modern best practices.

## Modules

| # | Module | Project | Key C# Contrast |
|---|--------|---------|-----------------|
| 1 | **JSX & Components** | Counter + todo with Vite + TS | Declarative UI vs imperative, `useState` vs fields |
| 2 | **Hooks** | Weather dashboard with fetch | `useEffect` vs lifecycle methods, dependency arrays |
| 3 | **Custom Hooks** | `useDebounce`, `useLocalStorage` | Composability — no C# equivalent |
| 4 | **State Management** | Shopping cart with TanStack Query | Server state vs client state, no built-in DI |
| 5 | **Server Components** | Blog with Next.js App Router | `async` components fetch DB directly (like ASP.NET) |
| 6 | **React 19 Actions** | Multi-step registration form | `<form action={fn}>`, `useOptimistic`, `useActionState` |
| 7 | **Final** | SaaS Dashboard | RSC + auth + data + testing combined |

## Quick Start

Use Node.js 24 or later (`engines.node` is `>=24.0.0`).

```bash
cd 01-jsx-components/project
npm install
npm run dev
```

Modules 01 to 04 and 06 use Vite. Modules 05 and 07 use Next.js. In those modules, `npm run dev` starts Next.js with Turbopack.

Tested with: Node.js 24.17, npm 11.13, react 19.3.1, react-dom 19.3.1, next 16.5.2, vite 8.4.4, @vitejs/plugin-react 6.3.1, typescript 7.0.2, zod 4.6.7, @tanstack/react-query 5.108.7, zustand 5.1.0, @playwright/test 1.66.0 (2026-12-16). See `UPDATES.md`.
