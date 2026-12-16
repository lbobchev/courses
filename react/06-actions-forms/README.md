# Module 06: React 19 Actions & Forms

## Learning Objectives
- Use `<form action={fn}>` for form-level actions
- Track form state with `useActionState`
- Show pending state with `useFormStatus`
- Implement optimistic updates with `useOptimistic`
- Validate forms with Zod

## Forms Before React 19

Before React 19, forms required manual `onSubmit` handlers and local state:

```tsx
function OldForm() {
    const [name, setName] = useState('')
    const [error, setError] = useState('')
    const [pending, setPending] = useState(false)

    const handleSubmit = async (e: FormEvent) => {
        e.preventDefault()
        setPending(true)
        try {
            await submitToApi(name)
        } catch (err) {
            setError(err.message)
        } finally {
            setPending(false)
        }
    }
}
```

## `<form action={fn}>` — React 19 Actions

React 19 introduces form-level actions — a function passed to the `action` prop:

```tsx
async function submitName(formData: FormData) {
    const name = formData.get('name')
    await submitToApi(name)
}

function Form() {
    return (
        <form action={submitName}>
            <input name="name" required />
            <button type="submit">Submit</button>
        </form>
    )
}
```

The `FormData` API is like reading `Request.Form` in ASP.NET:

```csharp
public async Task<IActionResult> Submit(IFormCollection form)
{
    var name = form["name"];
    await SubmitToApi(name);
}
```

## `useActionState` — Form State + Pending

`useActionState` combines form submission logic with state tracking:

```tsx
const [state, formAction, pending] = useActionState(
    async (prevState: State, formData: FormData) => {
        const name = formData.get('name')
        if (!name) return { error: 'Name is required' }
        await submitToApi(name)
        return { success: true }
    },
    { error: null, success: false }
)
```

This replaces the manual `useState` + `useEffect` pattern. The action receives the previous state for accumulator patterns.

## `useFormStatus` — Child Reads Parent Form

A child component can read its parent form's pending status:

```tsx
import { useFormStatus } from 'react-dom'

function SubmitButton() {
    const { pending } = useFormStatus()
    return <button disabled={pending}>{pending ? 'Saving...' : 'Save'}</button>
}
```

`useFormStatus` comes from `react-dom`, not from `react`. The other hooks in this module come from `react`.

Call it in a child of the `<form>`. If you call it in the component that renders the `<form>`, `pending` is always `false`.

No prop drilling needed. Like `[CascadingParameter]` in Blazor, but specific to forms.

## `useOptimistic` — Optimistic UI

Show the expected result before the server confirms:

```tsx
function MessageList({ messages, sendMessage }: Props) {
    const [optimisticMessages, addOptimistic] = useOptimistic(
        messages,
        (state, newMessage: string) => [...state, { text: newMessage, pending: true }]
    )

    async function formAction(formData: FormData) {
        const text = formData.get('message') as string
        addOptimistic(text)
        await sendMessage(text)  // may fail — revert on error
    }
}
```

## Validation with Zod

C# uses data annotations:

```csharp
public class RegisterRequest
{
    [Required, StringLength(100)]
    public string Name { get; set; }

    [Required, EmailAddress]
    public string Email { get; set; }

    [Required, MinLength(8)]
    public string Password { get; set; }
}
```

Zod achieves the same with a schema:

```tsx
import { z } from 'zod'

const RegisterSchema = z.object({
    name: z.string().min(1, 'Name is required').max(100),
    email: z.email('Invalid email'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
})
```

This module uses Zod 4. These changes from Zod 3 matter for forms:

- Format checks are top-level functions: `z.email()`, `z.uuid()`, `z.url()`. The method form `z.string().email()` still works but is deprecated.
- `ZodError.errors` does not exist. Use `error.issues`.
- `error.flatten()`, `error.format()`, and `error.formErrors` are deprecated or removed. Use `z.treeifyError(error)`.
- The `error` option replaces `message`, `invalid_type_error`, and `required_error`. It can be a string or a function:

```tsx
z.string({
    error: issue => (issue.input === undefined ? 'This field is required' : 'Not a string'),
})
```

- `.default()` returns the default value as it is, and the value must match the output type. Use `.prefault()` for the Zod 3 behavior.
- `z.object({...}).strict()` is deprecated. Use `z.strictObject({...})`.

Validate on the server too. A client check is not a security control.

## Controlled vs Uncontrolled Inputs

| Controlled | Uncontrolled |
|---|---|
| `value` + `onChange` state | `ref` or `name` attribute |
| Every keystroke re-renders | FormData on submit |
| Better for instant validation | Better for large forms |
| More boilerplate | Less code |

React 19 encourages **uncontrolled inputs with `name` attributes** since `FormData` handles reading values.

After a successful Action, React resets an uncontrolled form. To reset the form yourself, call `requestFormReset`. React 19.3 fires the `onReset` event when React resets a form after a Server Action. A `submit` event now includes the `submitter`.

## Exercises

1. Build a multi-step registration form (step 1: name/email, step 2: password, step 3: review)
2. Validate each step with Zod
3. Use `useActionState` for form submission
4. Use `useFormStatus` for submit button loading state
5. Use `useOptimistic` for a "preview" of submitted data
6. Handle server errors gracefully

## Project Structure

```
project/
├── src/
│   ├── actions.ts
│   ├── RegistrationForm.tsx
│   ├── App.tsx
│   ├── main.tsx
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Sources

- https://react.dev/blog/2024/12/05/react-19 — `useActionState`, `useOptimistic`, `useFormStatus` from `react-dom`, form reset (checked 2026-12-16).
- https://react.dev/reference/react-dom/hooks/useFormStatus — import from `react-dom`; call in a child of the form (checked 2026-12-16).
- https://react.dev/blog/2026/09/09/react-19-3 — `onReset` after a Server Action, `submitter` in `submit` events (checked 2026-12-16).
- https://zod.dev/v4/changelog — Zod 4 breaking changes: `error` option, `z.email()`, `.issues`, `z.treeifyError()`, `.default()`, `z.strictObject()` (checked 2026-12-16).
