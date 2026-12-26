import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
    AlertTriangle,
    ArrowLeft,
    Copy,
    FileText,
    Heart,
    History,
    RefreshCw,
    Sparkles,
} from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Modal, Select, Skeleton, Tabs } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'
import { useJobStream } from '@/hooks/useJobStream'
import { PosterStudio } from '@/features/posters/PosterStudio'
import { BackgroundRemovalTool } from '@/features/creative/BackgroundRemovalTool'
import { QRCodeGenerator } from '@/features/creative/QRCodeGenerator'
import { VoiceoverStudio } from '@/features/creative/VoiceoverStudio'
import { MultilingualStudio } from '@/features/campaigns/MultilingualStudio'
import { FestivalStudio } from '@/features/campaigns/FestivalStudio'
import { QualityAnalyzerStudio } from '@/features/intelligence/QualityAnalyzerStudio'
import { CompetitorAnalysisStudio } from '@/features/intelligence/CompetitorAnalysisStudio'
import { ABTestingStudio } from '@/features/intelligence/ABTestingStudio'
import { AssistantDrawer } from '@/features/assistant/AssistantDrawer'
import { EmailAndWhatsApp, SocialMockups, SocialPostItem } from '@/features/previews/SocialAndMessaging'
import { CalendarEventItem, CalendarStudio } from '@/features/calendar/CalendarStudio'
import { BudgetPlan, BudgetStudio } from '@/features/budget/BudgetStudio'
import { PerformanceStudio } from '@/features/performance/PerformanceStudio'

const STUDIO_TABS = [
    { id: 'strategy', label: 'Strategy' },
    { id: 'copy', label: 'Copy' },
    { id: 'multilingual', label: 'Multilingual' },
    { id: 'festivals', label: 'Festivals' },
    { id: 'posters', label: 'Posters & Studio' },
    { id: 'voiceover', label: 'Voiceover' },
    { id: 'social', label: 'Social' },
    { id: 'email_whatsapp', label: 'Email & WhatsApp' },
    { id: 'video_scripts', label: 'Video Scripts' },
    { id: 'channels', label: 'Channels' },
    { id: 'calendar', label: 'Calendar' },
    { id: 'budget', label: 'Budget' },
    { id: 'quality', label: 'Ad Quality' },
    { id: 'competitors', label: 'Competitors' },
    { id: 'ab_testing', label: 'A/B Testing' },
    { id: 'performance', label: 'Performance' },
    { id: 'report', label: 'Report' },
]

const TONE_OPTIONS = [
    { value: 'professional', label: 'Professional' },
    { value: 'emotional', label: 'Emotional' },
    { value: 'humorous', label: 'Humorous' },
    { value: 'persuasive', label: 'Persuasive' },
]

function ToneRegenerateControl({
    section,
    label,
    defaultTone,
    onRegenerate,
}: {
    section: string
    label: string
    defaultTone: string
    onRegenerate: (section: string, tone: string) => void
}) {
    const [tone, setTone] = useState(defaultTone)

    return (
        <div className="flex flex-wrap items-end gap-2">
            <Select
                label={`${label} tone`}
                value={tone}
                onChange={(event) => setTone(event.target.value)}
                options={TONE_OPTIONS}
            />
            <Button size="sm" variant="secondary" onClick={() => onRegenerate(section, tone)}>
                <RefreshCw className="h-3.5 w-3.5" /> Regenerate {label}
            </Button>
        </div>
    )
}

interface CampaignDetail {
    id: string
    title: string
    status: string
    brief: {
        product: {
            name: string
            category: string
            description?: string
            features?: string[]
            price?: string | null
            usp: string
            website?: string | null
        }
        audience?: {
            age_groups?: string[]
            interests?: string[]
            customer_categories?: string[]
            location?: string
        }
        objective_budget: {
            objective?: string
            platforms?: string[]
            currency: string
        }
        asset_ids: string[]
        tone_language: { tone: string; language: string }
    }
    outputs: {
        positioning?: string
        personas?: { name: string; age_range: string; occupation: string; pain_points: string[]; motivations: string[]; preferred_channels: string[] }[]
        persona_strategies?: Record<string, string>
        promotional_strategies?: string[]
        creator_recommendations?: {
            creator_type: string
            platform: string
            audience_fit: string
            discovery_query: string
            collaboration_brief: string
            success_metric: string
        }[]
        channels?: { channel: string; priority: string; rationale: string; recommended_format: string }[]
        slogans?: string[]
        favorite_slogans?: string[]
        descriptions?: { short: string; medium: string; long: string; promotional: string }
        variations?: { angle_name: string; hook: string; headline: string; body: string; cta: string }[]
        social_posts?: SocialPostItem[]
        email?: { subject_lines: string[]; preview_text: string; plain_text: string; html_body: string }
        whatsapp_drafts?: { id: string; label: string; message: string }[]
        video_scripts?: { duration_target: number; title: string; hook: string; generation_prompt?: string; audio_direction?: string; scenes: { scene_number: number; duration_seconds: number; visual: string; voiceover: string; on_screen_text: string }[] }[]
        visual_concepts?: { title: string; mood: string; composition: string; color_direction: string }[]
        calendar_events?: CalendarEventItem[]
        budget_plan?: BudgetPlan
        report_summary?: { executive_summary: string; kpis: string[]; risks_and_mitigations: string[] }
        flagged_claims?: { location: string; phrase: string; reason: string }[]
    }
}

export default function StudioPage() {
    const { id } = useParams()
    const queryClient = useQueryClient()
    const pushToast = useToastStore((s) => s.push)

    const [activeTab, setActiveTab] = useState('strategy')
    const [jobId, setJobId] = useState<string | null>(null)
    const [versionsOpen, setVersionsOpen] = useState(false)
    const [versions, setVersions] = useState<{ version_number: number; source: string; created_at: string }[]>([])

    const { data: campaign, isLoading, isError, error } = useQuery({
        queryKey: ['campaign', id],
        queryFn: () => apiFetch<CampaignDetail>(`/campaigns/${id}`),
        enabled: Boolean(id),
    })

    const onJobComplete = useCallback(() => {
        queryClient.invalidateQueries({ queryKey: ['campaign', id] })
        pushToast('Campaign generated!', 'success')
    }, [id, queryClient, pushToast])

    const job = useJobStream(jobId, onJobComplete)
    const [posterProductOverrideId, setPosterProductOverrideId] = useState<string | null>(null)
    const [posterQrOverrideId, setPosterQrOverrideId] = useState<string | null>(null)

    const startGeneration = async () => {
        if (!id) return
        try {
            const res = await apiFetch<{ id: string }>(`/generate/campaigns/${id}`, { method: 'POST' })
            setJobId(res.id)
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const retryGeneration = async () => {
        if (!jobId) return
        try {
            await apiFetch(`/generate/jobs/${jobId}/retry`, { method: 'POST' })
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const saveOutputs = async (nextOutputs: CampaignDetail['outputs']) => {
        if (!id) return
        await apiFetch(`/campaigns/${id}`, {
            method: 'PATCH',
            body: JSON.stringify({ outputs: nextOutputs }),
        })
        queryClient.invalidateQueries({ queryKey: ['campaign', id] })
    }

    const regenerateSection = async (section: string, tone: string) => {
        if (!id) return
        try {
            await apiFetch(`/generate/campaigns/${id}/regenerate-item`, {
                method: 'POST',
                body: JSON.stringify({ section, tone }),
            })
            queryClient.invalidateQueries({ queryKey: ['campaign', id] })
            pushToast(`Regenerated ${section} (${tone} tone)`, 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const favoriteSlogan = async (text: string) => {
        if (!id) return
        try {
            await apiFetch(`/campaigns/${id}/favorites`, {
                method: 'POST',
                body: JSON.stringify({ text }),
            })
            queryClient.invalidateQueries({ queryKey: ['campaign', id] })
            pushToast('Saved to favorites & brand memory', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const openHistory = async () => {
        if (!id) return
        const list = await apiFetch<typeof versions>(`/campaigns/${id}/versions/outputs/all`)
        setVersions(list)
        setVersionsOpen(true)
    }

    const restoreVersion = async (versionNumber: number) => {
        if (!id) return
        await apiFetch(`/campaigns/${id}/versions/outputs/all/restore`, {
            method: 'POST',
            body: JSON.stringify({ version_number: versionNumber }),
        })
        setVersionsOpen(false)
        queryClient.invalidateQueries({ queryKey: ['campaign', id] })
        pushToast(`Restored version #${versionNumber}`, 'success')
    }

    const out = campaign?.outputs || {}

    return (
        <AppShell>
            <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 space-y-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-3">
                        <Link to="/dashboard">
                            <Button variant="ghost" size="sm">
                                <ArrowLeft className="h-4 w-4" /> Back
                            </Button>
                        </Link>
                        <div>
                            <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)]">
                                Campaign Studio
                            </p>
                            <h1 className="text-3xl font-bold">{campaign?.title || 'Loading...'}</h1>
                        </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                        {campaign && (
                            <AssistantDrawer
                                campaignId={campaign.id}
                                campaignTitle={campaign.title}
                                onCampaignUpdated={() => queryClient.invalidateQueries({ queryKey: ['campaign', id] })}
                            />
                        )}
                        <Button variant="secondary" size="sm" onClick={openHistory}>
                            <History className="h-4 w-4" /> Versions
                        </Button>
                        <Button onClick={startGeneration} loading={job?.status === 'running' || job?.status === 'queued'}>
                            <Sparkles className="h-4 w-4" />
                            {out.slogans ? 'Regenerate Full Campaign' : 'Generate Campaign'}
                        </Button>
                    </div>
                </div>

                {job && job.status !== 'completed' && (
                    <Card className="p-4 space-y-2">
                        <div className="flex items-center justify-between text-xs font-medium">
                            <span>Pipeline: {job.current_step || job.status}</span>
                            {job.status === 'failed' && (
                                <Button size="sm" variant="danger" onClick={retryGeneration}>
                                    Retry Failed Step
                                </Button>
                            )}
                        </div>
                        <div className="grid grid-cols-6 gap-1.5">
                            {job.steps.map((s) => (
                                <div
                                    key={s.name}
                                    className={`rounded px-2 py-1 text-[11px] text-center capitalize border ${s.status === 'completed'
                                            ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-transparent'
                                            : s.status === 'running'
                                                ? 'border-[var(--atelier-gold)] animate-pulse'
                                                : s.status === 'failed'
                                                    ? 'border-red-600 text-red-600'
                                                    : 'border-[var(--atelier-border)] text-[var(--atelier-muted)]'
                                        }`}
                                >
                                    {s.name.replace('_', ' ')}
                                </div>
                            ))}
                        </div>
                    </Card>
                )}

                {out.flagged_claims && out.flagged_claims.length > 0 && (
                    <Card className="p-4 border-amber-600/40 bg-amber-500/10 text-sm flex items-start gap-3">
                        <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                        <div>
                            <p className="font-semibold">Content Honesty Check</p>
                            <p className="text-xs text-[var(--atelier-muted)]">
                                {out.flagged_claims.length} phrase(s) flagged for proof:{' '}
                                {out.flagged_claims.map((c) => `"${c.phrase}"`).join(', ')}
                            </p>
                        </div>
                    </Card>
                )}

                {isLoading && <Skeleton className="h-64" />}
                {isError && <Card className="p-6 text-red-600">{(error as Error).message}</Card>}

                {campaign && (
                    <>
                        <Tabs items={STUDIO_TABS} activeId={activeTab} onChange={setActiveTab} />

                        {activeTab === 'strategy' && (
                            <div className="space-y-6">
                                {out.positioning ? (
                                    <>
                                        <Card elevated className="p-6">
                                            <h2 className="text-2xl font-semibold mb-2">Positioning</h2>
                                            <p className="text-sm">{out.positioning}</p>
                                        </Card>
                                        <div className="grid gap-5 md:grid-cols-2">
                                            {out.personas?.map((p) => (
                                                <Card key={p.name} elevated className="p-6 space-y-2">
                                                    <h3 className="text-xl font-semibold">{p.name}</h3>
                                                    <p className="text-xs text-[var(--atelier-muted)]">
                                                        {p.age_range} · {p.occupation}
                                                    </p>
                                                    <p className="text-sm">
                                                        <strong>Strategy:</strong> {out.persona_strategies?.[p.name]}
                                                    </p>
                                                    <p className="text-xs text-[var(--atelier-muted)]">
                                                        Channels: {p.preferred_channels.join(', ')}
                                                    </p>
                                                </Card>
                                            ))}
                                        </div>
                                        {out.promotional_strategies?.length ? (
                                            <Card elevated className="p-6 space-y-3">
                                                <h2 className="text-2xl font-semibold">Promotional playbook</h2>
                                                <p className="text-sm text-[var(--atelier-muted)]">Executable campaigns with channel, cadence, funnel action, owner, and measurement—not generic tips.</p>
                                                <ol className="space-y-3 list-decimal list-inside">
                                                    {out.promotional_strategies.map((strategy) => <li key={strategy} className="text-sm leading-6">{strategy}</li>)}
                                                </ol>
                                            </Card>
                                        ) : null}
                                        {out.creator_recommendations?.length ? (
                                            <Card elevated className="p-6 space-y-4">
                                                <div>
                                                    <h2 className="text-2xl font-semibold">Creator collaboration shortlist</h2>
                                                    <p className="text-sm text-[var(--atelier-muted)]">Discovery-ready archetypes and search queries. Verify current audience quality, rates, and availability before outreach.</p>
                                                </div>
                                                <div className="grid gap-4 md:grid-cols-3">
                                                    {out.creator_recommendations.map((creator) => (
                                                        <div key={`${creator.creator_type}-${creator.platform}`} className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
                                                            <p className="text-xs uppercase tracking-wider text-[var(--atelier-primary)]">{creator.platform}</p>
                                                            <h3 className="font-semibold">{creator.creator_type}</h3>
                                                            <p className="text-sm">{creator.audience_fit}</p>
                                                            <p className="rounded-lg bg-[var(--atelier-bg)] p-3 text-xs"><strong>Search:</strong> {creator.discovery_query}</p>
                                                            <p className="text-xs text-[var(--atelier-muted)]"><strong>Brief:</strong> {creator.collaboration_brief}</p>
                                                            <p className="text-xs font-medium"><strong>Measure:</strong> {creator.success_metric}</p>
                                                            <a className="text-xs font-semibold text-[var(--atelier-primary)] underline" href={`https://www.google.com/search?q=${encodeURIComponent(creator.discovery_query)}`} target="_blank" rel="noreferrer">Search creators online ↗</a>
                                                        </div>
                                                    ))}
                                                </div>
                                            </Card>
                                        ) : null}
                                    </>
                                ) : (
                                    <Card className="p-8 text-center text-sm text-[var(--atelier-muted)]">
                                        Click <strong>Generate Campaign</strong> above to create personas, copy, posters, calendar, and budget.
                                    </Card>
                                )}
                            </div>
                        )}

                        {activeTab === 'copy' && (
                            <div className="space-y-6">
                                <Card elevated className="p-6 space-y-3">
                                    <div className="flex flex-wrap items-center justify-between gap-3">
                                        <h3 className="text-2xl font-semibold">Slogans & Taglines ({out.slogans?.length || 0})</h3>
                                        <ToneRegenerateControl section="slogans" label="slogans" defaultTone={campaign.brief.tone_language.tone} onRegenerate={regenerateSection} />
                                    </div>
                                    <div className="grid gap-2 sm:grid-cols-2">
                                        {out.slogans?.map((s, i) => {
                                            const isFav = out.favorite_slogans?.includes(s)
                                            return (
                                                <div
                                                    key={i}
                                                    className="flex items-center justify-between gap-2 rounded-lg border border-[var(--atelier-border)] px-3.5 py-2.5 text-sm"
                                                >
                                                    <span>{s}</span>
                                                    <div className="flex items-center gap-1 shrink-0">
                                                        <button
                                                            type="button"
                                                            aria-label="Favorite slogan"
                                                            onClick={() => favoriteSlogan(s)}
                                                            className="p-1 cursor-pointer"
                                                        >
                                                            <Heart
                                                                className={`h-4 w-4 ${isFav ? 'fill-[var(--atelier-primary)] text-[var(--atelier-primary)]' : 'text-[var(--atelier-muted)]'
                                                                    }`}
                                                            />
                                                        </button>
                                                        <button
                                                            type="button"
                                                            aria-label="Copy slogan"
                                                            onClick={() => {
                                                                navigator.clipboard.writeText(s)
                                                                pushToast('Copied slogan', 'success')
                                                            }}
                                                            className="p-1 text-[var(--atelier-muted)] hover:text-[var(--atelier-text)] cursor-pointer"
                                                        >
                                                            <Copy className="h-4 w-4" />
                                                        </button>
                                                    </div>
                                                </div>
                                            )
                                        })}
                                    </div>
                                </Card>

                                {out.descriptions && (
                                    <Card elevated className="p-6 space-y-3">
                                        <div className="flex flex-wrap items-center justify-between gap-3">
                                            <h3 className="text-2xl font-semibold">Product Descriptions</h3>
                                            <ToneRegenerateControl section="descriptions" label="descriptions" defaultTone={campaign.brief.tone_language.tone} onRegenerate={regenerateSection} />
                                        </div>
                                        {Object.entries(out.descriptions).map(([k, val]) => (
                                            <div key={k} className="space-y-1">
                                                <p className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">{k}</p>
                                                <p className="text-sm">{val}</p>
                                            </div>
                                        ))}
                                    </Card>
                                )}

                                {out.variations && (
                                    <div className="space-y-3">
                                        <div className="flex justify-end">
                                            <ToneRegenerateControl section="variations" label="variations" defaultTone={campaign.brief.tone_language.tone} onRegenerate={regenerateSection} />
                                        </div>
                                        <div className="grid gap-4 md:grid-cols-3">
                                            {out.variations.map((v) => (
                                                <Card key={v.angle_name} elevated className="p-5 space-y-2">
                                                    <span className="text-xs uppercase tracking-wider text-[var(--atelier-primary)]">
                                                        {v.angle_name}
                                                    </span>
                                                    <h4 className="font-editorial text-xl font-semibold">{v.headline}</h4>
                                                    <p className="text-xs text-[var(--atelier-muted)]">{v.hook}</p>
                                                    <p className="text-sm">{v.body}</p>
                                                    <p className="text-xs font-semibold">CTA: {v.cta}</p>
                                                </Card>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}

                        {activeTab === 'posters' && (
                            <div className="space-y-6">
                                <PosterStudio
                                    campaignId={campaign.id}
                                    defaultHeadline={out.slogans?.[0] || campaign.brief.product.name}
                                    defaultSubheadline={campaign.brief.product.usp || campaign.brief.product.category}
                                    assetIds={campaign.brief.asset_ids || []}
                                    brief={campaign.brief}
                                    externalProductAssetId={posterProductOverrideId}
                                    externalQrAssetId={posterQrOverrideId}
                                    onPosterSaved={() => {
                                        queryClient.invalidateQueries({ queryKey: ['campaign', id] })
                                    }}
                                />
                                <BackgroundRemovalTool
                                    campaignId={campaign.id}
                                    productAssets={(campaign.brief.asset_ids || []).map((aid, idx) => ({
                                        id: aid,
                                        label: `Campaign Asset #${idx + 1}`,
                                    }))}
                                    onUseInPoster={(assetId) => {
                                        setPosterProductOverrideId(assetId)
                                        pushToast('Background-removed image applied to Poster Studio', 'success')
                                    }}
                                />
                                <QRCodeGenerator
                                    campaignId={campaign.id}
                                    defaultUrl={campaign.brief.product.website || ''}
                                    onAddToPoster={(assetId, readability) => {
                                        setPosterQrOverrideId(assetId)
                                        if (!readability.scannable) {
                                            pushToast('QR added to poster, but check readability warnings', 'default')
                                        } else {
                                            pushToast('QR code added to Poster Studio', 'success')
                                        }
                                    }}
                                />
                                <Card elevated className="p-6 space-y-4">
                                    <div className="flex flex-wrap items-center justify-between gap-3">
                                        <h3 className="text-2xl font-semibold">Written Visual Concepts</h3>
                                        <ToneRegenerateControl
                                            section="visual_concepts"
                                            label="visual concepts"
                                            defaultTone={campaign.brief.tone_language.tone}
                                            onRegenerate={regenerateSection}
                                        />
                                    </div>
                                    <div className="grid gap-4 md:grid-cols-3">
                                        {out.visual_concepts?.map((concept) => (
                                            <div key={concept.title} className="rounded-lg border border-[var(--atelier-border)] p-4 space-y-2">
                                                <h4 className="font-semibold">{concept.title}</h4>
                                                <p className="text-sm">{concept.mood}</p>
                                                <p className="text-xs text-[var(--atelier-muted)]">{concept.composition}</p>
                                                <p className="text-xs font-medium">{concept.color_direction}</p>
                                            </div>
                                        ))}
                                        {!out.visual_concepts?.length && (
                                            <p className="text-sm text-[var(--atelier-muted)]">Generate the campaign to create written visual concepts.</p>
                                        )}
                                    </div>
                                </Card>
                            </div>
                        )}

                        {activeTab === 'social' && (
                            <SocialMockups
                                posts={out.social_posts || []}
                                brandName={campaign.brief.product.name}
                                defaultTone={campaign.brief.tone_language.tone}
                                onRegenerate={regenerateSection}
                            />
                        )}

                        {activeTab === 'email_whatsapp' && (
                            <EmailAndWhatsApp
                                email={out.email}
                                whatsapp={out.whatsapp_drafts}
                                defaultTone={campaign.brief.tone_language.tone}
                                onRegenerate={regenerateSection}
                            />
                        )}

                        {activeTab === 'video_scripts' && (
                            <div className="space-y-5">
                                <div className="flex justify-end">
                                    <ToneRegenerateControl section="video_scripts" label="video scripts" defaultTone={campaign.brief.tone_language.tone} onRegenerate={regenerateSection} />
                                </div>
                                {out.video_scripts?.map((vs) => (
                                    <Card key={vs.title} elevated className="p-6 space-y-3">
                                        <div className="flex items-center justify-between">
                                            <h3 className="text-2xl font-semibold">{vs.title}</h3>
                                            <span className="text-xs font-medium text-[var(--atelier-muted)]">
                                                Target: {vs.duration_target}s (Sum:{' '}
                                                {vs.scenes.reduce((a, b) => a + b.duration_seconds, 0)}s)
                                            </span>
                                        </div>
                                        {vs.generation_prompt && <div className="rounded-xl bg-[var(--atelier-bg)] p-4 space-y-1"><p className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">AI video generation prompt</p><p className="text-sm leading-6">{vs.generation_prompt}</p></div>}
                                        {vs.audio_direction && <p className="text-sm"><strong>Audio direction:</strong> {vs.audio_direction}</p>}
                                        <div className="overflow-x-auto">
                                            <table className="w-full text-left text-sm">
                                                <thead>
                                                    <tr className="border-b border-[var(--atelier-border)] text-xs uppercase text-[var(--atelier-muted)]">
                                                        <th className="py-2 pr-3">Sec</th>
                                                        <th className="py-2 pr-3">Visual</th>
                                                        <th className="py-2 pr-3">Voiceover</th>
                                                        <th className="py-2">On-Screen Text</th>
                                                    </tr>
                                                </thead>
                                                <tbody>
                                                    {vs.scenes.map((sc) => (
                                                        <tr key={sc.scene_number} className="border-b border-[var(--atelier-border)]/50">
                                                            <td className="py-2 pr-3 font-medium">{sc.duration_seconds}s</td>
                                                            <td className="py-2 pr-3">{sc.visual}</td>
                                                            <td className="py-2 pr-3">{sc.voiceover}</td>
                                                            <td className="py-2 font-medium">{sc.on_screen_text}</td>
                                                        </tr>
                                                    ))}
                                                </tbody>
                                            </table>
                                        </div>
                                    </Card>
                                ))}
                            </div>
                        )}

                        {activeTab === 'voiceover' && (
                            <VoiceoverStudio
                                campaignId={campaign.id}
                                defaultScript={
                                    out.video_scripts?.[0]?.scenes
                                        ?.map((s) => s.voiceover)
                                        .join(' ') || ''
                                }
                            />
                        )}

                        {activeTab === 'multilingual' && (
                            <MultilingualStudio campaignId={campaign.id} originalOutputs={out} />
                        )}

                        {activeTab === 'festivals' && (
                            <FestivalStudio
                                campaignId={campaign.id}
                                existingVariants={(out as { festival_variants?: [] }).festival_variants || []}
                                onGenerated={() => queryClient.invalidateQueries({ queryKey: ['campaign', id] })}
                            />
                        )}

                        {activeTab === 'quality' && (
                            <QualityAnalyzerStudio
                                campaignId={campaign.id}
                                defaultHeadline={out.slogans?.[0] || campaign.brief.product.name}
                                defaultBody={out.descriptions?.promotional || campaign.brief.product.usp}
                            />
                        )}

                        {activeTab === 'competitors' && (
                            <CompetitorAnalysisStudio campaignId={campaign.id} />
                        )}

                        {activeTab === 'ab_testing' && (
                            <ABTestingStudio campaignId={campaign.id} />
                        )}

                        {activeTab === 'channels' && (
                            <div className="grid gap-4 md:grid-cols-2">
                                {out.channels?.map((ch) => (
                                    <Card key={ch.channel} elevated className="p-5 space-y-2">
                                        <div className="flex items-center justify-between">
                                            <h3 className="text-xl font-semibold">{ch.channel}</h3>
                                            <span className="rounded-full border border-[var(--atelier-border)] px-2.5 py-0.5 text-xs capitalize">
                                                {ch.priority}
                                            </span>
                                        </div>
                                        <p className="text-sm">{ch.rationale}</p>
                                        <p className="text-xs text-[var(--atelier-muted)]">Format: {ch.recommended_format}</p>
                                    </Card>
                                ))}
                            </div>
                        )}

                        {activeTab === 'calendar' && (
                            <CalendarStudio
                                campaignId={campaign.id}
                                events={out.calendar_events || []}
                                onReschedule={(updated) => saveOutputs({ ...out, calendar_events: updated })}
                            />
                        )}

                        {activeTab === 'budget' && out.budget_plan && (
                            <BudgetStudio
                                campaignId={campaign.id}
                                plan={out.budget_plan}
                                onUpdated={(next) =>
                                    queryClient.setQueryData(['campaign', id], {
                                        ...campaign,
                                        outputs: { ...out, budget_plan: next },
                                    })
                                }
                            />
                        )}

                        {activeTab === 'performance' && (
                            <PerformanceStudio campaignId={campaign.id} currency={campaign.brief.objective_budget.currency} />
                        )}

                        {activeTab === 'report' && (
                            <Card elevated className="p-6 space-y-4">
                                <h2 className="text-2xl font-semibold">Campaign Report</h2>
                                <p className="text-sm text-[var(--atelier-muted)]">
                                    Preview the complete campaign summary, audience, strategy, creatives, channels,
                                    calendar, budget estimates, proof checks, and KPIs before exporting.
                                </p>
                                <p className="text-sm">{out.report_summary?.executive_summary || 'Generate the campaign to prepare its full report.'}</p>
                                <div className="flex flex-wrap gap-3 pt-2">
                                    <Link to={`/report/${campaign.id}`}>
                                        <Button>
                                            <FileText className="h-4 w-4" /> Preview Full Report & Exports
                                        </Button>
                                    </Link>
                                </div>
                            </Card>
                        )}
                    </>
                )}
            </div>

            <Modal open={versionsOpen} title="Version History" onClose={() => setVersionsOpen(false)}>
                {versions.length === 0 ? (
                    <p className="text-sm text-[var(--atelier-muted)]">No saved edits yet.</p>
                ) : (
                    <div className="space-y-2 max-h-80 overflow-y-auto">
                        {versions.map((v) => (
                            <div
                                key={v.version_number}
                                className="flex items-center justify-between rounded-lg border border-[var(--atelier-border)] p-3 text-sm"
                            >
                                <div>
                                    <p className="font-medium">Version #{v.version_number}</p>
                                    <p className="text-xs text-[var(--atelier-muted)]">{v.source}</p>
                                </div>
                                <Button size="sm" variant="secondary" onClick={() => restoreVersion(v.version_number)}>
                                    Restore
                                </Button>
                            </div>
                        ))}
                    </div>
                )}
            </Modal>
        </AppShell>
    )
}
