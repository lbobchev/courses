import { useActionState, useOptimistic } from 'react'
import { useFormStatus } from 'react-dom'
import { submitRegistration, type RegistrationData } from './actions'

// TODO: Implement SubmitButton using useFormStatus
// - Show "Saving..." when pending
// - Disable button when pending

// TODO: Implement multi-step RegistrationForm
// - Step 1: Name and Email
// - Step 2: Password
// - Step 3: Review all fields and submit
// - Use useActionState for form submission state
// - Use useOptimistic for showing submitted data immediately
// - Use uncontrolled inputs with name attributes
// - Validate with Zod before submission

export default function RegistrationForm() {
  // TODO: Implement
  return (
    <div>
      <h2>Registration</h2>
      {/* TODO: Multi-step form */}
    </div>
  )
}
