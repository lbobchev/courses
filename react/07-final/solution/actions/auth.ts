'use server'

import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { authenticateUser, createSession, destroySession } from '@/lib/auth'
import { z } from 'zod'

const LoginSchema = z.object({
  email: z.email(),
  password: z.string().min(1),
})

export async function login(formData: FormData): Promise<{ error?: string }> {
  const email = formData.get('email') as string
  const password = formData.get('password') as string

  const parsed = LoginSchema.safeParse({ email, password })
  if (!parsed.success) {
    return { error: 'Invalid email or password format' }
  }

  const user = await authenticateUser(email, password)
  if (!user) {
    return { error: 'Invalid credentials' }
  }

  const session = await createSession(user.id)
  const cookieStore = await cookies()
  cookieStore.set('session', session, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax',
    path: '/',
  })

  redirect('/dashboard')
}

export async function logout() {
  await destroySession()
  redirect('/')
}

const ProfileSchema = z.object({
  name: z.string().min(1, 'Name is required'),
  email: z.email('Invalid email'),
})

export async function updateProfile(formData: FormData): Promise<{ success?: boolean; error?: string }> {
  const name = formData.get('name') as string
  const email = formData.get('email') as string

  const parsed = ProfileSchema.safeParse({ name, email })
  if (!parsed.success) {
    return { error: parsed.error.issues.map(e => e.message).join(', ') }
  }

  await new Promise(resolve => setTimeout(resolve, 500))
  return { success: true }
}
