import { useEffect, useState } from 'react'
import { BarChart3, Download, FlaskConical, Plus, Sparkles, Upload } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface VariantKPIs {
    impressions: number
    clicks: number
    conversions: number
    spend: number
    revenue: number
    ctr: number
    cpc: number
    cpm: number
    cpa: number
    conversion_rate: number
    roas: number
    roi: number
}

interface ExperimentItem {
    id: string
    name: string
    platform: string
    target_audience: string
    duration_days: number
    variants: {
        A?: { headline: string; description: string; cta: string }
        B?: { headline: string; description: string; cta: string }
    }
    kpis: { A: VariantKPIs; B: VariantKPIs }
    significance: {
        ctr: { sufficient_sample: boolean; statistically_significant: boolean; confidence_pct: number; winner: string; note: string }
        conversion: { sufficient_sample: boolean; statistically_significant: boolean; confidence_pct: number; winner: string; note: string }
    }
    analysis?: {
        performance_summary: string
        winning_recommendation: string
        budget_optimization: string[]
        limitations: string[]
    }
}

export function ABTestingStudio({ campaignId }: { campaignId?: string }) {
    const pushToast = useToastStore((s) => s.push)
    const [experiments, setExperiments] = useState<ExperimentItem[]>([])
    const [activeExp, setActiveExp] = useState<ExperimentItem | null>(null)

    const [name, setName] = useState('Headline & CTA Split Test')
    const [platform, setPlatform] = useState('Instagram')
    const [headlineA, setHeadlineA] = useState('Crafted for Everyday Rituals')
    const [ctaA, setCtaA] = useState('Shop Now')
    const [headlineB, setHeadlineB] = useState('Upgrade Your Morning Ritual')
    const [ctaB, setCtaB] = useState('Explore Collection')
    const [creating, setCreating] = useState(false)

    const [metricVariant, setMetricVariant] = useState<'A' | 'B'>('A')
    const [impressions, setImpressions] = useState(1000)
    const [clicks, setClicks] = useState(45)
    const [conversions, setConversions] = useState(6)
    const [spend, setSpend] = useState(1500)
    const [revenue, setRevenue] = useState(4800)
    const [analyzing, setAnalyzing] = useState(false)

    const loadExperiments = async () => {
        try {
            const qs = campaignId ? `?campaign_id=${campaignId}` : ''
            const list = await apiFetch<ExperimentItem[]>(`/experiments/${qs}`)
            setExperiments(list)
            if (list.length > 0 && !activeExp) setActiveExp(list[0])
        } catch {
            // non-blocking
        }
    }

    useEffect(() => {
        loadExperiments()
    }, [campaignId])

    const handleCreate = async () => {
        setCreating(true)
        try {
            const created = await apiFetch<ExperimentItem>('/experiments/', {
                method: 'POST',
                body: JSON.stringify({
                    campaign_id: campaignId,
                    name,
                    platform,
                    variant_a: { headline: headlineA, description: '', cta: ctaA },
                    variant_b: { headline: headlineB, description: '', cta: ctaB },
                }),
            })
            setActiveExp(created)
            await loadExperiments()
            pushToast('A/B experiment created', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setCreating(false)
        }
    }

    const handleAddMetric = async () => {
        if (!activeExp) return
        try {
            const updated = await apiFetch<ExperimentItem>(`/experiments/${activeExp.id}/metrics`, {
                method: 'POST',
                body: JSON.stringify({
                    variant: metricVariant,
                    impressions,
                    clicks,
                    conversions,
                    spend,
                    revenue,
                    data_source: 'recorded',
                }),
            })
            setActiveExp(updated)
            await loadExperiments()
            pushToast(`Recorded metrics for Variant ${metricVariant}`, 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const handleCsvUpload = async (file: File) => {
        if (!activeExp) return
        const text = await file.text()
        try {
            const updated = await apiFetch<ExperimentItem>(`/experiments/${activeExp.id}/metrics/import-csv`, {
                method: 'POST',
                body: JSON.stringify({ csv_text: text }),
            })
            setActiveExp(updated)
            await loadExperiments()
            pushToast('CSV metrics imported', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const handleAnalyze = async () => {
        if (!activeExp) return
        setAnalyzing(true)
        try {
            const updated = await apiFetch<ExperimentItem>(`/experiments/${activeExp.id}/analyze`, {
                method: 'POST',
            })
            setActiveExp(updated)
            await loadExperiments()
            pushToast('Experiment analysis complete', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setAnalyzing(false)
        }
    }

    const exportExperiment = () => {
        if (!activeExp) return
        const blob = new Blob([JSON.stringify(activeExp, null, 2)], { type: 'application/json' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `ab-experiment-${activeExp.id}.json`
        a.click()
        URL.revokeObjectURL(url)
    }

    return (
        <div className="space-y-6">
            <Card elevated className="p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                        <FlaskConical className="h-5 w-5 text-[var(--atelier-primary)]" />
                        <h3 className="text-xl font-semibold">A/B Testing &amp; Performance Lab</h3>
                    </div>
                    <span className="text-xs text-[var(--atelier-muted)]">
                        Two-Proportion Z-Test • Actual Recorded &amp; CSV Metrics Only
                    </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                    <Input label="Experiment Name" value={name} onChange={(e) => setName(e.target.value)} />
                    <Select
                        label="Platform"
                        value={platform}
                        onChange={(e) => setPlatform(e.target.value)}
                        options={[
                            { value: 'Instagram', label: 'Instagram' },
                            { value: 'Facebook', label: 'Facebook' },
                            { value: 'LinkedIn', label: 'LinkedIn' },
                            { value: 'Google Ads', label: 'Google Ads' },
                        ]}
                    />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                    <div className="rounded-xl border border-[var(--atelier-border)] p-3 space-y-2">
                        <div className="text-xs font-semibold uppercase text-[var(--atelier-primary)]">Variant A</div>
                        <Input label="Headline A" value={headlineA} onChange={(e) => setHeadlineA(e.target.value)} />
                        <Input label="CTA A" value={ctaA} onChange={(e) => setCtaA(e.target.value)} />
                    </div>
                    <div className="rounded-xl border border-[var(--atelier-border)] p-3 space-y-2">
                        <div className="text-xs font-semibold uppercase text-[var(--atelier-primary)]">Variant B</div>
                        <Input label="Headline B" value={headlineB} onChange={(e) => setHeadlineB(e.target.value)} />
                        <Input label="CTA B" value={ctaB} onChange={(e) => setCtaB(e.target.value)} />
                    </div>
                </div>

                <Button onClick={handleCreate} loading={creating}>
                    <Plus className="h-4 w-4" /> Create A/B Experiment
                </Button>

                {experiments.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-2">
                        {experiments.map((exp) => (
                            <button
                                key={exp.id}
                                type="button"
                                onClick={() => setActiveExp(exp)}
                                className={`rounded-full px-3 py-1 text-xs border cursor-pointer ${activeExp?.id === exp.id
                                    ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-transparent'
                                    : 'border-[var(--atelier-border)]'
                                    }`}
                            >
                                {exp.name}
                            </button>
                        ))}
                    </div>
                )}
            </Card>

            {activeExp && (
                <Card elevated className="p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                            <h4 className="text-lg font-semibold">{activeExp.name} ({activeExp.platform})</h4>
                            <p className="text-xs text-[var(--atelier-muted)]">{activeExp.significance.ctr.note}</p>
                        </div>
                        <div className="flex gap-2">
                            <Button size="sm" variant="secondary" onClick={exportExperiment}>
                                <Download className="h-3.5 w-3.5" /> Export
                            </Button>
                            <Button size="sm" onClick={handleAnalyze} loading={analyzing}>
                                <Sparkles className="h-3.5 w-3.5" /> AI Analyze
                            </Button>
                        </div>
                    </div>

                    <div className="grid gap-4 md:grid-cols-2">
                        {(['A', 'B'] as const).map((label) => {
                            const k = activeExp.kpis[label]
                            return (
                                <div key={label} className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
                                    <div className="flex items-center justify-between">
                                        <span className="font-semibold">Variant {label}</span>
                                        <span className="text-xs text-[var(--atelier-muted)]">
                                            {activeExp.variants[label]?.headline}
                                        </span>
                                    </div>
                                    <div className="grid grid-cols-3 gap-2 text-xs">
                                        <div>CTR: <strong>{k.ctr}%</strong></div>
                                        <div>Conv Rate: <strong>{k.conversion_rate}%</strong></div>
                                        <div>ROAS: <strong>{k.roas}x</strong></div>
                                        <div>CPC: <strong>{k.cpc}</strong></div>
                                        <div>CPA: <strong>{k.cpa}</strong></div>
                                        <div>ROI: <strong>{k.roi}%</strong></div>
                                    </div>
                                </div>
                            )
                        })}
                    </div>

                    <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4 space-y-3">
                        <div className="flex items-center justify-between">
                            <span className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)] flex items-center gap-1.5">
                                <BarChart3 className="h-4 w-4" /> Record Performance Metrics
                            </span>
                            <label className="inline-flex items-center gap-1.5 text-xs text-[var(--atelier-primary)] cursor-pointer hover:underline">
                                <Upload className="h-3.5 w-3.5" /> Import CSV
                                <input
                                    type="file"
                                    accept=".csv,text/csv"
                                    className="hidden"
                                    onChange={(e) => {
                                        const f = e.target.files?.[0]
                                        if (f) handleCsvUpload(f)
                                    }}
                                />
                            </label>
                        </div>
                        <div className="grid gap-2 sm:grid-cols-6">
                            <Select
                                label="Variant"
                                value={metricVariant}
                                onChange={(e) => setMetricVariant(e.target.value as 'A' | 'B')}
                                options={[{ value: 'A', label: 'Variant A' }, { value: 'B', label: 'Variant B' }]}
                            />
                            <Input label="Impressions" type="number" value={impressions} onChange={(e) => setImpressions(Number(e.target.value))} />
                            <Input label="Clicks" type="number" value={clicks} onChange={(e) => setClicks(Number(e.target.value))} />
                            <Input label="Conversions" type="number" value={conversions} onChange={(e) => setConversions(Number(e.target.value))} />
                            <Input label="Spend" type="number" value={spend} onChange={(e) => setSpend(Number(e.target.value))} />
                            <Input label="Revenue" type="number" value={revenue} onChange={(e) => setRevenue(Number(e.target.value))} />
                        </div>
                        <Button size="sm" onClick={handleAddMetric}>
                            Save Metrics
                        </Button>
                    </div>

                    {activeExp.analysis && (
                        <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2 text-xs">
                            <div className="font-semibold text-sm">
                                Recommendation: {activeExp.analysis.winning_recommendation}
                            </div>
                            <p>{activeExp.analysis.performance_summary}</p>
                            {activeExp.analysis.budget_optimization.map((b, i) => (
                                <p key={i} className="text-[var(--atelier-primary)]">• {b}</p>
                            ))}
                            {activeExp.analysis.limitations.map((l, i) => (
                                <p key={i} className="text-[var(--atelier-muted)]">Limitation: {l}</p>
                            ))}
                        </div>
                    )}
                </Card>
            )}
        </div>
    )
}

