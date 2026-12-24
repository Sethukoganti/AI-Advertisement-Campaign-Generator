import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

const TEMPLATES = [
  { id: 'editorial_ivory', label: 'Editorial Ivory', bg: '#F6F1E7', card: '#FFFCF5', text: '#1C1A17', accent: '#7B2D26' },
  { id: 'charcoal_gold', label: 'Charcoal & Gold', bg: '#0F0E0C', card: '#1A1815', text: '#F3EDE0', accent: '#D4AF6A' },
  { id: 'terracotta_atelier', label: 'Terracotta Atelier', bg: '#7B2D26', card: '#8C3830', text: '#FFFCF5', accent: '#D4AF6A' },
  { id: 'minimal_plinth', label: 'Minimal Plinth', bg: '#EFECE6', card: '#FFFFFF', text: '#1A1815', accent: '#B08D57' },
  { id: 'botanical_linen', label: 'Botanical Linen', bg: '#E7ECE5', card: '#F7F9F6', text: '#1B261C', accent: '#4F6D52' },
  { id: 'bold_headline', label: 'Bold Headline', bg: '#1A1815', card: '#26231F', text: '#FFFFFF', accent: '#E09F3E' },
]

interface PosterStudioProps {
  defaultHeadline: string
  defaultSubheadline: string
  assetIds: string[]
}

interface AssetMetadata {
  id: string
  kind: 'product_photo' | 'logo'
  dominant_colors: string[]
}

export function PosterStudio({ defaultHeadline, defaultSubheadline, assetIds }: PosterStudioProps) {
  const token = useAuthStore((s) => s.token)
  const pushToast = useToastStore((s) => s.push)
  const [templateId, setTemplateId] = useState('editorial_ivory')
  const [aspectRatio, setAspectRatio] = useState<'1:1' | '4:5' | '9:16' | '16:9'>('1:1')
  const [headline, setHeadline] = useState(defaultHeadline)
  const [subheadline, setSubheadline] = useState(defaultSubheadline)
  const [ctaText, setCtaText] = useState('Shop Now')
  const [pos, setPos] = useState({ x: 0.5, y: 0.42 })
  const [dragging, setDragging] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [previewImages, setPreviewImages] = useState<{ product?: string; logo?: string }>({})
  const [logoColors, setLogoColors] = useState<string[]>([])
  const [accentOverride, setAccentOverride] = useState('')
  const [marketingTreatment, setMarketingTreatment] = useState('launch')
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

  useEffect(() => {
    let active = true
    let objectUrls: string[] = []
    setPreviewImages({})
    setLogoColors([])

    const loadImages = async () => {
      const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
      const ids = [...new Set(assetKey.split(',').filter(Boolean))]
      const results = await Promise.all(
          ids.map(async (id) => {
            const asset = await apiFetch<AssetMetadata>(`/assets/${id}`)
            const response = await fetch(`${base}/assets/${id}/file`, {
              headers: { Authorization: `Bearer ${token}` },
            })
            if (!response.ok) {
              throw new Error(`Unable to preview uploaded ${asset.kind.replace('_', ' ')}`)
            }
            return {
              kind: asset.kind,
              dominant_colors: asset.dominant_colors,
              url: URL.createObjectURL(await response.blob()),
            }
          }),
      )
      if (!active) {
          results.forEach((result) => URL.revokeObjectURL(result.url))
          return
      }
      objectUrls = results.map((result) => result.url)
      setPreviewImages({
          product: results.find((result) => result.kind === 'product_photo')?.url,
          logo: results.find((result) => result.kind === 'logo')?.url,
      })
      setLogoColors(results.find((result) => result.kind === 'logo')?.dominant_colors || [])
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
  }, [assetKey, pushToast, token])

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
          product_asset_id: assetIds[0] || null,
          logo_asset_id: assetIds[1] || null,
          accent_override: accentOverride || null,
          product_offset_x: pos.x,
          product_offset_y: pos.y,
        }),
      })
      if (!res.ok) throw new Error('Failed to render poster')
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

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card elevated className="p-6 space-y-4">
        <h3 className="text-2xl font-semibold">Poster Compositor</h3>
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
        <p className="text-xs text-[var(--atelier-muted)]">
          Build a marketing asset with a visual hierarchy: brand cue, hero product, benefit message, and conversion CTA. Drag the product frame to refine the composition.
        </p>
        <Button loading={exporting} onClick={handleExportPng}>
          <Download className="h-4 w-4" />
          Export PNG
        </Button>
      </Card>

      <div className="flex items-center justify-center rounded-2xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-6">
        <div
          onPointerMove={(e) => {
            if (!dragging) return
            const rect = e.currentTarget.getBoundingClientRect()
            const x = Math.min(0.72, Math.max(0.28, (e.clientX - rect.left) / rect.width))
            const y = Math.min(0.79, Math.max(0.21, (e.clientY - rect.top) / rect.height))
            setPos({ x, y })
          }}
          onPointerUp={() => setDragging(false)}
          onPointerLeave={() => setDragging(false)}
          className={`relative w-full ${aspectClass} rounded-xl p-4 shadow-xl select-none overflow-hidden`}
          style={{ backgroundColor: tpl.bg }}
        >
          <div className="absolute inset-0 opacity-20" style={{ background: `radial-gradient(circle at 80% 18%, ${accent}, transparent 35%)` }} />
          <div
            className="relative h-full w-full rounded-lg border-2 p-5 flex flex-col justify-between"
            style={{ backgroundColor: tpl.card, borderColor: accent, color: tpl.text }}
          >
            <div className="relative z-10 flex items-center justify-between text-[10px] uppercase tracking-widest opacity-70">
              <span>{previewImages.logo ? 'Brand campaign' : 'Atelier Studio'}</span>
              <span className="rounded-full px-2 py-1 font-semibold" style={{ backgroundColor: accent, color: tpl.card }}>{marketingTreatment === 'benefit' ? 'Designed to convert' : marketingTreatment === 'editorial' ? 'The journal edit' : 'Now available'}</span>
            </div>
            {previewImages.logo && (
              <img
                src={previewImages.logo}
                alt="Campaign logo"
                className="absolute left-5 top-5 max-h-[10%] w-[14%] object-contain"
              />
            )}

            <div
              onPointerDown={() => setDragging(true)}
              style={{ left: `${pos.x * 100}%`, top: `${pos.y * 100}%` }}
              className="absolute -translate-x-1/2 -translate-y-1/2 cursor-grab active:cursor-grabbing w-[56%] h-[42%] flex items-center justify-center"
            >
              {previewImages.product ? (
                <img
                  src={previewImages.product}
                  alt="Product photo preview; drag to reposition"
                  draggable={false}
                  className="h-full w-full object-contain pointer-events-none"
                />
              ) : (
                <div className="rounded-lg border border-dashed px-4 py-3 text-xs font-medium backdrop-blur-xs">
                  Product Frame (Drag)
                </div>
              )}
            </div>

            <div className="mt-auto space-y-2 pt-24">
              {marketingTreatment === 'benefit' && <p className="text-[10px] uppercase tracking-widest font-bold" style={{ color: accent }}>Made for the way you live</p>}
              <p className="font-editorial text-2xl font-bold leading-tight">{headline}</p>
              {subheadline && (
                <p className="text-xs font-medium" style={{ color: accent }}>
                  {subheadline}
                </p>
              )}
              <span
                className="inline-block rounded-lg px-5 py-2.5 text-sm font-semibold shadow-lg"
                style={{ backgroundColor: accent, color: tpl.card }}
              >
                {ctaText}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
