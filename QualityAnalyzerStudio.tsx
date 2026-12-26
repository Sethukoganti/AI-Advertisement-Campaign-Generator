import { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Gauge, Sparkles, Wand2 } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface QualityReport {
    overall_score: number
    category_scores: Record<string, number>
    strengths: string[]
    weaknesses: string[]
    improvement_suggestions: string[]
    potential_misleading_claims: string[]
    accessibility_issues: string[]
    suggested_headline_improvements: string[]
    suggested_cta_improvements: string[]
    disclaimer: string
}

interface EvaluationItem {
    id: string
    headline: string
    platform: string
    provider: string
    is_mock: boolean
    report: QualityReport
    created_at: string
}

interface ImprovementProposal {
    improved_headline: string
    improved_subheadline: string
    improved_cta: string
    improved_body: string
    rationale: string
}

interface QualityAnalyzerStudioProps {
    campaignId: string
    defaultHeadline: string
    defaultBody: string
    defaultCta?: string
    onApplyImprovement?: (proposal: ImprovementProposal) => void
}

function RadarChart({ scores }: { scores: Record<string, number> }) {
    const entries = Object.entries(scores)
    const n = entries.length || 1
    const cx = 130
    const cy = 130
    const r = 90

    const points = entries
        .map(([, val], idx) => {
            const angle = (Math.PI * 2 * idx) / n - Math.PI / 2
            const dist = (Math.max(0, Math.min(100, val)) / 100) * r
            return `${cx + dist * Math.cos(angle)},${cy + dist * Math.sin(angle)}`
        })
        .join(' ')

    return (
        <svg viewBox="0 0 260 260" className="w-full max-w-[260px] mx-auto">
            {[0.25, 0.5, 0.75, 1].map((ring) => (
                <circle
                    key={ring}
                    cx={cx}
                    cy={cy}
                    r={r * ring}
                    fill="none"
                    stroke="var(--atelier-border)"
                    strokeDasharray="3 3"
                />
            ))}
            {entries.map(([key], idx) => {
                const angle = (Math.PI * 2 * idx) / n - Math.PI / 2
                const x2 = cx + (r + 18) * Math.cos(angle)
                const y2 = cy + (r + 18) * Math.sin(angle)
                return (
                    <g key={key}>
                        <line
                            x1={cx}
                            y1={cy}
                            x2={cx + r * Math.cos(angle)}
                            y2={cy + r * Math.sin(angle)}
                            stroke="var(--atelier-border)"
                        />
                        <text
                            x={x2}
                            y={y2}
                            textAnchor="middle"
                            dominantBaseline="middle"
                            fontSize="8"
                            fill="var(--atelier-muted)"
                        >
                            {key.split('_')[0]}
                        </text>
                    </g>
                )
            })}
            <polygon
                points={points}
                fill="var(--atelier-primary)"
                fillOpacity={0.22}
                stroke="var(--atelier-primary)"
                strokeWidth={2}
            />
        </svg>
    )
}

export function QualityAnalyzerStudio({
    campaignId,
    defaultHeadline,
    defaultBody,
    defaultCta = 'Shop Now',
    onApplyImprovement,
}: QualityAnalyzerStudioProps) {
    const pushToast = useToastStore((s) => s.push)
    const [headline, setHeadline] = useState(defaultHeadline)
    const [bodyCopy, setBodyCopy] = useState(defaultBody)
    const [cta, setCta] = useState(defaultCta)
    const [platform, setPlatform] = useState('Instagram')
    const [visualNotes, setVisualNotes] = useState('')
    const [analyzing, setAnalyzing] = useState(false)
    const [improving, setImproving] = useState(false)
    const [history, setHistory] = useState<EvaluationItem[]>([])
    const [activeEval, setActiveEval] = useState<EvaluationItem | null>(null)
    const [proposal, setProposal] = useState<ImprovementProposal | null>(null)

    const loadHistory = async () => {
        try {
            const list = await apiFetch<EvaluationItem[]>(`/campaigns/${campaignId}/evaluations`)
            setHistory(list)
            if (list.length > 0 && !activeEval) setActiveEval(list[0])
        } catch {
            // non-blocking
        }
    }

    useEffect(() => {
        loadHistory()
    }, [campaignId])

    const handleAnalyze = async () => {
        if (!headline.trim() || !bodyCopy.trim()) {
            pushToast('Enter headline and body copy to analyze.', 'error')
            return
        }
        setAnalyzing(true)
        setProposal(null)
        try {
            const res = await apiFetch<EvaluationItem>(`/campaigns/${campaignId}/evaluate`, {
                method: 'POST',
                body: JSON.stringify({
                    headline,
                    body_copy: bodyCopy,
                    cta,
                    platform,
                    visual_notes: visualNotes || null,
                }),
            })
            setActiveEval(res)
            await loadHistory()
            pushToast('Advertisement quality analysis complete', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setAnalyzing(false)
        }
    }

    const handleImprove = async () => {
        setImproving(true)
        try {
            const res = await apiFetch<{ proposal: ImprovementProposal }>(`/campaigns/${campaignId}/evaluate/improve`, {
                method: 'POST',
                body: JSON.stringify({
                    headline,
                    body_copy: bodyCopy,
                    cta,
                    weaknesses: activeEval?.report.weaknesses || [],
                }),
            })
            setProposal(res.proposal)
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setImproving(false)
        }
    }

    const handleApproveProposal = () => {
        if (!proposal) return
        setHeadline(proposal.improved_headline)
        setBodyCopy(proposal.improved_body)
        setCta(proposal.improved_cta)
        onApplyImprovement?.(proposal)
        setProposal(null)
        pushToast('Approved improvements applied to draft — click Analyze to compare scores', 'success')
    }

    const previousEval = history.length > 1 ? history[1] : null

    return (
        <div className="space-y-6">
            <Card elevated className="p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                        <Gauge className="h-5 w-5 text-[var(--atelier-primary)]" />
                        <h3 className="text-xl font-semibold">AI Advertisement Quality Analyzer</h3>
                    </div>
                    <span className="text-xs text-[var(--atelier-muted)]">
                        10-Dimension Heuristic Scoring • User Approval Required for Edits
                    </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                    <Input label="Headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
                    <Input label="Call to Action" value={cta} onChange={(e) => setCta(e.target.value)} />
                    <Select
                        label="Platform"
                        value={platform}
                        onChange={(e) => setPlatform(e.target.value)}
                        options={[
                            { value: 'Instagram', label: 'Instagram' },
                            { value: 'Facebook', label: 'Facebook' },
                            { value: 'LinkedIn', label: 'LinkedIn' },
                            { value: 'X', label: 'X' },
                            { value: 'WhatsApp', label: 'WhatsApp' },
                        ]}
                    />
                </div>

                <textarea
                    rows={3}
                    value={bodyCopy}
                    onChange={(e) => setBodyCopy(e.target.value)}
                    placeholder="Advertisement body copy..."
                    className="w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-2.5 text-sm"
                />

                <Input
                    label="Optional Visual / Poster Notes"
                    value={visualNotes}
                    onChange={(e) => setVisualNotes(e.target.value)}
                    placeholder="e.g., Warm parchment background, hero product centered, high-contrast terracotta CTA"
                />

                <div className="flex flex-wrap gap-3">
                    <Button onClick={handleAnalyze} loading={analyzing}>
                        <Sparkles className="h-4 w-4" /> Analyze Advertisement
                    </Button>
                    <Button variant="secondary" onClick={handleImprove} loading={improving}>
                        <Wand2 className="h-4 w-4" /> Improve with AI
                    </Button>
                </div>
            </Card>

            {proposal && (
                <Card className="p-5 border-[var(--atelier-primary)] space-y-3">
                    <div className="flex items-center justify-between">
                        <h4 className="font-semibold text-base">Proposed AI Improvements (Review Before Applying)</h4>
                        <div className="flex gap-2">
                            <Button size="sm" onClick={handleApproveProposal}>
                                <CheckCircle2 className="h-4 w-4" /> Approve &amp; Apply
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => setProposal(null)}>
                                Dismiss
                            </Button>
                        </div>
                    </div>
                    <p className="text-xs text-[var(--atelier-muted)]">{proposal.rationale}</p>
                    <div className="grid gap-2 text-sm bg-[var(--atelier-bg)] p-3 rounded-xl">
                        <p><strong>Headline:</strong> {proposal.improved_headline}</p>
                        <p><strong>CTA:</strong> {proposal.improved_cta}</p>
                        <p><strong>Body:</strong> {proposal.improved_body}</p>
                    </div>
                </Card>
            )}

            {activeEval && (
                <Card elevated className="p-6 space-y-5">
                    <div className="rounded-xl bg-[var(--atelier-bg)] p-3 text-xs text-[var(--atelier-muted)] flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0" />
                        <span>{activeEval.report.disclaimer}</span>
                    </div>

                    <div className="grid gap-6 md:grid-cols-3 items-center">
                        <div className="flex flex-col items-center justify-center text-center space-y-2">
                            <div className="text-5xl font-bold text-[var(--atelier-primary)]">
                                {activeEval.report.overall_score}
                                <span className="text-lg text-[var(--atelier-muted)]">/100</span>
                            </div>
                            <div className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
                                Weighted Overall Score
                            </div>
                            {previousEval && (
                                <div className="text-xs">
                                    Before: {previousEval.report.overall_score} → Now: {activeEval.report.overall_score} (
                                    {activeEval.report.overall_score - previousEval.report.overall_score >= 0 ? '+' : ''}
                                    {(activeEval.report.overall_score - previousEval.report.overall_score).toFixed(1)})
                                </div>
                            )}
                        </div>

                        <RadarChart scores={activeEval.report.category_scores} />

                        <div className="space-y-2">
                            {Object.entries(activeEval.report.category_scores).map(([k, val]) => (
                                <div key={k} className="space-y-0.5 text-xs">
                                    <div className="flex justify-between">
                                        <span className="capitalize">{k.replace(/_/g, ' ')}</span>
                                        <span className="font-semibold">{val}</span>
                                    </div>
                                    <div className="h-1.5 rounded-full bg-[var(--atelier-border)] overflow-hidden">
                                        <div
                                            className="h-full bg-[var(--atelier-primary)]"
                                            style={{ width: `${val}%` }}
                                        />
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="grid gap-4 md:grid-cols-2 text-sm">
                        <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-1.5">
                            <h5 className="font-semibold text-emerald-600 dark:text-emerald-400">Strengths</h5>
                            {activeEval.report.strengths.map((s, i) => (
                                <p key={i} className="text-xs">• {s}</p>
                            ))}
                            <h5 className="font-semibold text-amber-600 dark:text-amber-400 pt-2">Weaknesses</h5>
                            {activeEval.report.weaknesses.map((w, i) => (
                                <p key={i} className="text-xs">• {w}</p>
                            ))}
                        </div>

                        <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-1.5">
                            <h5 className="font-semibold">Recommendations &amp; Accessibility</h5>
                            {activeEval.report.improvement_suggestions.map((s, i) => (
                                <p key={i} className="text-xs">• {s}</p>
                            ))}
                            {activeEval.report.accessibility_issues.map((a, i) => (
                                <p key={i} className="text-xs text-[var(--atelier-muted)]">Accessibility: {a}</p>
                            ))}
                            {activeEval.report.potential_misleading_claims.map((c, i) => (
                                <p key={i} className="text-xs text-red-500">Claim check: {c}</p>
                            ))}
                        </div>
                    </div>
                </Card>
            )}
        </div>
    )
}

