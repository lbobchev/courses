# Module 02: Hooks — useState & useEffect

## Learning Objectives
- Understand `useEffect` as a replacement for lifecycle methods
- Manage loading, success, and error states
- Create custom hooks for data fetching
- Understand the dependency array mental model

## From Lifecycle Methods to Effects

In C# desktop/mobile frameworks, you override lifecycle methods:

```csharp
protected override void OnInitialized()
{
    // componentDidMount equivalent
    LoadData();
}

protected override void OnParametersSet()
{
    // componentDidUpdate equivalent
    ReloadIfNeeded();
}

public void Dispose()
{
    // componentWillUnmount equivalent
    Unsubscribe();
}
```

React replaces all three with `useEffect`:

```tsx
// componentDidMount
useEffect(() => {
    LoadData()
}, [])

// componentDidUpdate (when userId changes)
useEffect(() => {
    ReloadIfNeeded(userId)
}, [userId])

// componentWillUnmount
useEffect(() => {
    Subscribe()
    return () => Unsubscribe()  // cleanup
}, [])
```

## The Dependency Array Mental Model

Forget "lifecycle events." Think **synchronization**:

> `useEffect` synchronizes your component with the outside world (APIs, subscriptions, DOM).

- `[]` — run once when mounted, cleanup on unmount
- `[a, b]` — re-run when `a` or `b` change
- `undefined` — run on every render (rarely needed)

If you find yourself listing dependencies manually, use the `exhaustive-deps` ESLint rule.

## Loading/Error Pattern

A discriminated union type cleanly models async state:

```tsx
type State<T> =
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; error: string }
```

This is analogous to:

```csharp
public class ApiResult<T>
{
    public bool IsLoading { get; set; }
    public T? Data { get; set; }
    public string? Error { get; set; }
}
```

But TypeScript's discriminated unions are safer — you can't access `data` when `status === 'loading'` without a type guard.

## Custom Hook: `useFetch`

Custom hooks are the primary code reuse mechanism in React. Unlike C# where you'd create a service class:

```csharp
public class WeatherService : IWeatherService
{
    public async Task<WeatherData> GetForecastAsync(string city) { ... }
}

// In component:
protected override async Task OnInitializedAsync()
{
    data = await weatherService.GetForecastAsync("London");
}
```

In React, you create a **custom hook** that encapsulates state + effect:

```tsx
function useFetch<T>(url: string): State<T> {
    const [state, setState] = useState<State<T>>({ status: 'loading' })

    useEffect(() => {
        let cancelled = false
        setState({ status: 'loading' })

        fetch(url)
            .then(res => res.json())
            .then(data => {
                if (!cancelled) setState({ status: 'success', data })
            })
            .catch(err => {
                if (!cancelled) setState({ status: 'error', error: err.message })
            })

        return () => { cancelled = true }
    }, [url])

    return state
}
```

The `cancelled` flag ignores a response that arrives after the Effect cleanup ran. This stops an old request from overwriting the state of a new request (a race condition). It also ends work when the component unmounts, like `Dispose`.

React 18 and later do not warn about a state update on an unmounted component. The race condition is the real reason for the flag.

### Lint rule: `set-state-in-effect`

`eslint-plugin-react-hooks` 7 (recommended preset) includes the rule `react-hooks/set-state-in-effect`. The call `setState({ status: 'loading' })` at the start of the Effect above is the pattern that this rule reports (not run in this update). The rule exists because a synchronous state update in an Effect causes an extra render.

For production code, do not write this hook yourself. Use a library that manages server state, or the `use` API with a Suspense-compatible data source. TanStack Query is a common choice. In this module, the hook teaches how Effects work.

## `useEffectEvent` (React 19.2)

Sometimes an Effect must read a value but must not re-run when that value changes. For example, a chat Effect shows a notification in the current theme. A new theme must not reconnect the chat.

```tsx
function ChatRoom({ roomId, theme }: { roomId: string; theme: string }) {
    const onConnected = useEffectEvent(() => {
        showNotification('Connected!', theme)
    })

    useEffect(() => {
        const connection = createConnection(roomId)
        connection.on('connected', () => onConnected())
        connection.connect()
        return () => connection.disconnect()
    }, [roomId])
}
```

- Do not put an Effect Event in the dependency array.
- Declare the Effect Event in the same component or hook as the Effect.
- Use it only for logic that is an event, not to silence the lint rule.
- Update to `eslint-plugin-react-hooks` 6 or later so the linter understands Effect Events.

## `<Activity>` (React 19.2)

`<Activity mode="hidden">` hides the children, unmounts their Effects, and keeps their state. Use it instead of `{isVisible && <Page />}` when you want to keep state, for example form input, when the user leaves a page.

```tsx
<Activity mode={isVisible ? 'visible' : 'hidden'}>
    <Page />
</Activity>
```

The Effect cleanup runs when the mode changes to `hidden`. Write cleanup code for every Effect.

## Open-Meteo API

We'll use the free Open-Meteo API (no key required):

```
GET https://api.open-meteo.com/v1/forecast?latitude=51.5&longitude=-0.12&current_weather=true
```

## Exercises

1. Build a `WeatherDashboard` component that fetches weather for a city
2. Add loading spinner, error message, and data display
3. Add a city selector (dropdown or search input)
4. Refactor fetching into a reusable `useFetch` hook
5. Handle race conditions (rapid city changes)

## Project Structure

```
project/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── WeatherDashboard.tsx
│   └── useFetch.ts
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Sources

- https://react.dev/blog/2025/10/01/react-19-2 — `useEffectEvent`, `<Activity>`, `eslint-plugin-react-hooks` requirement (checked 2026-12-16).
- https://react.dev/blog/2025/10/07/react-compiler-1 — compiler-powered lint rules such as `set-state-in-effect` in `eslint-plugin-react-hooks` (checked 2026-12-16).
- https://nextjs.org/docs/app/guides/upgrading/version-16 — `eslint-config-next@16` uses `eslint-plugin-react-hooks` v7; `react-hooks/set-state-in-effect` is a recommended error (checked 2026-12-16).
- No state update warning on unmounted components in React 18 and later: not confirmed on an official page in this update.
