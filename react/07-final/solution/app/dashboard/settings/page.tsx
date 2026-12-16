'use client'

import { useActionState } from 'react'
import { useFormStatus } from 'react-dom'
import { updateProfile } from '@/actions/auth'

function SaveButton() {
  const { pending } = useFormStatus()
  return (
    <button type="submit" disabled={pending} style={{
      padding: '0.75rem 2rem',
      background: pending ? '#999' : '#0070f3',
      color: '#fff',
      border: 'none',
      borderRadius: '8px',
      fontSize: '1rem',
      cursor: pending ? 'not-allowed' : 'pointer',
    }}>
      {pending ? 'Saving...' : 'Save Changes'}
    </button>
  )
}

export default function SettingsPage() {
  const [state, formAction] = useActionState(
    async (_prev: { success?: boolean; error?: string } | null, formData: FormData) => {
      return updateProfile(formData)
    },
    null,
  )

  return (
    <div>
      <h1>Settings</h1>
      <div style={{ background: '#fff', padding: '2rem', borderRadius: '8px', boxShadow: '0 2px 4px rgba(0,0,0,0.1)', maxWidth: '500px' }}>
        <form action={formAction}>
          <h2>Profile</h2>
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Name</label>
            <input
              name="name"
              required
              style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ccc', boxSizing: 'border-box' }}
            />
          </div>
          <div style={{ marginBottom: '1rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>Email</label>
            <input
              name="email"
              type="email"
              required
              style={{ width: '100%', padding: '0.5rem', borderRadius: '4px', border: '1px solid #ccc', boxSizing: 'border-box' }}
            />
          </div>
          {state?.error && <p style={{ color: 'red' }}>{state.error}</p>}
          {state?.success && <p style={{ color: 'green' }}>Profile updated successfully!</p>}
          <SaveButton />
        </form>
      </div>
    </div>
  )
}
