import { useState, useActionState, useOptimistic } from 'react'
import { useFormStatus } from 'react-dom'
import { z } from 'zod'
import { submitRegistration, RegistrationSchema, type RegistrationData } from './actions'

function SubmitButton() {
  const { pending } = useFormStatus()
  return (
    <button type="submit" disabled={pending}>
      {pending ? 'Saving...' : 'Complete Registration'}
    </button>
  )
}

function Step1({ onNext }: { onNext: (data: Partial<RegistrationData>) => void }) {
  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const name = form.get('name') as string
    const email = form.get('email') as string
    onNext({ name, email })
  }

  return (
    <form onSubmit={handleSubmit}>
      <h3>Step 1: Personal Info</h3>
      <div>
        <label>Name: <input name="name" required /></label>
      </div>
      <div>
        <label>Email: <input name="email" type="email" required /></label>
      </div>
      <button type="submit">Next</button>
    </form>
  )
}

function Step2({ onNext, onBack }: { onNext: (data: Partial<RegistrationData>) => void; onBack: () => void }) {
  function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const password = form.get('password') as string
    onNext({ password })
  }

  return (
    <form onSubmit={handleSubmit}>
      <h3>Step 2: Password</h3>
      <div>
        <label>Password: <input name="password" type="password" required minLength={8} /></label>
      </div>
      <div>
        <button type="button" onClick={onBack}>Back</button>
        <button type="submit">Next</button>
      </div>
    </form>
  )
}

function Step3({ data, onBack }: { data: RegistrationData; onBack: () => void }) {
  const [state, formAction] = useActionState(
    async (_prev: { success: boolean; message: string } | null, _formData: FormData) => {
      return submitRegistration(data)
    },
    null,
  )

  const [optimisticData, setOptimisticData] = useOptimistic(data)

  function handleSubmit(formData: FormData) {
    setOptimisticData(data)
    formAction(formData)
  }

  if (state?.success) {
    return (
      <div>
        <h3>Registration Complete!</h3>
        <p>{state.message}</p>
        <ul>
          <li>Name: {optimisticData.name}</li>
          <li>Email: {optimisticData.email}</li>
        </ul>
      </div>
    )
  }

  return (
    <form action={handleSubmit}>
      <h3>Step 3: Review & Confirm</h3>
      <ul>
        <li>Name: {data.name}</li>
        <li>Email: {data.email}</li>
        <li>Password: {'*'.repeat(data.password.length)}</li>
      </ul>
      {state && !state.success && (
        <p style={{ color: 'red' }}>{state.message}</p>
      )}
      <div>
        <button type="button" onClick={onBack}>Back</button>
        <SubmitButton />
      </div>
    </form>
  )
}

function validateStep(data: Partial<RegistrationData>, step: 1 | 2): string | null {
  try {
    if (step === 1) {
      RegistrationSchema.pick({ name: true, email: true }).parse(data)
    } else {
      RegistrationSchema.pick({ password: true }).parse(data)
    }
    return null
  } catch (err: unknown) {
    if (err instanceof z.ZodError) {
      return err.issues.map(e => e.message).join(', ')
    }
    return 'Validation failed'
  }
}

export default function RegistrationForm() {
  const [step, setStep] = useState(1)
  const [formData, setFormData] = useState<Partial<RegistrationData>>({})
  const [error, setError] = useState<string | null>(null)

  function handleNext(data: Partial<RegistrationData>) {
    const merged = { ...formData, ...data }
    const err = validateStep(merged, step === 1 ? 1 : 2)
    if (err) {
      setError(err)
      return
    }
    setError(null)
    setFormData(merged)
    setStep(s => s + 1)
  }

  function handleBack() {
    setError(null)
    setStep(s => s - 1)
  }

  return (
    <div>
      <h2>Registration</h2>
      {error && <p style={{ color: 'red' }}>{error}</p>}
      {step === 1 && <Step1 onNext={handleNext} />}
      {step === 2 && <Step2 onNext={handleNext} onBack={handleBack} />}
      {step === 3 && <Step3 data={formData as RegistrationData} onBack={handleBack} />}
    </div>
  )
}
