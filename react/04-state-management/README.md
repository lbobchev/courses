# Module 04: State Management — Server vs Client

## Learning Objectives
- Distinguish server state (API data) from client state (UI state)
- Use TanStack Query for server state (caching, refetching, mutations)
- Use Zustand for client state (shopping cart)
- Understand Context API as lightweight DI replacement

## Server State ≠ Client State

This is the most important concept in React state management:

| Server State | Client State |
|---|---|
| Data from API (products, users) | UI state (cart, theme, form inputs) |
| Can become stale | Always current |
| Needs caching + refetching | No caching needed |
| Multiple consumers need same data | Often component-scoped |
| Persisted on server | Persisted in memory/storage |

**C# analogy:** Server state is like querying a database; client state is like a ViewModel in memory.

```csharp
// C#: All state lives in the same class
public class ShoppingCartViewModel
{
    public List<Product> Products { get; set; }  // from API
    public List<CartItem> Cart { get; set; }     // local
    public bool IsLoading { get; set; }          // local
}
```

```tsx
// React: Separate concerns with different tools
const products = useQuery({ queryKey: ['products'], queryFn: fetchProducts })
const cart = useCartStore(state => state.items)
```

## TanStack Query (React Query)

TanStack Query manages server state — caching, background refetching, loading/error states:

```tsx
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

function ProductList() {
    const { data, isLoading, error } = useQuery({
        queryKey: ['products'],
        queryFn: () => fetch('/api/products').then(r => r.json()),
    })
}
```

Key concepts:
- **queryKey** — unique identifier for cached data
- **queryFn** — function that returns a Promise
- **staleTime** — how long data is fresh (default 0)
- **gcTime** — how long inactive data stays cached (v4 name: `cacheTime`)

TanStack Query v5 needs React 18 or later. Each hook takes one options object. These flags matter in v5:

- `isPending` is true when the query has no data yet.
- `isLoading` is true when `isPending` and `isFetching` are both true.
- `onSuccess`, `onError`, and `onSettled` do not exist on `useQuery`. Mutations still have them.
- `useSuspenseQuery` is a hook for Suspense. Its `data` is never `undefined`.

Mutations (writes) invalidate queries:

```tsx
const queryClient = useQueryClient()
const mutation = useMutation({
    mutationFn: (newProduct) => fetch('/api/products', { method: 'POST', body: JSON.stringify(newProduct) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['products'] }),
})
```

## Zustand for Client State

Zustand is a tiny state manager for client state:

```tsx
import { create } from 'zustand'

interface CartStore {
    items: CartItem[]
    addItem: (item: CartItem) => void
    removeItem: (id: string) => void
    total: () => number
}

const useCartStore = create<CartStore>((set, get) => ({
    items: [],
    addItem: (item) => set(state => ({ items: [...state.items, item] })),
    removeItem: (id) => set(state => ({ items: state.items.filter(i => i.id !== id) })),
    total: () => get().items.reduce((sum, i) => sum + i.price * i.quantity, 0),
}))
```

Usage in components:

```tsx
function Cart() {
    const items = useCartStore(state => state.items)
    const removeItem = useCartStore(state => state.removeItem)
}
```

## Context API as DI Replacement

C# uses constructor injection:

```csharp
public class ProductService
{
    private readonly IHttpClientFactory _http;
    public ProductService(IHttpClientFactory http) => _http = http;
}
```

React has no built-in DI container. Instead, use Context + hooks:

```tsx
const ThemeContext = createContext<Theme>('light')

function App() {
    return (
        <ThemeContext value="dark">
            <ThemedComponent />
        </ThemeContext>
    )
}

function ThemedComponent() {
    const theme = useContext(ThemeContext)  // like DI injection
}
```

React 19 renders the context itself as the provider: `<ThemeContext value="dark">`. The old form `<ThemeContext.Provider>` still works. React will deprecate it, and a codemod converts it.

React 19 also adds the `use` API. `use(ThemeContext)` reads a context like `useContext`. Unlike a hook, you can call `use` after an early return or inside a condition.

For anything more complex, use Zustand or a dedicated state library.

## Exercises

1. Set up TanStack Query with `QueryClientProvider`
2. Fetch products from a fake API (use `jsonplaceholder` or a local mock)
3. Implement a Zustand cart store with add/remove/clear
4. Build `ProductList` and `Cart` components
5. Show cart item count in a header badge

## Project Structure

```
project/
├── src/
│   ├── api/
│   │   └── products.ts
│   ├── store/
│   │   └── cartStore.ts
│   ├── components/
│   │   ├── Cart.tsx
│   │   └── ProductList.tsx
│   ├── main.tsx
│   └── App.tsx
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Sources

- https://tanstack.com/query/latest/docs/framework/react/guides/migrating-to-v5 — single options object, `gcTime`, `isPending` and `isLoading`, removed query callbacks, `useSuspenseQuery` (checked 2026-12-16).
- https://react.dev/blog/2024/12/05/react-19 — `<Context>` as a provider, the `use` API (checked 2026-12-16).
- Zustand 5 migration notes: not confirmed. The Zustand documentation host (zustand.docs.pmnd.rs) returned a certificate error from this machine (checked 2026-12-16).
