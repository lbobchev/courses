# Module 07: Final — SaaS Dashboard

## Learning Objectives
- Combine all modules into a full SaaS application
- Use Server Components for data pages, Client Components for interactivity
- Implement authentication with Server Actions
- Build dashboard layouts with route groups
- Write E2E tests with Playwright
- Prepare for deployment

## Architecture Overview

This module combines every concept from Modules 01–06:

```
app/
├── (auth)/            ← Route group (no layout inheritance)
│   ├── login/
│   │   └── page.tsx   ← Client Component (form)
│   └── layout.tsx     ← Auth-specific layout
├── dashboard/         ← Protected routes
│   ├── page.tsx       ← Server Component (data)
│   ├── settings/
│   │   └── page.tsx   ← Client Component (form)
│   └── layout.tsx     ← Dashboard layout with sidebar
├── layout.tsx         ← Root layout
└── page.tsx           ← Landing page (Server Component)
```

## Route Groups

Route groups `(groupName)` organize routes and let you apply a layout to some routes only. The folder name is not part of the URL. In C#:

```csharp
// Areas in ASP.NET
app.MapAreaControllerRoute("Admin", "Admin", "Admin/{controller=Home}/{action=Index}");
```

In Next.js:

```
app/(marketing)/about/page.tsx   → /about
app/(auth)/login/page.tsx        → /login
```

Same URL path, different layouts.

## Authentication Pattern

We'll use a cookie-based session (simplified JWT):

```tsx
// Server Action
export async function login(formData: FormData) {
    const email = formData.get('email')
    const password = formData.get('password')

    const user = await authenticateUser(email, password)
    if (!user) return { error: 'Invalid credentials' }

    const session = await createSession(user.id)
    const cookieStore = await cookies()
    cookieStore.set('session', session, { httpOnly: true, secure: true, sameSite: 'lax', path: '/' })

    redirect('/dashboard')
}
```

In Next.js 16, `cookies()` returns a Promise. You must use `await`. Set the cookie on the server with the options `httpOnly`, `secure`, `sameSite`, and `path`. This course uses a mock session token. In a real app, use a session library (for example `jose` or `iron-session`) or an authentication library.

Server Components check the session:

```tsx
export default async function DashboardPage() {
    const user = await getCurrentUser()  // reads cookie, fetches user
    if (!user) redirect('/login')

    const data = await fetchDashboardData(user.id)
    return <DashboardView user={user} data={data} />
}
```

### Where to check authorization

- A Server Action is a public endpoint. Check the session inside every action that changes data.
- A layout does not re-render on each navigation. Do not use a layout as the only auth check.
- Put the check in a data access layer: one server-only function (for example `verifySession()`) that every data request calls.
- `proxy.ts` (the new name of `middleware.ts`) can make a fast redirect from the cookie. It must not be the only check.
- Return only the fields that the UI needs (a data transfer object, or DTO).

## Testing with Playwright

Playwright is the E2E testing standard for web apps:

```tsx
import { test, expect } from '@playwright/test'

test('user can log in', async ({ page }) => {
    await page.goto('/login')
    await page.fill('[name="email"]', 'admin@example.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL('/dashboard')
    await expect(page.locator('h1')).toContainText('Dashboard')
})
```

## Deployment

Next.js apps deploy to Vercel with zero config:

```bash
npx next build
```

Or deploy to any Node.js server:

```bash
npm run build
npm run start
```

For a small Docker image, set `output: 'standalone'` in `next.config.ts`. Then `next build` creates `.next/standalone/server.js`. Without that option the folder does not exist.

The `package.json` file has no `lint` script. `next lint` does not exist in Next.js 16. Add ESLint or Biome and run it in your own script.

## Exercises

1. Set up the full Next.js project with all routes
2. Implement authentication (login, logout, session)
3. Build the dashboard with stats from an API
4. Add settings page with form validation
5. Add E2E test coverage with Playwright
6. Run `next build` and verify no errors

## Project Structure

```
project/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   ├── (auth)/
│   │   ├── layout.tsx
│   │   └── login/
│   │       └── page.tsx
│   └── dashboard/
│       ├── layout.tsx
│       ├── page.tsx
│       └── settings/
│           └── page.tsx
├── components/
│   └── Dashboard.tsx
├── lib/
│   └── auth.ts
├── actions/
│   └── auth.ts
├── package.json
├── next.config.ts
├── tsconfig.json
└── playwright.config.ts
```

## Sources

- https://nextjs.org/docs/app/guides/authentication — session cookie options, data access layer, layouts and auth, Server Actions as public endpoints, `proxy` for optimistic checks (checked 2026-12-16).
- https://nextjs.org/docs/app/guides/upgrading/version-16 — async `cookies()`, `middleware` to `proxy`, `next lint` removed (checked 2026-12-16).
- https://nextjs.org/docs/app/api-reference/file-conventions/route-groups — route groups are not in the URL; they opt routes into a shared layout (checked 2026-12-16).
- https://nextjs.org/docs/app/getting-started/deploying — `npm run build` and `npm run start`; Docker standalone output (checked 2026-12-16).
- https://zod.dev/v4/changelog — Zod 4 API used in the solution (`z.email()`, `.issues`) (checked 2026-12-16).
- Playwright 1.66 release notes: not read in this update. The solution tests ran as written only up to the build step; see `UPDATES.md`, "Verification" (checked 2026-12-16).
