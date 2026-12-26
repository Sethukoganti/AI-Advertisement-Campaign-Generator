import { useCallback, useEffect, useMemo, useState } from 'react'
import {
    AlertCircle,
    Download,
    Eye,
    Image as ImageIcon,
    Layers,
    Loader2,
    RefreshCw,
    RotateCcw,
    Sparkles,
    Upload,
} from 'lucide-react'
import { Button, Card, Input, Modal, Select } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch, ApiError } from '@/lib/api'

const TEMPLATES = [
    { id: 'editorial_ivory', label: 'Editorial Ivory', bg: '#F6F1E7', card: '#FFFCF5', text: '#1C1A17', accent: '#7B2D26' },
    { id: 'charcoal_gold', label: 'Charcoal & Gold', bg: '#0F0E0C', card: '#1A1815', text: '#F3EDE0', accent: '#D4AF6A' },
    { id: 'terracotta_atelier', label: 'Terracotta Atelier', bg: '#7B2D26', card: '#8C3830', text: '#FFFCF5', accent: '#D4AF6A' },
    { id: 'minimal_plinth', label: 'Minimal Plinth', bg: '#EFECE6', card: '#FFFFFF', text: '#1A1815', accent: '#B08D57' },
    { id: 'botanical_linen', label: 'Botanical Linen', bg: '#E7ECE5', card: '#F7F9F6', text: '#1B261C', accent: '#4F6D52' },
    { id: 'bold_headline', label: 'Bold Headline', bg: '#1A1815', card: '#26231F', text: '#FFFFFF', accent: '#E09F3E' },
]

const VISUAL_STYLES = [
    { value: 'editorial_studio', label: 'Editorial Studio' },
    { value: 'minimalist_plinth', label: 'Minimalist Plinth' },
    { value: 'warm_lifestyle', label: 'Warm Lifestyle' },
    { value: 'dramatic_luxury', label: 'Dramatic Luxury' },
    { value: 'botanical_natural', label: 'Botanical Natural' },
    { value: 'bold_commercial', label: 'Bold Commercial' },
]

export interface PosterBriefContext {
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
    objective_budget?: {
        objective?: string
        platforms?: string[]
        currency?: string
    }
    tone_language?: {
        tone?: string
        language?: string
    }
}

interface PosterStudioProps {
    campaignId?: string
    defaultHeadline: string
    defaultSubheadline: string
    assetIds: string[]
    brief?: PosterBriefContext
    onPosterSaved?: () => void
    externalProductAssetId?: string | null
    externalQrAssetId?: string | null
}

interface AssetMetadata {
    id: string
    kind: 'product_photo' | 'logo' | 'ai_bg' | 'poster_export'
    dominant_colors: string[]
    is_mock?: boolean
    provider?: string | null
    model?: string | null
    prompt?: string | null
    style?: string | null
    aspect_ratio?: string | null
    warning?: string | null
    created_at?: string
}

interface AiImageStatus {
    provider: string
    model: string | null
    configured: boolean
    is_mock: boolean
    missing_key?: boolean
    missing_model?: boolean
    supports_reference_images?: boolean
}

function buildAutoPrompt(
    brief: PosterBriefContext | undefined,
    style: string,
    aspectRatio: string,
    headline: string,
): string {
    const styleLabel = VISUAL_STYLES.find((s) => s.value === style)?.label || 'Editorial Studio'
    if (!brief) {
        return `${styleLabel} promotional poster background for "${headline}", ${aspectRatio} aspect ratio, clean composition with clear lower margin for headline and CTA, no embedded text.`
    }
    const { product, audience, objective_budget, tone_language } = brief
    const audienceParts = [
        audience?.age_groups?.length ? `ages ${audience.age_groups.join(', ')}` : '',
        audience?.customer_categories?.length ? audience.customer_categories.join(', ') : '',
        audience?.interests?.length ? `interested in ${audience.interests.slice(0, 4).join(', ')}` : '',
        audience?.location ? `in ${audience.location}` : '',
    ].filter(Boolean)

    const lines = [
        `${styleLabel} commercial photography background for ${product.name} (${product.category}).`,
        product.description ? `Product context: ${product.description.slice(0, 220)}.` : '',
        product.usp ? `Highlight: ${product.usp}.` : '',
        audienceParts.length ? `Target audience: ${audienceParts.join('; ')}.` : '',
        objective_budget?.objective ? `Campaign objective: ${objective_budget.objective}.` : '',
        tone_language?.tone ? `Mood & tone: ${tone_language.tone}.` : '',
        `Composition: ${aspectRatio} frame with balanced negative space along the bottom third for editable headline, logo, and CTA text. No embedded text or watermarks.`,
    ].filter(Boolean)

    return lines.join(' ')
}

export function PosterStudio({
    campaignId,
    defaultHeadline,
    defaultSubheadline,
    assetIds,
    brief,
    onPosterSaved,
    externalProductAssetId,
    externalQrAssetId,
}: PosterStudioProps) {
    const token = useAuthStore((s) => s.token)
    const pushToast = useToastStore((s) => s.push)

    // Compositor state
    const [templateId, setTemplateId] = useState('editorial_ivory')
    const [aspectRatio, setAspectRatio] = useState<'1:1' | '4:5' | '9:16' | '16:9'>('1:1')
    const [headline, setHeadline] = useState(defaultHeadline)
    const [subheadline, setSubheadline] = useState(defaultSubheadline)
    const [ctaText, setCtaText] = useState('Shop Now')
    const [pos, setPos] = useState({ x: 0.5, y: 0.46 })
    const [dragging, setDragging] = useState(false)
    const [exporting, setExporting] = useState(false)
    const [previewImages, setPreviewImages] = useState<{ product?: string; logo?: string }>({})
    const [productAssetId, setProductAssetId] = useState<string | null>(null)
    const [logoAssetId, setLogoAssetId] = useState<string | null>(null)
    const [qrAssetId, setQrAssetId] = useState<string | null>(null)
    const [qrPreviewUrl, setQrPreviewUrl] = useState<string | null>(null)
    const [qrSizePct, setQrSizePct] = useState(0.16)
    const [qrOffsetX, setQrOffsetX] = useState(0.86)
    const [qrOffsetY, setQrOffsetY] = useState(0.84)
    const [logoColors, setLogoColors] = useState<string[]>([])
    const [accentOverride, setAccentOverride] = useState('')
    const [marketingTreatment, setMarketingTreatment] = useState('launch')

    // AI Image Generation state
    const [imageSource, setImageSource] = useState<'uploaded' | 'ai_generated'>('uploaded')
    const [aiStatus, setAiStatus] = useState<AiImageStatus | null>(null)
    const [visualStyle, setVisualStyle] = useState('editorial_studio')
    const [promptEdited, setPromptEdited] = useState(false)
    const [prompt, setPrompt] = useState(() =>
        buildAutoPrompt(brief, 'editorial_studio', '1:1', defaultHeadline),
    )
    const [useReferenceImage, setUseReferenceImage] = useState(true)
    const [generating, setGenerating] = useState(false)
    const [genError, setGenError] = useState<string | null>(null)
    const [generatedAssets, setGeneratedAssets] = useState<AssetMetadata[]>([])
    const [generatedUrls, setGeneratedUrls] = useState<Record<string, string>>({})
    const [selectedAiAssetId, setSelectedAiAssetId] = useState<string | null>(null)
    const [aiUsageMode, setAiUsageMode] = useState<'background' | 'hero'>('background')
    const [zoomAssetId, setZoomAssetId] = useState<string | null>(null)

    const assetKey = assetIds.join(',')
    const tpl = TEMPLATES.find((t) => t.id === templateId) || TEMPLATES[0]
    const accent = accentOverride || tpl.accent
    const aspectClass =
        aspectRatio === '1:1'
            ? 'aspect-square max-w-sm'
            : aspectRatio === '4:5'
                ? 'aspect-[4/5] max-w-sm'
                : aspectRatio === '9:16'
                    ? 'aspect-[9/16] max-w-[260px]'
                    : 'aspect-video max-w-lg'

    const autoPrompt = useMemo(
        () => buildAutoPrompt(brief, visualStyle, aspectRatio, headline),
        [brief, visualStyle, aspectRatio, headline],
    )

    useEffect(() => {
        if (!promptEdited) {
            setPrompt(autoPrompt)
        }
    }, [autoPrompt, promptEdited])

    // Load provider status
    useEffect(() => {
        let active = true
        apiFetch<AiImageStatus>('/assets/ai/status')
            .then((status) => {
                if (active) setAiStatus(status)
            })
            .catch(() => {
                // Non-blocking status lookup
            })
        return () => {
            active = false
        }
    }, [])

    // Helper to fetch an authenticated asset blob URL
    const fetchAssetBlobUrl = useCallback(
        async (id: string): Promise<string> => {
            const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
            const response = await fetch(`${base}/assets/${id}/file`, {
                headers: { Authorization: `Bearer ${token}` },
            })
            if (!response.ok) {
                throw new Error('Unable to load image asset preview')
            }
            return URL.createObjectURL(await response.blob())
        },
        [token],
    )

    // Load uploaded product & logo images
    useEffect(() => {
        let active = true
        let objectUrls: string[] = []
        setPreviewImages({})
        setLogoColors([])
        setProductAssetId(null)
        setLogoAssetId(null)

        const loadImages = async () => {
            const ids = [...new Set(assetKey.split(',').filter(Boolean))]
            const results = await Promise.all(
                ids.map(async (id) => {
                    const asset = await apiFetch<AssetMetadata>(`/assets/${id}`)
                    const url = await fetchAssetBlobUrl(id)
                    return { ...asset, url }
                }),
            )
            if (!active) {
                results.forEach((result) => URL.revokeObjectURL(result.url))
                return
            }
            objectUrls = results.map((result) => result.url)
            const prod = results.find((r) => r.kind === 'product_photo')
            const logo = results.find((r) => r.kind === 'logo')
            setPreviewImages({ product: prod?.url, logo: logo?.url })
            setProductAssetId(prod?.id || null)
            setLogoAssetId(logo?.id || null)
            setLogoColors(logo?.dominant_colors || [])
        }

        if (assetKey) {
            loadImages().catch((err: Error) => {
                if (active) pushToast(err.message, 'error')
            })
        }

        return () => {
            active = false
            objectUrls.forEach((url) => URL.revokeObjectURL(url))
        }
    }, [assetKey, fetchAssetBlobUrl, pushToast])

    useEffect(() => {
        if (!externalProductAssetId) return
        let active = true
        let objUrl: string | null = null
        fetchAssetBlobUrl(externalProductAssetId)
            .then((url) => {
                if (!active) {
                    URL.revokeObjectURL(url)
                    return
                }
                objUrl = url
                setProductAssetId(externalProductAssetId)
                setPreviewImages((prev) => ({ ...prev, product: url }))
            })
            .catch(() => { })
        return () => {
            active = false
            if (objUrl) URL.revokeObjectURL(objUrl)
        }
    }, [externalProductAssetId, fetchAssetBlobUrl])

    useEffect(() => {
        if (!externalQrAssetId) return
        let active = true
        let objUrl: string | null = null
        fetchAssetBlobUrl(externalQrAssetId)
            .then((url) => {
                if (!active) {
                    URL.revokeObjectURL(url)
                    return
                }
                objUrl = url
                setQrAssetId(externalQrAssetId)
                setQrPreviewUrl(url)
            })
            .catch(() => { })
        return () => {
            active = false
            if (objUrl) URL.revokeObjectURL(objUrl)
        }
    }, [externalQrAssetId, fetchAssetBlobUrl])

    // Load previously generated AI images for this campaign
    useEffect(() => {
        if (!campaignId) return
        let active = true
        const created: string[] = []

        const loadGenerated = async () => {
            const items = await apiFetch<AssetMetadata[]>(`/assets/campaign/${campaignId}/generated`)
            const urlMap: Record<string, string> = {}
            await Promise.all(
                items.map(async (item) => {
                    try {
                        const url = await fetchAssetBlobUrl(item.id)
                        created.push(url)
                        urlMap[item.id] = url
                    } catch {
                        // Skip missing files
                    }
                }),
            )
            if (!active) {
                created.forEach((u) => URL.revokeObjectURL(u))
                return
            }
            setGeneratedAssets(items.filter((i) => Boolean(urlMap[i.id])))
            setGeneratedUrls((prev) => ({ ...prev, ...urlMap }))
            if (items.length > 0 && !selectedAiAssetId) {
                setSelectedAiAssetId(items[0].id)
            }
        }

        loadGenerated().catch(() => {
            // Ignore if endpoint unavailable during mock loading
        })

        return () => {
            active = false
        }
    }, [campaignId, fetchAssetBlobUrl]) // eslint-disable-line react-hooks/exhaustive-deps

    const selectedAiAsset = generatedAssets.find((a) => a.id === selectedAiAssetId) || null
    const selectedAiUrl = selectedAiAsset ? generatedUrls[selectedAiAsset.id] : undefined
    const activeBackgroundUrl = imageSource === 'ai_generated' ? selectedAiUrl : undefined
    const showProductOverlay =
        imageSource === 'uploaded' || (imageSource === 'ai_generated' && aiUsageMode === 'background')

    const handleGenerateImage = async () => {
        if (!campaignId) {
            setGenError('Save the campaign before generating AI images.')
            return
        }
        if (prompt.trim().length < 3) {
            setGenError('Please enter a descriptive image prompt.')
            return
        }
        setGenerating(true)
        setGenError(null)
        try {
            const refSupported = aiStatus?.supports_reference_images !== false
            const refIds = refSupported && useReferenceImage && productAssetId ? [productAssetId] : []
            const created = await apiFetch<AssetMetadata>(`/generate/campaigns/${campaignId}/image`, {
                method: 'POST',
                body: JSON.stringify({
                    prompt: prompt.trim(),
                    style: visualStyle,
                    aspect_ratio: aspectRatio,
                    reference_asset_ids: refIds,
                }),
            })
            const blobUrl = await fetchAssetBlobUrl(created.id)
            setGeneratedAssets((prev) => [created, ...prev.filter((a) => a.id !== created.id)])
            setGeneratedUrls((prev) => ({ ...prev, [created.id]: blobUrl }))
            setSelectedAiAssetId(created.id)
            setImageSource('ai_generated')
            onPosterSaved?.()
            const providerLabel =
                created.provider === 'huggingface'
                    ? 'Hugging Face'
                    : created.provider === 'gemini'
                        ? 'Gemini'
                        : 'Mock'
            pushToast(
                created.is_mock
                    ? 'Mock preview generated (configure IMAGE_PROVIDER=huggingface or gemini for live AI)'
                    : created.warning
                        ? `${providerLabel} image generated — ${created.warning}`
                        : `${providerLabel} promotional image generated`,
                created.is_mock ? 'default' : 'success',
            )
        } catch (err) {
            const msg =
                err instanceof ApiError
                    ? err.message
                    : (err as Error).message || 'Image generation failed. Please try again.'
            setGenError(msg)
            pushToast(msg, 'error')
        } finally {
            setGenerating(false)
        }
    }

    const handleDownloadGenerated = (asset: AssetMetadata) => {
        const url = generatedUrls[asset.id]
        if (!url) return
        const a = document.createElement('a')
        a.href = url
        a.download = `${asset.is_mock ? 'mock-preview' : 'atelier-ai'}-${(asset.aspect_ratio || aspectRatio).replace(':', 'x')}.png`
        a.click()
    }

    const handleSavePosterToCampaign = async () => {
        if (!campaignId) return
        try {
            const campaign = await apiFetch<{ outputs?: Record<string, unknown> }>(`/campaigns/${campaignId}`)
            const existingOutputs = campaign.outputs || {}
            const posterEntry = {
                id: 'poster-studio-main',
                template_id: templateId,
                aspect_ratio: aspectRatio,
                headline,
                subheadline,
                cta_text: ctaText,
                image_source: imageSource,
                background_asset_id: imageSource === 'ai_generated' ? selectedAiAssetId : null,
                show_product_overlay: showProductOverlay,
                accent_override: accentOverride || null,
                product_offset_x: pos.x,
                product_offset_y: pos.y,
            }
            await apiFetch(`/campaigns/${campaignId}`, {
                method: 'PATCH',
                body: JSON.stringify({
                    outputs: {
                        ...existingOutputs,
                        posters: [posterEntry],
                    },
                }),
            })
            onPosterSaved?.()
            pushToast('Poster saved to campaign for ZIP export', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const handleExportPng = async () => {
        setExporting(true)
        try {
            const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
            const res = await fetch(`${base}/assets/posters/render`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `Bearer ${token}`,
                },
                body: JSON.stringify({
                    template_id: templateId,
                    aspect_ratio: aspectRatio,
                    headline,
                    subheadline,
                    cta_text: ctaText,
                    product_asset_id: productAssetId,
                    logo_asset_id: logoAssetId,
                    background_asset_id: imageSource === 'ai_generated' ? selectedAiAssetId : null,
                    qr_asset_id: qrAssetId,
                    show_product_overlay: showProductOverlay,
                    accent_override: accentOverride || null,
                    product_offset_x: pos.x,
                    product_offset_y: pos.y,
                    qr_offset_x: qrOffsetX,
                    qr_offset_y: qrOffsetY,
                    qr_size_pct: qrSizePct,
                }),
            })
            if (!res.ok) {
                const errPayload = await res.json().catch(() => ({}))
                throw new Error(errPayload?.error?.message || 'Failed to render poster')
            }
            const blob = await res.blob()
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `atelier-poster-${aspectRatio.replace(':', 'x')}.png`
            a.click()
            URL.revokeObjectURL(url)
            pushToast('Poster PNG exported', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setExporting(false)
        }
    }

    const zoomAsset = generatedAssets.find((a) => a.id === zoomAssetId) || null

    return (
        <div className="space-y-6">
            {/* AI Image Generation Section */}
            <Card elevated className="p-6 space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                        <div className="flex items-center gap-2">
                            <Sparkles className="h-5 w-5 text-[var(--atelier-primary)]" />
                            <h3 className="text-2xl font-semibold">AI Image Generation</h3>
                        </div>
                        <p className="mt-1 text-xs text-[var(--atelier-muted)]">
                            Generate promotional visuals from your campaign brief and optional product reference photos.
                        </p>
                    </div>
                    {aiStatus && (
                        <span
                            className={`rounded-full border px-3 py-1 text-xs font-semibold ${aiStatus.is_mock
                                    ? 'border-amber-600/40 bg-amber-500/10 text-amber-700'
                                    : aiStatus.configured
                                        ? 'border-emerald-600/40 bg-emerald-500/10 text-emerald-700'
                                        : 'border-red-600/40 bg-red-500/10 text-red-700'
                                }`}
                        >
                            {aiStatus.is_mock
                                ? 'Mock Mode · Preview Only'
                                : aiStatus.configured
                                    ? `${aiStatus.provider === 'huggingface' ? 'Live Hugging Face' : 'Live Gemini'} · ${aiStatus.model}`
                                    : aiStatus.missing_key
                                        ? aiStatus.provider === 'huggingface'
                                            ? 'HF Token Missing'
                                            : 'Gemini Key Missing'
                                        : aiStatus.provider === 'huggingface'
                                            ? 'HF Model Missing'
                                            : 'Gemini Model Missing'}
                        </span>
                    )}
                </div>

                {/* Image Source Toggle */}
                <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)] mr-2">
                        Image source
                    </span>
                    <button
                        type="button"
                        onClick={() => setImageSource('uploaded')}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${imageSource === 'uploaded'
                                ? 'border-[var(--atelier-primary)] bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)]'
                                : 'border-[var(--atelier-border)] bg-[var(--atelier-surface)] text-[var(--atelier-text)] hover:border-[var(--atelier-primary)]'
                            }`}
                    >
                        <Upload className="h-3.5 w-3.5" />
                        Uploaded Image
                    </button>
                    <button
                        type="button"
                        onClick={() => setImageSource('ai_generated')}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${imageSource === 'ai_generated'
                                ? 'border-[var(--atelier-primary)] bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)]'
                                : 'border-[var(--atelier-border)] bg-[var(--atelier-surface)] text-[var(--atelier-text)] hover:border-[var(--atelier-primary)]'
                            }`}
                    >
                        <Sparkles className="h-3.5 w-3.5" />
                        AI Generated Image
                    </button>
                </div>

                <div className="grid gap-5 lg:grid-cols-3">
                    <div className="lg:col-span-2 space-y-4">
                        <div className="grid gap-4 sm:grid-cols-2">
                            <Select
                                label="Visual style"
                                value={visualStyle}
                                onChange={(e) => setVisualStyle(e.target.value)}
                                options={VISUAL_STYLES}
                            />
                            <Select
                                label="Generation aspect ratio"
                                value={aspectRatio}
                                onChange={(e) => setAspectRatio(e.target.value as typeof aspectRatio)}
                                options={[
                                    { value: '1:1', label: '1:1 Square' },
                                    { value: '4:5', label: '4:5 Portrait (IG)' },
                                    { value: '9:16', label: '9:16 Story / Reel' },
                                    { value: '16:9', label: '16:9 Landscape' },
                                ]}
                            />
                        </div>

                        <div className="space-y-1.5">
                            <div className="flex items-center justify-between gap-2">
                                <label
                                    htmlFor="ai-image-prompt"
                                    className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]"
                                >
                                    Editable image prompt
                                </label>
                                {promptEdited && (
                                    <button
                                        type="button"
                                        onClick={() => {
                                            setPromptEdited(false)
                                            setPrompt(autoPrompt)
                                        }}
                                        className="inline-flex items-center gap-1 text-xs font-medium text-[var(--atelier-primary)] hover:underline"
                                    >
                                        <RotateCcw className="h-3 w-3" /> Reset from brief
                                    </button>
                                )}
                            </div>
                            <textarea
                                id="ai-image-prompt"
                                rows={4}
                                value={prompt}
                                onChange={(e) => {
                                    setPromptEdited(true)
                                    setPrompt(e.target.value)
                                }}
                                className="w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-2.5 text-sm leading-relaxed text-[var(--atelier-text)] focus:border-[var(--atelier-primary)] focus:outline-none"
                                placeholder="Describe the promotional visual, lighting, mood, and composition..."
                            />
                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-3">
                            <label className="inline-flex items-center gap-2 text-xs text-[var(--atelier-text)] cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={aiStatus?.supports_reference_images !== false && useReferenceImage}
                                    disabled={!productAssetId || aiStatus?.supports_reference_images === false}
                                    onChange={(e) => setUseReferenceImage(e.target.checked)}
                                    className="h-4 w-4 rounded border-[var(--atelier-border)] accent-[var(--atelier-primary)]"
                                />
                                <span>
                                    {aiStatus?.supports_reference_images === false
                                        ? `Reference-image conditioning is not supported by ${aiStatus.model || 'this text-to-image model'} (prompt only)`
                                        : productAssetId
                                            ? 'Use uploaded product photo as reference image'
                                            : 'Upload a product photo in Brief to enable reference image'}
                                </span>
                            </label>

                            <div className="flex flex-wrap items-center gap-2">
                                <Button
                                    loading={generating}
                                    onClick={handleGenerateImage}
                                    disabled={generating}
                                >
                                    {generating ? (
                                        <>
                                            <Loader2 className="h-4 w-4 animate-spin" /> Generating...
                                        </>
                                    ) : (
                                        <>
                                            <Sparkles className="h-4 w-4" /> Generate AI Image
                                        </>
                                    )}
                                </Button>
                                {selectedAiAsset && (
                                    <Button
                                        variant="secondary"
                                        onClick={handleGenerateImage}
                                        disabled={generating}
                                    >
                                        <RefreshCw className="h-4 w-4" /> Regenerate Image
                                    </Button>
                                )}
                            </div>
                        </div>

                        {genError && (
                            <div
                                role="alert"
                                className="flex items-start gap-2.5 rounded-xl border border-red-600/40 bg-red-500/10 p-3 text-xs text-red-700"
                            >
                                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                                <div>
                                    <p className="font-semibold">Image generation error</p>
                                    <p className="mt-0.5 leading-relaxed">{genError}</p>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Generated Image Preview Panel */}
                    <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-3 flex flex-col gap-3">
                        <div className="relative flex-1 min-h-[220px] rounded-lg overflow-hidden border border-[var(--atelier-border)] bg-[var(--atelier-surface)] flex items-center justify-center">
                            {generating ? (
                                <div className="flex flex-col items-center gap-2 px-4 text-center">
                                    <Loader2 className="h-7 w-7 animate-spin text-[var(--atelier-primary)]" />
                                    <p className="text-xs font-medium">
                                        {aiStatus?.is_mock
                                            ? 'Rendering mock studio preview…'
                                            : `Generating with ${aiStatus?.provider === 'huggingface' ? 'Hugging Face' : 'Gemini'} (${aiStatus?.model || 'default'})…`}
                                    </p>
                                </div>
                            ) : selectedAiUrl && selectedAiAsset ? (
                                <>
                                    <img
                                        src={selectedAiUrl}
                                        alt={selectedAiAsset.is_mock ? 'Mock generated preview' : 'AI generated promotional visual'}
                                        className="h-full w-full max-h-[280px] object-contain"
                                    />
                                    {selectedAiAsset.is_mock && (
                                        <span className="absolute left-2 top-2 rounded-full bg-amber-600 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white shadow">
                                            Mock Preview
                                        </span>
                                    )}
                                </>
                            ) : (
                                <div className="flex flex-col items-center gap-2 px-4 text-center text-[var(--atelier-muted)]">
                                    <ImageIcon className="h-8 w-8 opacity-40" />
                                    <p className="text-xs">
                                        Click <strong>Generate AI Image</strong> to create a promotional visual for this campaign.
                                    </p>
                                </div>
                            )}
                        </div>

                        {selectedAiAsset && selectedAiUrl && (
                            <div className="space-y-2">
                                {selectedAiAsset.provider && (
                                    <p className="text-[10px] text-[var(--atelier-muted)] truncate">
                                        Provider: <strong className="capitalize">{selectedAiAsset.provider}</strong>
                                        {selectedAiAsset.model ? ` · ${selectedAiAsset.model}` : ''}
                                    </p>
                                )}
                                {selectedAiAsset.warning && (
                                    <p className="rounded-lg border border-amber-600/30 bg-amber-500/10 px-2.5 py-1.5 text-[10px] text-amber-800 leading-snug">
                                        {selectedAiAsset.warning}
                                    </p>
                                )}
                                <div className="flex flex-wrap gap-1.5">
                                    <Button
                                        size="sm"
                                        variant={imageSource === 'ai_generated' && aiUsageMode === 'background' ? 'primary' : 'secondary'}
                                        onClick={() => {
                                            setImageSource('ai_generated')
                                            setAiUsageMode('background')
                                        }}
                                    >
                                        <Layers className="h-3.5 w-3.5" /> Poster Background
                                    </Button>
                                    <Button
                                        size="sm"
                                        variant={imageSource === 'ai_generated' && aiUsageMode === 'hero' ? 'primary' : 'secondary'}
                                        onClick={() => {
                                            setImageSource('ai_generated')
                                            setAiUsageMode('hero')
                                        }}
                                    >
                                        <ImageIcon className="h-3.5 w-3.5" /> Promotional Visual
                                    </Button>
                                </div>
                                <div className="flex items-center gap-1.5">
                                    <Button size="sm" variant="ghost" onClick={() => setZoomAssetId(selectedAiAsset.id)}>
                                        <Eye className="h-3.5 w-3.5" /> Preview
                                    </Button>
                                    <Button size="sm" variant="ghost" onClick={() => handleDownloadGenerated(selectedAiAsset)}>
                                        <Download className="h-3.5 w-3.5" /> Download
                                    </Button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Saved campaign AI image history */}
                {generatedAssets.length > 0 && (
                    <div className="space-y-2 border-t border-[var(--atelier-border)] pt-4">
                        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                            Saved generated visuals ({generatedAssets.length})
                        </p>
                        <div className="flex gap-3 overflow-x-auto pb-1">
                            {generatedAssets.map((asset) => {
                                const url = generatedUrls[asset.id]
                                const isSelected = asset.id === selectedAiAssetId
                                return (
                                    <button
                                        key={asset.id}
                                        type="button"
                                        onClick={() => {
                                            setSelectedAiAssetId(asset.id)
                                            setImageSource('ai_generated')
                                        }}
                                        className={`relative shrink-0 h-16 w-16 rounded-lg overflow-hidden border-2 transition ${isSelected
                                                ? 'border-[var(--atelier-primary)] ring-2 ring-[var(--atelier-primary)]/20'
                                                : 'border-[var(--atelier-border)] opacity-80 hover:opacity-100'
                                            }`}
                                        title={asset.is_mock ? 'Mock preview' : asset.prompt || 'AI generated visual'}
                                    >
                                        {url && <img src={url} alt="Generated thumbnail" className="h-full w-full object-cover" />}
                                        {asset.is_mock && (
                                            <span className="absolute bottom-0 inset-x-0 bg-amber-600/90 text-[8px] font-bold text-white text-center uppercase">
                                                Mock
                                            </span>
                                        )}
                                    </button>
                                )
                            })}
                        </div>
                    </div>
                )}
            </Card>

            {/* Existing Poster Compositor */}
            <div className="grid gap-6 lg:grid-cols-2">
                <Card elevated className="p-6 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-2xl font-semibold">Poster Compositor</h3>
                        <span className="text-xs font-medium text-[var(--atelier-muted)]">
                            Source: {imageSource === 'ai_generated' && activeBackgroundUrl ? 'AI Visual' : 'Template + Upload'}
                        </span>
                    </div>
                    <div className="grid gap-4 sm:grid-cols-2">
                        <Select
                            label="Template (6 curated)"
                            value={templateId}
                            onChange={(e) => setTemplateId(e.target.value)}
                            options={TEMPLATES.map((t) => ({ value: t.id, label: t.label }))}
                        />
                        <Select
                            label="Aspect Ratio"
                            value={aspectRatio}
                            onChange={(e) => setAspectRatio(e.target.value as typeof aspectRatio)}
                            options={[
                                { value: '1:1', label: '1:1 Square' },
                                { value: '4:5', label: '4:5 Portrait (IG)' },
                                { value: '9:16', label: '9:16 Story / Reel' },
                                { value: '16:9', label: '16:9 Landscape' },
                            ]}
                        />
                    </div>
                    <Select
                        label="Campaign accent"
                        value={accentOverride}
                        onChange={(e) => setAccentOverride(e.target.value)}
                        options={[
                            { value: '', label: `Template default (${tpl.accent})` },
                            ...logoColors.map((color) => ({ value: color, label: `Logo palette ${color}` })),
                        ]}
                    />
                    <Select
                        label="Marketing treatment"
                        value={marketingTreatment}
                        onChange={(e) => setMarketingTreatment(e.target.value)}
                        options={[
                            { value: 'launch', label: 'Launch: hero + clear CTA' },
                            { value: 'benefit', label: 'Benefit: proof-led callouts' },
                            { value: 'editorial', label: 'Editorial: premium story frame' },
                        ]}
                    />
                    <Input label="Headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
                    <Input label="Subheadline" value={subheadline} onChange={(e) => setSubheadline(e.target.value)} />
                    <Input label="Call to Action" value={ctaText} onChange={(e) => setCtaText(e.target.value)} />
                    {qrAssetId && (
                        <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-3 space-y-2 text-xs">
                            <div className="flex items-center justify-between">
                                <span className="font-semibold">QR Code Overlay Active</span>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setQrAssetId(null)
                                        setQrPreviewUrl(null)
                                    }}
                                    className="text-red-500 hover:underline cursor-pointer"
                                >
                                    Remove QR
                                </button>
                            </div>
                            <div className="grid grid-cols-3 gap-2">
                                <label className="space-y-1">
                                    <span className="text-[var(--atelier-muted)]">Size ({Math.round(qrSizePct * 100)}%)</span>
                                    <input
                                        type="range"
                                        min={0.1}
                                        max={0.26}
                                        step={0.02}
                                        value={qrSizePct}
                                        onChange={(e) => setQrSizePct(Number(e.target.value))}
                                        className="w-full accent-[var(--atelier-primary)]"
                                    />
                                </label>
                                <label className="space-y-1">
                                    <span className="text-[var(--atelier-muted)]">X ({Math.round(qrOffsetX * 100)}%)</span>
                                    <input
                                        type="range"
                                        min={0.15}
                                        max={0.9}
                                        step={0.05}
                                        value={qrOffsetX}
                                        onChange={(e) => setQrOffsetX(Number(e.target.value))}
                                        className="w-full accent-[var(--atelier-primary)]"
                                    />
                                </label>
                                <label className="space-y-1">
                                    <span className="text-[var(--atelier-muted)]">Y ({Math.round(qrOffsetY * 100)}%)</span>
                                    <input
                                        type="range"
                                        min={0.2}
                                        max={0.9}
                                        step={0.05}
                                        value={qrOffsetY}
                                        onChange={(e) => setQrOffsetY(Number(e.target.value))}
                                        className="w-full accent-[var(--atelier-primary)]"
                                    />
                                </label>
                            </div>
                        </div>
                    )}
                    <p className="text-xs text-[var(--atelier-muted)]">
                        Build a marketing asset with a clear visual hierarchy: brand cue, hero product, benefit message, and conversion CTA. Drag the product frame inside the middle zone to refine placement without overlapping the headline.
                    </p>
                    <div className="flex flex-wrap gap-2">
                        <Button loading={exporting} onClick={handleExportPng}>
                            <Download className="h-4 w-4" />
                            Export PNG
                        </Button>
                        {campaignId && (
                            <Button variant="secondary" onClick={handleSavePosterToCampaign}>
                                Save Poster for ZIP Export
                            </Button>
                        )}
                    </div>
                </Card>

                {/* Live Poster Preview — Non-overlapping 3-band layout */}
                <div className="flex items-center justify-center rounded-2xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-6">
                    <div
                        className={`relative w-full ${aspectClass} rounded-xl p-4 shadow-xl select-none overflow-hidden`}
                        style={{ backgroundColor: tpl.bg }}
                    >
                        {/* Optional AI Background Image */}
                        {activeBackgroundUrl && (
                            <>
                                <img
                                    src={activeBackgroundUrl}
                                    alt="AI generated poster background"
                                    className="absolute inset-0 h-full w-full object-cover"
                                />
                                <div
                                    className="absolute inset-0"
                                    style={{
                                        background:
                                            'linear-gradient(to bottom, rgba(15,14,12,0.08) 0%, rgba(15,14,12,0.12) 48%, rgba(15,14,12,0.82) 100%)',
                                    }}
                                />
                            </>
                        )}

                        {!activeBackgroundUrl && (
                            <div
                                className="absolute inset-0 opacity-20"
                                style={{ background: `radial-gradient(circle at 80% 18%, ${accent}, transparent 35%)` }}
                            />
                        )}

                        <div
                            className="relative z-10 h-full w-full rounded-lg border-2 p-4 flex flex-col overflow-hidden"
                            style={{
                                backgroundColor: activeBackgroundUrl ? 'transparent' : tpl.card,
                                borderColor: accent,
                                color: activeBackgroundUrl ? '#FFFFFF' : tpl.text,
                            }}
                        >
                            {/* Band 1: Header (Logo + Campaign Badge) */}
                            <div className="shrink-0 flex items-center justify-between gap-2 pb-2">
                                <div className="flex items-center gap-2 min-w-0">
                                    {previewImages.logo ? (
                                        <img
                                            src={previewImages.logo}
                                            alt="Campaign logo"
                                            className="h-8 w-8 object-contain shrink-0 rounded bg-white/80 p-0.5"
                                        />
                                    ) : (
                                        <span className="text-[10px] uppercase tracking-widest opacity-80 truncate">
                                            Atelier Studio
                                        </span>
                                    )}
                                </div>
                                <span
                                    className="shrink-0 rounded-full px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider"
                                    style={{ backgroundColor: accent, color: activeBackgroundUrl ? '#FFFFFF' : tpl.card }}
                                >
                                    {marketingTreatment === 'benefit'
                                        ? 'Designed to convert'
                                        : marketingTreatment === 'editorial'
                                            ? 'The journal edit'
                                            : 'Now available'}
                                </span>
                            </div>

                            {/* Band 2: Safe Middle Product Zone (never overlaps headline) */}
                            <div
                                onPointerMove={(e) => {
                                    if (!dragging) return
                                    const rect = e.currentTarget.getBoundingClientRect()
                                    const x = Math.min(0.75, Math.max(0.25, (e.clientX - rect.left) / rect.width))
                                    const y = Math.min(0.75, Math.max(0.25, (e.clientY - rect.top) / rect.height))
                                    setPos({ x, y })
                                }}
                                onPointerUp={() => setDragging(false)}
                                onPointerLeave={() => setDragging(false)}
                                className="relative flex-1 min-h-[110px] my-1 overflow-hidden"
                            >
                                {showProductOverlay && (
                                    <div
                                        onPointerDown={() => setDragging(true)}
                                        style={{ left: `${pos.x * 100}%`, top: `${pos.y * 100}%` }}
                                        className="absolute -translate-x-1/2 -translate-y-1/2 cursor-grab active:cursor-grabbing w-[64%] h-[86%] flex items-center justify-center"
                                    >
                                        {previewImages.product ? (
                                            <img
                                                src={previewImages.product}
                                                alt="Product photo preview; drag to reposition"
                                                draggable={false}
                                                className="max-h-full max-w-full object-contain pointer-events-none drop-shadow-md"
                                            />
                                        ) : (
                                            <div className="rounded-lg border border-dashed px-3 py-2 text-xs font-medium backdrop-blur-xs">
                                                Product Frame (Drag)
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>

                            {/* Band 3: Bottom Text Stack (always below product frame) */}
                            <div className="shrink-0 space-y-1.5 pt-2 relative z-10">
                                {marketingTreatment === 'benefit' && (
                                    <p
                                        className="text-[10px] uppercase tracking-widest font-bold"
                                        style={{ color: activeBackgroundUrl ? '#F3EDE0' : accent }}
                                    >
                                        Made for the way you live
                                    </p>
                                )}
                                <p className="font-editorial text-xl sm:text-2xl font-bold leading-tight line-clamp-2">
                                    {headline}
                                </p>
                                {subheadline && (
                                    <p
                                        className="text-xs font-medium line-clamp-2"
                                        style={{ color: activeBackgroundUrl ? '#F3EDE0' : accent }}
                                    >
                                        {subheadline}
                                    </p>
                                )}
                                <div className="pt-1">
                                    <span
                                        className="inline-block rounded-lg px-4 py-2 text-xs font-semibold shadow-lg"
                                        style={{ backgroundColor: accent, color: activeBackgroundUrl ? '#FFFFFF' : tpl.card }}
                                    >
                                        {ctaText}
                                    </span>
                                </div>
                            </div>

                            {qrPreviewUrl && (
                                <img
                                    src={qrPreviewUrl}
                                    alt="Poster QR Code"
                                    className="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-1/2 rounded bg-white/90 p-1 shadow-md"
                                    style={{
                                        left: `${qrOffsetX * 100}%`,
                                        top: `${qrOffsetY * 100}%`,
                                        width: `${qrSizePct * 100}%`,
                                        height: 'auto',
                                    }}
                                />
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* Zoom Preview Modal */}
            <Modal
                open={Boolean(zoomAsset)}
                onClose={() => setZoomAssetId(null)}
                title={zoomAsset?.is_mock ? 'Mock Generated Preview' : 'AI Generated Promotional Visual'}
            >
                {zoomAsset && generatedUrls[zoomAsset.id] && (
                    <div className="space-y-4">
                        <div className="relative rounded-xl overflow-hidden border border-[var(--atelier-border)] bg-[var(--atelier-bg)] flex items-center justify-center max-h-[65vh]">
                            <img
                                src={generatedUrls[zoomAsset.id]}
                                alt="Full size generated visual"
                                className="max-h-[65vh] w-auto object-contain"
                            />
                            {zoomAsset.is_mock && (
                                <span className="absolute left-3 top-3 rounded-full bg-amber-600 px-3 py-1 text-xs font-bold uppercase tracking-wider text-white">
                                    Mock Preview · Not AI Generated
                                </span>
                            )}
                        </div>
                        {zoomAsset.prompt && (
                            <p className="text-xs text-[var(--atelier-muted)] leading-relaxed">
                                <strong>Prompt:</strong> {zoomAsset.prompt}
                            </p>
                        )}
                        <div className="flex justify-end gap-2">
                            <Button variant="secondary" onClick={() => handleDownloadGenerated(zoomAsset)}>
                                <Download className="h-4 w-4" /> Download Image
                            </Button>
                            <Button onClick={() => setZoomAssetId(null)}>Close</Button>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    )
}
