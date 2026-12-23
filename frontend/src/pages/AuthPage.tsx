import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Input } from '@/components/ui'
import { apiFetch, ApiError } from '@/lib/api'
import { useAuthStore, useToastStore, User } from '@/app/store'

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
})

const registerSchema = loginSchema.extend({
  full_name: z.string().min(2, 'Enter your full name'),
})

type FormValues = z.infer<typeof registerSchema>

interface AuthResponse {
  access_token: string
  user: User
}

export default function AuthPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [serverError, setServerError] = useState('')
  const navigate = useNavigate()
  const setAuth = useAuthStore((s) => s.setAuth)
  const pushToast = useToastStore((s) => s.push)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(mode === 'login' ? loginSchema : registerSchema) as never,
    defaultValues: { email: '', password: '', full_name: '' },
  })

  const onSubmit = async (values: FormValues) => {
    setServerError('')
    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/register'
      const body =
        mode === 'login'
          ? { email: values.email, password: values.password }
          : { email: values.email, password: values.password, full_name: values.full_name }

      const data = await apiFetch<AuthResponse>(endpoint, {
        method: 'POST',
        body: JSON.stringify(body),
      })
      setAuth(data.access_token, data.user)
      pushToast(`Welcome back, ${data.user.full_name}`, 'success')
      navigate('/dashboard')
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : 'Authentication failed')
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-md px-4 py-14">
        <Card elevated className="p-8">
          <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)] mb-2">
            {mode === 'login' ? 'Sign in' : 'Create account'}
          </p>
          <h2 className="text-3xl font-bold mb-6">
            {mode === 'login' ? 'Enter your studio' : 'Open your studio'}
          </h2>

          {serverError && (
            <div className="mb-4 rounded-lg border border-red-600/40 bg-red-600/10 px-3.5 py-2.5 text-sm text-red-600">
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {mode === 'register' && (
              <Input
                label="Full name"
                placeholder="Aarav Mehta"
                error={errors.full_name?.message}
                {...register('full_name')}
              />
            )}
            <Input
              label="Email"
              type="email"
              placeholder="founder@company.com"
              error={errors.email?.message}
              {...register('email')}
            />
            <Input
              label="Password"
              type="password"
              placeholder="Minimum 8 characters"
              error={errors.password?.message}
              {...register('password')}
            />

            <Button type="submit" loading={isSubmitting} className="w-full mt-2">
              {mode === 'login' ? 'Sign in' : 'Create account'}
            </Button>
          </form>

          <div className="mt-6 border-t border-[var(--atelier-border)] pt-4 text-center text-sm text-[var(--atelier-muted)]">
            {mode === 'login' ? 'New to Atelier?' : 'Already have an account?'}{' '}
            <button
              type="button"
              onClick={() => {
                setServerError('')
                setMode(mode === 'login' ? 'register' : 'login')
              }}
              className="font-medium text-[var(--atelier-primary)] hover:underline cursor-pointer"
            >
              {mode === 'login' ? 'Create an account' : 'Sign in'}
            </button>
          </div>
        </Card>
      </div>
    </AppShell>
  )
}
