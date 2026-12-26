import { useEffect, useState } from 'react'
import { Download, Search, ShieldCheck } from 'lucide-react'
import { Button, Card, Input } from '@/components/ui'
import { useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface CompetitorReport {
    competitor_name: string
    supplied_facts: string[]
    retrieved_website_info?: string | null
    marketing_message: string
    target_audience: string
    brand_positioning: string
    advertising_tone: string
    visual_design: string
    unique_selling_proposition: string
    cta_strategy: string
    promotional_offers: string
    swot: {
        strengths: string[]
        weaknesses: string[]
        opportunities: string[]
        threats: string[]
    }
    comparison_table: { dimension: string; your_campaign: string; competitor: string; gap_note: string }[]
    differentiation_recommendations: string[]
    suggested_campaign_improvements: string[]
    epistemic_note: string
}

interface CompetitorAnalysisItem {
    id: string
    competitor_name: string
    provider: string
    is_mock: boolean
    report: CompetitorReport
    created_at: string
}

export function CompetitorAnalysisStudio({ campaignId }: { campaignId?: string }) {
    const pushToast = useToastStore((s) => s.push)
    const [competitorName, setCompetitorName] = useState('')
    const [productDescription, setProductDescription] = useState('')
    const [adText, setAdText] = useState('')
    const [marketingInfo, setMarketingInfo] = useState('')
    const [websiteUrl, setWebsiteUrl] = useState('')
    const [analyzing, setAnalyzing] = useState(false)
    const [reports, setReports] = useState<CompetitorAnalysisItem[]>([])
    const [activeReport, setActiveReport] = useState<CompetitorAnalysisItem | null>(null)

    const loadReports = async () => {
        try {
            const qs = campaignId ? `?campaign_id=${campaignId}` : ''
            const list = await apiFetch<CompetitorAnalysisItem[]>(`/competitors/${qs}`)
            setReports(list)
            if (list.length > 0 && !activeReport) setActiveReport(list[0])
        } catch {
            // non-blocking
        }
    }

    useEffect(() => {
        loadReports()
    }, [campaignId])

    const handleAnalyze = async () => {
        if (!competitorName.trim()) {
            pushToast('Enter a competitor brand name.', 'error')
            return
        }
        setAnalyzing(true)
        try {
            const res = await apiFetch<CompetitorAnalysisItem>('/competitors/analyze', {
                method: 'POST',
                body: JSON.stringify({
                    campaign_id: campaignId,
                    competitor_name: competitorName,
                    product_description: productDescription,
                    ad_text: adText,
                    marketing_info: marketingInfo,
                    website_url: websiteUrl || null,
                }),
            })
            setActiveReport(res)
            await loadReports()
            pushToast('Competitor analysis generated', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setAnalyzing(false)
        }
    }

    const exportReport = () => {
        if (!activeReport) return
        const blob = new Blob([JSON.stringify(activeReport, null, 2)], { type: 'application/json' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `competitor-${activeReport.competitor_name.toLowerCase().replace(/\s+/g, '-')}.json`
        a.click()
        URL.revokeObjectURL(url)
    }

    return (
        <div className="space-y-6">
            <Card elevated className="p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                        <Search className="h-5 w-5 text-[var(--atelier-primary)]" />
                        <h3 className="text-xl font-semibold">Competitor Advertisement Analysis</h3>
                    </div>
                    <span className="text-xs text-[var(--atelier-muted)]">
                        SSRF-Protected URL Import • Facts Separated from AI Interpretations
                    </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                    <Input
                        label="Competitor Brand Name"
                        value={competitorName}
                        onChange={(e) => setCompetitorName(e.target.value)}
                        placeholder="e.g., Heritage Craft Co."
                    />
                    <Input
                        label="Public Website URL (Optional)"
                        value={websiteUrl}
                        onChange={(e) => setWebsiteUrl(e.target.value)}
                        placeholder="https://example.com"
                    />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                    <textarea
                        rows={3}
                        value={productDescription}
                        onChange={(e) => setProductDescription(e.target.value)}
                        placeholder="Competitor product description..."
                        className="w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-2.5 text-sm"
                    />
                    <textarea
                        rows={3}
                        value={adText}
                        onChange={(e) => setAdText(e.target.value)}
                        placeholder="Competitor advertisement copy / headline / CTA..."
                        className="w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-2.5 text-sm"
                    />
                </div>

                <Input
                    label="Additional Marketing Notes (Optional)"
                    value={marketingInfo}
                    onChange={(e) => setMarketingInfo(e.target.value)}
                    placeholder="Observed channels, seasonal offers, or positioning notes..."
                />

                <Button onClick={handleAnalyze} loading={analyzing}>
                    <Search className="h-4 w-4" /> Analyze Competitor
                </Button>

                {reports.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-2">
                        {reports.map((r) => (
                            <button
                                key={r.id}
                                type="button"
                                onClick={() => setActiveReport(r)}
                                className={`rounded-full px-3 py-1 text-xs border cursor-pointer ${activeReport?.id === r.id
                                        ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-transparent'
                                        : 'border-[var(--atelier-border)]'
                                    }`}
                            >
                                {r.competitor_name}
                            </button>
                        ))}
                    </div>
                )}
            </Card>

            {activeReport && (
                <Card elevated className="p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--atelier-border)] pb-3">
                        <div>
                            <h4 className="text-xl font-semibold">{activeReport.competitor_name}</h4>
                            <p className="text-xs text-[var(--atelier-muted)] flex items-center gap-1">
                                <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
                                {activeReport.report.epistemic_note}
                            </p>
                        </div>
                        <Button size="sm" variant="secondary" onClick={exportReport}>
                            <Download className="h-3.5 w-3.5" /> Export JSON
                        </Button>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                        {(['strengths', 'weaknesses', 'opportunities', 'threats'] as const).map((k) => (
                            <div key={k} className="rounded-xl border border-[var(--atelier-border)] p-3 space-y-1">
                                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-primary)]">
                                    {k}
                                </div>
                                {(activeReport.report.swot[k] || []).map((item, i) => (
                                    <p key={i} className="text-xs">• {item}</p>
                                ))}
                            </div>
                        ))}
                    </div>

                    {activeReport.report.comparison_table.length > 0 && (
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs">
                                <thead>
                                    <tr className="border-b border-[var(--atelier-border)] uppercase text-[var(--atelier-muted)]">
                                        <th className="py-2 pr-3">Dimension</th>
                                        <th className="py-2 pr-3">Your Campaign</th>
                                        <th className="py-2 pr-3">Competitor</th>
                                        <th className="py-2">Gap &amp; Opportunity</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {activeReport.report.comparison_table.map((row, i) => (
                                        <tr key={i} className="border-b border-[var(--atelier-border)]/50">
                                            <td className="py-2 pr-3 font-semibold">{row.dimension}</td>
                                            <td className="py-2 pr-3">{row.your_campaign}</td>
                                            <td className="py-2 pr-3">{row.competitor}</td>
                                            <td className="py-2 text-[var(--atelier-primary)]">{row.gap_note}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}

                    <div className="rounded-xl bg-[var(--atelier-bg)] p-4 space-y-1.5 text-xs">
                        <h5 className="font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                            Differentiation Recommendations
                        </h5>
                        {activeReport.report.differentiation_recommendations.map((rec, i) => (
                            <p key={i}>• {rec}</p>
                        ))}
                    </div>
                </Card>
            )}
        </div>
    )
}

