import { useEffect, useState } from 'react'
import { Activity, CheckCircle2, Cpu, RefreshCw, ShieldAlert, Zap } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Chip, Input, Select, Skeleton } from '@/components/ui'
import { useAuthStore, useToastStore, User } from '@/app/store'
import { useTheme } from '@/hooks/useTheme'
import { apiFetch } from '@/lib/api'

interface ProviderInfo {
    available: boolean
    model: string
}

interface ProviderStatusResponse {
    active_provider: 'gemini' | 'groq' | 'mock'
    active_model: string
    active_configured: boolean
    is_mock: boolean
    fallback_provider: string | null
    fallback_active: boolean
    providers: {
        gemini: ProviderInfo
        groq: ProviderInfo
        mock: ProviderInfo
    }
    image_provider: {
        provider: string
        model: string | null
        configured: boolean
        is_mock: boolean
    }
    embedding_provider: {
        provider: string
        model: string
        is_mock: boolean
    }
    observability?: {
        langfuse: {
            enabled: boolean
            configured: boolean
            host: string | null
        }
        prometheus_enabled: boolean
    }
}

interface ProviderTestResponse {
    provider: string
    model: string
    ok: boolean
    is_mock: boolean
    latency_ms: number
    sample: string
}

export default function SettingsPage() {
    const { user, setUser } = useAuthStore()
    const { theme, setTheme } = useTheme()
    const pushToast = useToastStore((s) => s.push)
    const [fullName, setFullName] = useState(user?.full_name || '')
    const [currency, setCurrency] = useState(user?.preferences.default_currency || 'INR')
    const [saving, setSaving] = useState(false)

    const [providerStatus, setProviderStatus] = useState<ProviderStatusResponse | null>(null)
    const [loadingProviders, setLoadingProviders] = useState(true)
    const [selectedProvider, setSelectedProvider] = useState<'gemini' | 'groq' | 'mock'>('mock')
    const [selectedFallback, setSelectedFallback] = useState<'gemini' | 'groq' | 'none'>('none')
    const [switchingProvider, setSwitchingProvider] = useState(false)
    const [testingProvider, setTestingProvider] = useState(false)
    const [testResult, setTestResult] = useState<ProviderTestResponse | null>(null)

    const loadProviderStatus = async () => {
        setLoadingProviders(true)
        try {
            const status = await apiFetch<ProviderStatusResponse>('/providers/status')
            setProviderStatus(status)
            setSelectedProvider(status.active_provider)
            setSelectedFallback(
                status.fallback_provider === 'gemini' || status.fallback_provider === 'groq'
                    ? status.fallback_provider
                    : 'none',
            )
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setLoadingProviders(false)
        }
    }

    useEffect(() => {
        loadProviderStatus()
    }, [])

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

    const handleProviderSelect = async () => {
        setSwitchingProvider(true)
        setTestResult(null)
        try {
            const updated = await apiFetch<ProviderStatusResponse>('/providers/select', {
                method: 'POST',
                body: JSON.stringify({
                    provider: selectedProvider,
                    fallback_provider: selectedFallback,
                }),
            })
            setProviderStatus(updated)
            pushToast(`Active text provider set to ${updated.active_provider}`, 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setSwitchingProvider(false)
        }
    }

    const handleTestConnection = async () => {
        setTestingProvider(true)
        try {
            const res = await apiFetch<ProviderTestResponse>('/providers/test', {
                method: 'POST',
                body: JSON.stringify({ provider: selectedProvider }),
            })
            setTestResult(res)
            pushToast(
                `${res.provider} responded in ${res.latency_ms} ms${res.is_mock ? ' (mock)' : ''}`,
                'success',
            )
        } catch (err) {
            setTestResult(null)
            pushToast((err as Error).message, 'error')
        } finally {
            setTestingProvider(false)
        }
    }

    return (
        <AppShell>
            <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 space-y-6">
                <div>
                    <h1 className="text-4xl font-bold">Settings</h1>
                    <p className="mt-1 text-sm text-[var(--atelier-muted)]">
                        Manage account preferences, AI text providers, and system diagnostics.
                    </p>
                </div>

                <Card elevated className="p-6 space-y-4">
                    <h2 className="text-xl font-semibold">Profile &amp; Preferences</h2>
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

                <Card elevated className="p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                            <Cpu className="h-5 w-5 text-[var(--atelier-primary)]" />
                            <h2 className="text-xl font-semibold">AI Provider Configuration</h2>
                        </div>
                        <Button size="sm" variant="ghost" onClick={loadProviderStatus} disabled={loadingProviders}>
                            <RefreshCw className={`h-4 w-4 ${loadingProviders ? 'animate-spin' : ''}`} />
                            Refresh
                        </Button>
                    </div>

                    {loadingProviders || !providerStatus ? (
                        <div className="space-y-3">
                            <Skeleton className="h-16 w-full" />
                            <Skeleton className="h-24 w-full" />
                        </div>
                    ) : (
                        <>
                            <div className="grid gap-3 sm:grid-cols-2">
                                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4">
                                    <div className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
                                        Active Text Provider
                                    </div>
                                    <div className="mt-1 flex items-center gap-2">
                                        <span className="text-lg font-semibold capitalize">
                                            {providerStatus.active_provider}
                                        </span>
                                        <Chip selected={!providerStatus.is_mock}>
                                            {providerStatus.is_mock ? 'Mock Mode' : 'Live AI'}
                                        </Chip>
                                    </div>
                                    <div className="mt-1 text-xs text-[var(--atelier-muted)]">
                                        Model: <code>{providerStatus.active_model}</code>
                                    </div>
                                </div>

                                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4">
                                    <div className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
                                        Fallback &amp; Status
                                    </div>
                                    <div className="mt-1 flex items-center gap-2">
                                        {providerStatus.active_configured ? (
                                            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                                        ) : (
                                            <ShieldAlert className="h-4 w-4 text-amber-500" />
                                        )}
                                        <span className="text-sm font-medium">
                                            {providerStatus.active_configured ? 'Ready' : 'API key missing'}
                                        </span>
                                    </div>
                                    <div className="mt-1 text-xs text-[var(--atelier-muted)]">
                                        Fallback:{' '}
                                        {providerStatus.fallback_active
                                            ? `${providerStatus.fallback_provider} (active)`
                                            : providerStatus.fallback_provider
                                                ? `${providerStatus.fallback_provider} (inactive)`
                                                : 'Disabled'}
                                    </div>
                                </div>
                            </div>

                            <div className="grid gap-3 sm:grid-cols-3">
                                {(['gemini', 'groq', 'mock'] as const).map((name) => {
                                    const info = providerStatus.providers[name]
                                    return (
                                        <div
                                            key={name}
                                            className="rounded-xl border border-[var(--atelier-border)] p-3 text-sm"
                                        >
                                            <div className="flex items-center justify-between">
                                                <span className="font-semibold capitalize">{name}</span>
                                                <span
                                                    className={`text-xs font-medium ${info.available ? 'text-emerald-600 dark:text-emerald-400' : 'text-[var(--atelier-muted)]'
                                                        }`}
                                                >
                                                    {info.available ? 'Available' : 'Key not set'}
                                                </span>
                                            </div>
                                            <div className="mt-1 truncate text-xs text-[var(--atelier-muted)]">
                                                {info.model}
                                            </div>
                                        </div>
                                    )
                                })}
                            </div>

                            <div className="grid gap-4 sm:grid-cols-2">
                                <Select
                                    label="Text Provider"
                                    value={selectedProvider}
                                    onChange={(e) => setSelectedProvider(e.target.value as 'gemini' | 'groq' | 'mock')}
                                    options={[
                                        {
                                            value: 'gemini',
                                            label: `Gemini (${providerStatus.providers.gemini.available ? 'Configured' : 'Key missing'})`,
                                        },
                                        {
                                            value: 'groq',
                                            label: `Groq Cloud (${providerStatus.providers.groq.available ? 'Configured' : 'Key missing'})`,
                                        },
                                        { value: 'mock', label: 'Mock (Offline Deterministic)' },
                                    ]}
                                />
                                <Select
                                    label="Fallback Provider (Gemini ↔ Groq)"
                                    value={selectedFallback}
                                    onChange={(e) => setSelectedFallback(e.target.value as 'gemini' | 'groq' | 'none')}
                                    options={[
                                        { value: 'none', label: 'Disabled' },
                                        { value: 'gemini', label: 'Gemini' },
                                        { value: 'groq', label: 'Groq Cloud' },
                                    ]}
                                />
                            </div>

                            <div className="flex flex-wrap items-center gap-3">
                                <Button loading={switchingProvider} onClick={handleProviderSelect}>
                                    <Zap className="h-4 w-4" />
                                    Apply Provider Settings
                                </Button>
                                <Button variant="secondary" loading={testingProvider} onClick={handleTestConnection}>
                                    <Activity className="h-4 w-4" />
                                    Test Connection
                                </Button>
                            </div>

                            {testResult && (
                                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] p-4 text-sm">
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                        <span className="font-semibold capitalize">
                                            {testResult.provider} ({testResult.model})
                                        </span>
                                        <Chip selected={!testResult.is_mock}>
                                            {testResult.latency_ms} ms {testResult.is_mock ? '• Mock' : '• Live'}
                                        </Chip>
                                    </div>
                                    <p className="mt-1 text-xs text-[var(--atelier-muted)]">
                                        Response sample: {testResult.sample}
                                    </p>
                                </div>
                            )}

                            {providerStatus.observability && (
                                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4 space-y-2 text-xs">
                                    <div className="font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                                        System Observability &amp; Diagnostics
                                    </div>
                                    <div className="grid gap-2 sm:grid-cols-2">
                                        <div>
                                            <strong>Prometheus Metrics:</strong>{' '}
                                            {providerStatus.observability.prometheus_enabled ? 'Enabled (/metrics)' : 'Disabled'}
                                        </div>
                                        <div>
                                            <strong>Langfuse Tracing:</strong>{' '}
                                            {providerStatus.observability.langfuse.configured
                                                ? `Active (${providerStatus.observability.langfuse.host})`
                                                : providerStatus.observability.langfuse.enabled
                                                    ? 'Enabled (keys missing)'
                                                    : 'Disabled'}
                                        </div>
                                    </div>
                                </div>
                            )}
                        </>
                    )}
                </Card>
            </div>
        </AppShell>
    )
}
