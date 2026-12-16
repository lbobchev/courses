# Module 03: Custom Hooks

## Learning Objectives
- Understand that custom hooks are just functions using other hooks
- Build `useLocalStorage` for persistent state
- Build `useDebounce` for input throttling
- Compose hooks together for complex behavior

## Hooks Are a Fundamentally New Pattern

C# has no direct equivalent to custom hooks. The closest analogy is **extension methods on state**, but hooks are more powerful because they:

1. Capture component lifecycle
2. Compose with other hooks
3. Are bound to a specific component instance

In C#, you'd extract shared logic into a **service class**:

```csharp
public class WeatherService
{
    public async Task<WeatherData> GetForecastAsync(string city) { ... }
}

// In your component:
var service = new WeatherService();
var data = await service.GetForecastAsync("London");
```

In React, the hook **owns the state and lifecycle**:

```tsx
function WeatherDashboard() {
    const state = useFetch<WeatherData>(url)
    // state includes loading/success/error — all managed inside the hook
}
```

The hook returns state because it manages the fetch lifecycle internally. A C# service returns data; a React hook returns state.

## What Makes a Function a Hook?

Two rules:

1. **Name starts with `use`** — this lets React's linter detect violations
2. **Calls other hooks** — `useState`, `useEffect`, or other custom hooks

If a function doesn't call other hooks, it's just a regular function.

## `useLocalStorage`

Persisting state to `localStorage` is a common need:

```tsx
function useLocalStorage<T>(key: string, initial: T): [T, (value: T) => void] {
    const [stored, setStored] = useState<T>(() => {
        try {
            const item = localStorage.getItem(key)
            return item ? JSON.parse(item) : initial
        } catch {
            return initial
        }
    })

    const setValue = (value: T) => {
        setStored(value)
        localStorage.setItem(key, JSON.stringify(value))
    }

    return [stored, setValue]
}
```

This hook reads `localStorage` in the `useState` initializer. This works in a client-only app (Vite). In a framework that renders on the server, `localStorage` does not exist on the server. The HTML from the server and the first client render can differ.

React 19.3 adds `browser()` from `react-dom` for this case. It opts a component out of server rendering. The server renders the nearest Suspense fallback.

```tsx
import { use } from 'react'
import { browser } from 'react-dom'

function Preferences() {
    use(browser())
    const [theme, setTheme] = useLocalStorage('theme', 'light')
    // ...
}
```

Wrap `Preferences` in `<Suspense fallback={...}>`. Next.js 16 recommends this pattern, and not `setState` in a mount Effect, for browser-only state such as `localStorage`.

C# alternative would be a wrapper class:

```csharp
public class LocalStorageService<T>
{
    private readonly string _key;
    public T Value { get; set; }
    public void Save() => File.WriteAllText(_key, JsonSerializer.Serialize(Value));
}
```

But the hook integrates seamlessly with React's reactivity — change it, and your component re-renders.

## `useDebounce`

Debouncing delays a value update until after a pause:

```tsx
function useDebounce<T>(value: T, delay: number): T {
    const [debounced, setDebounced] = useState(value)

    useEffect(() => {
        const timer = setTimeout(() => setDebounced(value), delay)
        return () => clearTimeout(timer)
    }, [value, delay])

    return debounced
}
```

C# equivalent would use `CancellationTokenSource`:

```csharp
private CancellationTokenSource? _cts;

public async Task<string> GetDebouncedAsync(string value, int delayMs)
{
    _cts?.Cancel();
    _cts = new CancellationTokenSource();
    await Task.Delay(delayMs, _cts.Token);
    return value;
}
```

The hook version is cleaner because React manages the timer lifecycle.

## Composition

Hooks compose naturally:

```tsx
function SearchBox() {
    const [query, setQuery] = useState('')
    const debouncedQuery = useDebounce(query, 300)
    const results = useFetch<SearchResult[]>(`/api/search?q=${debouncedQuery}`)

    return (
        <>
            <input value={query} onChange={e => setQuery(e.target.value)} />
            <SearchResults state={results} />
        </>
    )
}
```

This would require multiple service classes and manual coordination in C#.

## Exercises

1. Convert `useFetch` from Module 02 into the hooks directory
2. Implement `useLocalStorage` with error handling for corrupted data
3. Implement `useDebounce` with proper cleanup
4. Build a search interface that combines all three hooks
5. Add a "recent searches" feature using `useLocalStorage`

## Project Structure

```
project/
├── src/
│   ├── hooks/
│   │   ├── useFetch.ts
│   │   ├── useLocalStorage.ts
│   │   └── useDebounce.ts
│   ├── main.tsx
│   └── App.tsx
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Sources

- https://react.dev/blog/2026/09/09/react-19-3 — `browser()` from `react-dom` (checked 2026-12-16).
- https://nextjs.org/docs/app/guides/upgrading/version-16 — advice to use `use(browser())` for browser-only state such as `localStorage` (checked 2026-12-16).
