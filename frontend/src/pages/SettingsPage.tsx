import { useState } from 'react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Input, Select } from '@/components/ui'
import { useAuthStore, useToastStore, User } from '@/app/store'
import { useTheme } from '@/hooks/useTheme'
import { apiFetch } from '@/lib/api'

export default function SettingsPage() {
  const { user, setUser } = useAuthStore()
  const { theme, setTheme } = useTheme()
  const pushToast = useToastStore((s) => s.push)
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [currency, setCurrency] = useState(user?.preferences.default_currency || 'INR')
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    setSaving(true)
    try {
      const updated = await apiFetch<User>('/auth/me', {
        method: 'PATCH',
        body: JSON.stringify({
          full_name: fullName,
          preferences: { theme, default_currency: currency },
        }),
      })
      setUser(updated)
      pushToast('Settings saved', 'success')
    } catch (err) {
      pushToast((err as Error).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6 space-y-6">
        <h1 className="text-4xl font-bold">Settings</h1>
        <Card elevated className="p-6 space-y-4">
          <Input label="Full Name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          <Select
            label="Theme"
            value={theme}
            onChange={(e) => setTheme(e.target.value as 'light' | 'dark')}
            options={[
              { value: 'light', label: 'Light — Warm Parchment' },
              { value: 'dark', label: 'Dark — Charcoal & Gold' },
            ]}
          />
          <Select
            label="Default Currency"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            options={[
              { value: 'INR', label: 'INR (₹)' },
              { value: 'USD', label: 'USD ($)' },
              { value: 'EUR', label: 'EUR (€)' },
            ]}
          />
          <Button loading={saving} onClick={handleSave}>
            Save Preferences
          </Button>
        </Card>
      </div>
    </AppShell>
  )
}
