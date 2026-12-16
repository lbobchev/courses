# Module 05: Server Components & Next.js

## Learning Objectives
- Understand Server Components vs Client Components
- Use file-based routing with Next.js App Router
- Fetch data directly in async Server Components
- Build mutations with Server Actions
- Use streaming with Suspense boundaries

## Server Components Are the Default

In Next.js App Router, **all components are Server Components by default**. You opt into client interactivity with `"use client"`.

This feels natural to C# developers:

```csharp
// ASP.NET MVC — data fetching happens on the server
public async Task<IActionResult> Index()
{
    var products = await _db.Products.ToListAsync();
    return View(products);
}
```

```tsx
// React Server Component — same pattern!
export default async function Page() {
    const products = await fetchProducts()
    return <ProductList products={products} />
}
```

Key insight: **Server Components run on the server. The client does not receive their code.** The client receives the rendered result in a data format (the React Server Component Payload, or RSC Payload). Next.js also uses the payload to build the first HTML. A Server Component adds no JavaScript to the client bundle.

## Server vs Client Components

| Server Component | Client Component |
|---|---|
| Runs on server | Runs on client (browser) |
| Can be `async` | Cannot be `async` |
| No hooks, no state | Full hook access |
| No event handlers | Full event handler access |
| Smaller bundle | Includes JS |
| Direct DB access | Must call API |

**When to use `"use client"`:** Only when you need interactivity (state, effects, event handlers, browser APIs).

## File-Based Routing

Next.js uses the filesystem as the router:

```
app/
├── page.tsx          → /
├── layout.tsx        → shared layout for all children
├── blog/
│   ├── page.tsx      → /blog
│   └── [slug]/
│       └── page.tsx  → /blog/:slug
```

This is cleaner than ASP.NET's attribute routing:

```csharp
[Route("blog/{slug}")]
public async Task<IActionResult> Post(string slug) { ... }
```

## Server Actions

Server Actions are functions that run on the server, called from the client:

```tsx
// Server Action (can be in a separate file with "use server")
async function createPost(formData: FormData) {
    'use server'
    const title = formData.get('title')
    await db.Posts.CreateAsync(new Post { Title = title })
    revalidatePath('/blog')
}

// Client component calls it directly
<form action={createPost}>
    <input name="title" />
    <button type="submit">Create</button>
</form>
```

No API route needed. This is like ASP.NET's `[HttpPost]` action method, but colocated with the component.

**Security warning:** A Server Action is a public HTTP endpoint. Anyone can send a request to it, also without your form. Validate every input on the server. Check that the user is allowed to do the action. Treat it like an API controller.

## Next.js 16 changes

This module uses Next.js 16 (Turbopack is the default bundler) and React 19.3. These rules differ from older Next.js versions.

**Async request APIs.** `params`, `searchParams`, `cookies()`, `headers()`, and `draftMode()` return a Promise. Synchronous access does not work. Use `await`:

```tsx
type Props = { params: Promise<{ slug: string }> }

export default async function BlogPostPage({ params }: Props) {
    const { slug } = await params
}
```

Run `npx next typegen` to get the global helper types `PageProps`, `LayoutProps`, and `RouteContext`.

**Turbopack.** `next dev` and `next build` use Turbopack. Do not add `--turbopack` to the scripts. A project that has a custom `webpack` config fails `next build`. Add `--webpack` to opt out.

**`proxy.ts`.** The file `middleware.ts` is now `proxy.ts`, and the export is `proxy`. The `proxy` runs on the Node.js runtime, not on the Edge runtime.

**Linting.** `next lint` does not exist. `next build` does not run lint. Run ESLint or Biome directly.

**Cache Components.** Set `cacheComponents: true` in `next.config.ts` to use the directive `"use cache"`. A cached function or component must be `async`. Set a lifetime with `cacheLife`. Read `cookies()` and `headers()` outside the cached scope and pass the values as arguments.

```tsx
import { cacheLife } from 'next/cache'

export async function getPosts() {
    'use cache'
    cacheLife('hours')
    return fetchPosts()
}
```

After a mutation, `revalidateTag(tag, 'max')` needs a second argument. In a Server Action, `updateTag(tag)` shows the new data in the same request.

This module does not enable `cacheComponents`. Enabling it can cause build errors for data that is not inside `<Suspense>`.

## Security: CVE-2025-55182 and later issues

In December 2025, React published a critical vulnerability in React Server Components (CVE-2025-55182, CVSS 10.0). An attacker without a login could send a crafted HTTP request to a Server Function endpoint and run code on the server. The packages `react-server-dom-webpack`, `react-server-dom-parcel`, and `react-server-dom-turbopack` were affected. A framework that supports Server Components, such as Next.js, uses these packages. An app that has no Server Function endpoints can also be affected.

React then published more issues (denial of service and source code exposure). These versions are the fixed versions for the 19.0, 19.1, and 19.2 lines:

| React line | First fix (CVE-2025-55182) | Fix for the later issues |
|---|---|---|
| 19.0.x | 19.0.1 | 19.0.4 |
| 19.1.x | 19.1.2 | 19.1.5 |
| 19.2.x | 19.2.1 | 19.2.4 |

For Next.js, the React advisory lists these first-fix versions, for example `15.5.10`, `16.0.11`, and `16.1.5`. The course pins `react` `^19.3.1` and `next` `^16.5.2`. The advisory pages that we read do not list the 19.3 line. Always install the newest patch release, and read the Next.js advisory before you deploy.

Mitigation at the hosting provider is temporary. Upgrade the packages.

## Streaming and Suspense

Suspense lets you show fallback UI while data loads:

```tsx
import { Suspense } from 'react'

export default function Page() {
    return (
        <div>
            <h1>Blog</h1>
            <Suspense fallback={<p>Loading posts...</p>}>
                <BlogPosts />
            </Suspense>
        </div>
    )
}

async function BlogPosts() {
    const posts = await fetchPosts()  // slow query
    return posts.map(p => <BlogCard key={p.id} post={p} />)
}
```

With `loading.tsx`, Next.js automatically wraps the page in Suspense:

```tsx
// app/blog/loading.tsx
export default function Loading() {
    return <p>Loading blog...</p>
}
```

## Exercises

1. Initialize a Next.js project in the project directory
2. Create layouts and nested routes for a blog
3. Build a Server Component that fetches blog posts from an API
4. Add a dynamic route `[slug]` for individual posts
5. Implement a Server Action to create new posts
6. Add `loading.tsx` for streaming UI

## Project Structure

```
project/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   ├── loading.tsx
│   └── blog/
│       ├── page.tsx
│       ├── loading.tsx
│       └── [slug]/
│           └── page.tsx
├── components/
│   └── BlogCard.tsx
├── lib/
│   └── posts.ts
├── package.json
├── next.config.ts
└── tsconfig.json
```

## Sources

- https://nextjs.org/docs/app/guides/upgrading/version-16 — Turbopack default, async request APIs, `proxy`, `next lint` removed, `revalidateTag` second argument, `updateTag`, `cacheComponents` (checked 2026-12-16).
- https://nextjs.org/docs/app/api-reference/directives/use-cache — `"use cache"` rules, `cacheLife`, request APIs outside the cached scope (checked 2026-12-16).
- https://nextjs.org/docs/app/getting-started/server-and-client-components — RSC Payload and how HTML is built (checked 2026-12-16).
- https://nextjs.org/docs/app/guides/authentication — Server Actions need the same checks as public endpoints (checked 2026-12-16).
- https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components — CVE-2025-55182, affected packages, first-fix versions (checked 2026-12-16).
- https://react.dev/blog/2025/12/11/denial-of-service-and-source-code-exposure-in-react-server-components — later issues and fixed versions 19.0.4, 19.1.5, 19.2.4 (checked 2026-12-16).
- Next.js fixed versions in the table text: taken from the React advisory page. The page has inconsistent numbers for the 15.4 line. Not confirmed on the Next.js advisory.
