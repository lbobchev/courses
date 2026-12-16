import { z } from 'zod'

export interface RegistrationData {
  name: string
  email: string
  password: string
}

export const RegistrationSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100, 'Name is too long'),
  email: z.email('Invalid email address'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[0-9]/, 'Password must contain at least one number'),
})

export async function submitRegistration(data: RegistrationData): Promise<{ success: boolean; message: string }> {
  await new Promise(resolve => setTimeout(resolve, 1500))

  const parsed = RegistrationSchema.safeParse(data)
  if (!parsed.success) {
    const errors = parsed.error.issues.map(e => e.message).join(', ')
    return { success: false, message: errors }
  }

  if (data.email === 'taken@example.com') {
    return { success: false, message: 'This email is already registered.' }
  }

  return { success: true, message: 'Registration successful! Welcome aboard.' }
}
