import { useEffect, useState } from 'react'
import { Calendar, Copy, Palette, Sparkles } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { APP_CONFIG } from '@/lib/config'
import { useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface FestivalCatalogItem {
    id: string
    name: string
    region: string
    verified_dates: Record<string, string>
}

interface FestivalVariant {
    occasion_id: string
    occasion_name: string
    campaign_year: number
    occasion_date: string
    date_source: string
    region: string
    language: string
    slogans: string[]
    promotional_descriptions: string[]
    social_captions: string[]
    email_subject: string
    email_body: string
    whatsapp_promotions: string[]
    poster_prompts: string[]
    color_palette: string[]
    discount_ideas: string[]
    hashtags: string[]
    schedule: { day_offset: number; phase: string; channel: string; title: string; action: string }[]
    marketing_strategy: string
    is_mock?: boolean
}

interface FestivalStudioProps {
    campaignId: string
    existingVariants?: FestivalVariant[]
    onGenerated?: () => void
}

export function FestivalStudio({ campaignId, existingVariants = [], onGenerated }: FestivalStudioProps) {
    const pushToast = useToastStore((s) => s.push)
    const [catalog, setCatalog] = useState<FestivalCatalogItem[]>([])
    const [occasionId, setOccasionId] = useState('diwali')
    const [customOccasionName, setCustomOccasionName] = useState('')
    const [year, setYear] = useState(2026)
    const [confirmedDate, setConfirmedDate] = useState('')
    const [region, setRegion] = useState('India')
    const [language, setLanguage] = useState('English')
    const [offer, setOffer] = useState('Flat 20% Festive Celebration Offer')
    const [durationDays, setDurationDays] = useState(14)
    const [generating, setGenerating] = useState(false)
    const [activeVariant, setActiveVariant] = useState<FestivalVariant | null>(existingVariants[0] || null)

    useEffect(() => {
        apiFetch<{ occasions: FestivalCatalogItem[] }>('/campaigns/festivals/catalog')
            .then((res) => setCatalog(res.occasions))
            .catch(() => { })
    }, [])

    const selectedEntry = catalog.find((c) => c.id === occasionId)
    const verifiedDateForYear = selectedEntry?.verified_dates?.[String(year)] || ''

    const handleGenerate = async () => {
        if (!verifiedDateForYear && !confirmedDate) {
            pushToast('Please enter a confirmed occasion date (YYYY-MM-DD) for this occasion/year.', 'error')
            return
        }
        setGenerating(true)
        try {
            const res = await apiFetch<FestivalVariant>(`/campaigns/${campaignId}/festival`, {
                method: 'POST',
                body: JSON.stringify({
                    occasion_id: occasionId,
                    custom_occasion_name: occasionId === 'custom' ? customOccasionName : null,
                    campaign_year: year,
                    confirmed_date: confirmedDate || null,
                    region,
                    language,
                    promotional_offer: offer,
                    duration_days: durationDays,
                }),
            })
            setActiveVariant(res)
            onGenerated?.()
            pushToast(`${res.occasion_name} campaign generated`, 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setGenerating(false)
        }
    }

    return (
        <div className="space-y-6">
            <Card elevated className="p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                        <Calendar className="h-5 w-5 text-[var(--atelier-primary)]" />
                        <h3 className="text-xl font-semibold">Festival &amp; Seasonal Campaign Generator</h3>
                    </div>
                    <span className="text-xs text-[var(--atelier-muted)]">
                        Verified calendar dates • Culturally localized assets
                    </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                    <Select
                        label="Festival / Occasion"
                        value={occasionId}
                        onChange={(e) => {
                            setOccasionId(e.target.value)
                            setConfirmedDate('')
                        }}
                        options={
                            catalog.length > 0
                                ? catalog.map((c) => ({ value: c.id, label: c.name }))
                                : [{ value: 'diwali', label: 'Diwali' }]
                        }
                    />
                    <Input
                        label="Campaign Year"
                        type="number"
                        min={2024}
                        max={2035}
                        value={year}
                        onChange={(e) => setYear(Number(e.target.value) || 2026)}
                    />
                    <Input
                        label={verifiedDateForYear ? `Date (Verified: ${verifiedDateForYear})` : 'Confirmed Date (Required)'}
                        type="date"
                        value={confirmedDate || verifiedDateForYear}
                        onChange={(e) => setConfirmedDate(e.target.value)}
                    />
                </div>

                {occasionId === 'custom' && (
                    <Input
                        label="Custom Occasion Name"
                        value={customOccasionName}
                        onChange={(e) => setCustomOccasionName(e.target.value)}
                        placeholder="e.g., Store Anniversary Sale"
                    />
                )}

                <div className="grid gap-4 sm:grid-cols-4">
                    <Input label="Region" value={region} onChange={(e) => setRegion(e.target.value)} />
                    <Select
                        label="Language"
                        value={language}
                        onChange={(e) => setLanguage(e.target.value)}
                        options={APP_CONFIG.supportedLanguages.map((l) => ({ value: l, label: l }))}
                    />
                    <Input label="Promotional Offer" value={offer} onChange={(e) => setOffer(e.target.value)} />
                    <Input
                        label="Duration (days)"
                        type="number"
                        min={1}
                        max={90}
                        value={durationDays}
                        onChange={(e) => setDurationDays(Number(e.target.value) || 14)}
                    />
                </div>

                <Button onClick={handleGenerate} loading={generating}>
                    <Sparkles className="h-4 w-4" /> Generate Festival Campaign
                </Button>
            </Card>

            {activeVariant && (
                <Card elevated className="p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--atelier-border)] pb-3">
                        <div>
                            <h4 className="text-xl font-semibold">
                                {activeVariant.occasion_name} {activeVariant.campaign_year}
                            </h4>
                            <p className="text-xs text-[var(--atelier-muted)]">
                                Date: {activeVariant.occasion_date} ({activeVariant.date_source.replace('_', ' ')}) •{' '}
                                {activeVariant.region} • {activeVariant.language}
                            </p>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <Palette className="h-4 w-4 text-[var(--atelier-muted)]" />
                            {activeVariant.color_palette.map((hex) => (
                                <span
                                    key={hex}
                                    title={hex}
                                    className="h-5 w-5 rounded-full border border-[var(--atelier-border)]"
                                    style={{ backgroundColor: hex }}
                                />
                            ))}
                        </div>
                    </div>

                    <p className="text-sm leading-relaxed">{activeVariant.marketing_strategy}</p>

                    <div className="grid gap-4 md:grid-cols-2">
                        <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
                            <h5 className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                                Festival Slogans &amp; Discounts
                            </h5>
                            {activeVariant.slogans.map((s, i) => (
                                <p key={i} className="text-sm font-medium">
                                    • {s}
                                </p>
                            ))}
                            <div className="pt-2 border-t border-[var(--atelier-border)]/50 space-y-1">
                                {activeVariant.discount_ideas.map((d, i) => (
                                    <p key={i} className="text-xs text-[var(--atelier-muted)]">
                                        Offer idea: {d}
                                    </p>
                                ))}
                            </div>
                        </div>

                        <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
                            <h5 className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                                Poster Prompts &amp; Hashtags
                            </h5>
                            {activeVariant.poster_prompts.map((p, i) => (
                                <div key={i} className="flex items-start justify-between gap-2 text-xs bg-[var(--atelier-bg)] p-2 rounded-lg">
                                    <span>{p}</span>
                                    <button
                                        type="button"
                                        onClick={() => {
                                            navigator.clipboard.writeText(p)
                                            pushToast('Poster prompt copied', 'success')
                                        }}
                                        className="text-[var(--atelier-primary)] shrink-0 cursor-pointer"
                                    >
                                        <Copy className="h-3.5 w-3.5" />
                                    </button>
                                </div>
                            ))}
                            <p className="text-xs text-[var(--atelier-primary)] pt-1">
                                {activeVariant.hashtags.join(' ')}
                            </p>
                        </div>
                    </div>

                    <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
                        <h5 className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                            Festival Schedule
                        </h5>
                        <div className="grid gap-2 sm:grid-cols-3">
                            {activeVariant.schedule.map((item, i) => (
                                <div key={i} className="rounded-lg bg-[var(--atelier-bg)] p-3 text-xs space-y-1">
                                    <div className="font-semibold">
                                        D{item.day_offset >= 0 ? `+${item.day_offset}` : item.day_offset} • {item.phase}
                                    </div>
                                    <div className="text-[var(--atelier-primary)]">{item.channel}</div>
                                    <div>{item.title}: {item.action}</div>
                                </div>
                            ))}
                        </div>
                    </div>
                </Card>
            )}
        </div>
    )
}

