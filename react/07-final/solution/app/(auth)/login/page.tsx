'use client'

import { useActionState } from 'react'
import { useFormStatus } from 'react-dom'
import { login } from '@/actions/auth'

function LoginButton() {
  const { pending } = useFormStatus()
  return (
    <button type="submit" disabled={pending} style={{
      width: '100%',
      padding: '0.75rem',
      background: pending ? '#999' : '#0070f3',
      color: '#fff',
      border: 'none',
      borderRadius: '8px',
      fontSize: '1rem',
      fontWeight: 'bold',
      cursor: pending ? 'not-allowed' : 'pointer',
    }}>
      {pending ? 'Logging in...' : 'Login'}
    </button>
  )
}

export default function LoginPage() {
  const [state, formAction] = useActionState(
    async (_prev: { error?: string } | null, formData: FormData) => {
      return login(formData)
    },
    null,
  )

  return (
    <div>
      <h1 style={{ textAlign: 'center', marginBottom: '2rem' }}>Login</h1>
      <form action={formAction}>
        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
            Email
          </label>
          <input
            name="email"
            type="email"
            required
            style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ccc', boxSizing: 'border-box' }}
          />
        </div>
        <div style={{ marginBottom: '1rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
            Password
          </label>
          <input
            name="password"
            type="password"
            required
            style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ccc', boxSizing: 'border-box' }}
          />
        </div>
        {state?.error && (
          <p style={{ color: 'red', marginBottom: '1rem' }}>{state.error}</p>
        )}
        <LoginButton />
      </form>
    </div>
  )
}
