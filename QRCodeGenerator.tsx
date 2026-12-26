import { useEffect, useState } from 'react'
import { CheckCircle2, Download, PlusCircle, QrCode, AlertTriangle } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface QRCodeResponse {
    asset: {
        id: string
        original_filename: string
        url: string
        width: number
        height: number
    }
    payload: string
    svg_data: string
    readability: {
        scannable: boolean
        contrast_ratio: number | null
        warnings: string[]
    }
}

interface QRCodeGeneratorProps {
    campaignId?: string
    defaultUrl?: string
    logoAssetId?: string
    onAddToPoster?: (assetId: string, readability: QRCodeResponse['readability']) => void
}

export function QRCodeGenerator({
    campaignId,
    defaultUrl = '',
    logoAssetId,
    onAddToPoster,
}: QRCodeGeneratorProps) {
    const token = useAuthStore((s) => s.token)
    const pushToast = useToastStore((s) => s.push)

    const [contentType, setContentType] = useState('url')
    const [content, setContent] = useState(defaultUrl || 'https://atelier.example.com')
    const [fgColor, setFgColor] = useState('#1C1A17')
    const [bgColor, setBgColor] = useState('#FFFFFF')
    const [transparentBg, setTransparentBg] = useState(false)
    const [size, setSize] = useState(512)
    const [errorCorrection, setErrorCorrection] = useState<'L' | 'M' | 'Q' | 'H'>('M')
    const [includeLogo, setIncludeLogo] = useState(false)
    const [utmSource, setUtmSource] = useState('')
    const [utmMedium, setUtmMedium] = useState('')
    const [utmCampaign, setUtmCampaign] = useState('')

    const [generating, setGenerating] = useState(false)
    const [result, setResult] = useState<QRCodeResponse | null>(null)
    const [previewUrl, setPreviewUrl] = useState<string | null>(null)

    useEffect(() => {
        let active = true
        let objectUrl: string | null = null
        async function loadPng() {
            if (!result?.asset.id) return
            const res = await fetch(`/api/v1/assets/${result.asset.id}/file`, {
                headers: token ? { Authorization: `Bearer ${token}` } : {},
            })
            if (!res.ok) return
            const blob = await res.blob()
            objectUrl = URL.createObjectURL(blob)
            if (active) setPreviewUrl(objectUrl)
        }
        loadPng()
        return () => {
            active = false
            if (objectUrl) URL.revokeObjectURL(objectUrl)
        }
    }, [result, token])

    const handleGenerate = async () => {
        if (!content.trim()) {
            pushToast('Enter QR content first.', 'error')
            return
        }
        setGenerating(true)
        try {
            const res = await apiFetch<QRCodeResponse>('/assets/qr-code', {
                method: 'POST',
                body: JSON.stringify({
                    campaign_id: campaignId,
                    content_type: contentType,
                    content,
                    foreground_color: fgColor,
                    background_color: bgColor,
                    transparent_background: transparentBg,
                    size,
                    error_correction: errorCorrection,
                    logo_asset_id: includeLogo && logoAssetId ? logoAssetId : null,
                    utm_source: utmSource || null,
                    utm_medium: utmMedium || null,
                    utm_campaign: utmCampaign || null,
                }),
            })
            setResult(res)
            pushToast('QR code generated', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setGenerating(false)
        }
    }

    const downloadPng = () => {
        if (!previewUrl || !result) return
        const a = document.createElement('a')
        a.href = previewUrl
        a.download = result.asset.original_filename || 'atelier-qr.png'
        a.click()
    }

    const downloadSvg = () => {
        if (!result?.svg_data) return
        const blob = new Blob([result.svg_data], { type: 'image/svg+xml' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = 'atelier-qr.svg'
        a.click()
        URL.revokeObjectURL(url)
    }

    return (
        <Card elevated className="p-6 space-y-5">
            <div className="flex items-center gap-2">
                <QrCode className="h-5 w-5 text-[var(--atelier-primary)]" />
                <h3 className="text-xl font-semibold">Promotional QR Code Generator</h3>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
                <div className="space-y-4">
                    <div className="grid gap-3 sm:grid-cols-2">
                        <Select
                            label="Content Type"
                            value={contentType}
                            onChange={(e) => setContentType(e.target.value)}
                            options={[
                                { value: 'url', label: 'Product Website URL' },
                                { value: 'landing_page', label: 'Landing Page' },
                                { value: 'tracking_url', label: 'Campaign Tracking URL' },
                                { value: 'whatsapp', label: 'WhatsApp Link' },
                                { value: 'email', label: 'Email Address' },
                                { value: 'contact', label: 'Contact Info (MeCard)' },
                                { value: 'coupon', label: 'Promotional Coupon' },
                                { value: 'text', label: 'Custom Text' },
                            ]}
                        />
                        <Select
                            label="Error Correction"
                            value={errorCorrection}
                            onChange={(e) => setErrorCorrection(e.target.value as 'L' | 'M' | 'Q' | 'H')}
                            options={[
                                { value: 'L', label: 'L (7%)' },
                                { value: 'M', label: 'M (15% Recommended)' },
                                { value: 'Q', label: 'Q (25%)' },
                                { value: 'H', label: 'H (30% Best for Logo)' },
                            ]}
                        />
                    </div>

                    <Input
                        label="QR Content"
                        value={content}
                        onChange={(e) => setContent(e.target.value)}
                        placeholder="https://yourstore.com/product or +919876543210 or SAVE20"
                    />

                    {['url', 'landing_page', 'tracking_url'].includes(contentType) && (
                        <div className="grid gap-3 sm:grid-cols-3">
                            <Input label="UTM Source" value={utmSource} onChange={(e) => setUtmSource(e.target.value)} placeholder="poster" />
                            <Input label="UTM Medium" value={utmMedium} onChange={(e) => setUtmMedium(e.target.value)} placeholder="print" />
                            <Input label="UTM Campaign" value={utmCampaign} onChange={(e) => setUtmCampaign(e.target.value)} placeholder="launch" />
                        </div>
                    )}

                    <div className="grid gap-3 sm:grid-cols-3">
                        <Input label="Foreground" type="color" value={fgColor} onChange={(e) => setFgColor(e.target.value)} className="h-10 p-1" />
                        <Input
                            label="Background"
                            type="color"
                            value={bgColor}
                            disabled={transparentBg}
                            onChange={(e) => setBgColor(e.target.value)}
                            className="h-10 p-1"
                        />
                        <Input
                            label="Size (px)"
                            type="number"
                            min={128}
                            max={1024}
                            step={64}
                            value={size}
                            onChange={(e) => setSize(Number(e.target.value))}
                        />
                    </div>

                    <div className="flex flex-wrap gap-4 text-xs">
                        <label className="inline-flex items-center gap-2 cursor-pointer">
                            <input
                                type="checkbox"
                                checked={transparentBg}
                                onChange={(e) => setTransparentBg(e.target.checked)}
                                className="h-4 w-4 accent-[var(--atelier-primary)]"
                            />
                            Transparent background
                        </label>
                        <label className="inline-flex items-center gap-2 cursor-pointer">
                            <input
                                type="checkbox"
                                checked={includeLogo}
                                disabled={!logoAssetId}
                                onChange={(e) => setIncludeLogo(e.target.checked)}
                                className="h-4 w-4 accent-[var(--atelier-primary)]"
                            />
                            {logoAssetId ? 'Embed brand logo' : 'Upload a logo to embed'}
                        </label>
                    </div>

                    <Button onClick={handleGenerate} loading={generating}>
                        <QrCode className="h-4 w-4" /> Generate QR Code
                    </Button>
                </div>

                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4 flex flex-col items-center justify-center gap-4">
                    {previewUrl ? (
                        <>
                            <img src={previewUrl} alt="Generated QR Code" className="h-52 w-52 object-contain rounded-lg border border-[var(--atelier-border)] bg-white p-2" />
                            {result && (
                                <div className="w-full space-y-2 text-xs">
                                    <div className="flex items-center gap-1.5 font-medium">
                                        {result.readability.scannable ? (
                                            <>
                                                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                                                <span>
                                                    Scannable
                                                    {result.readability.contrast_ratio
                                                        ? ` • Contrast ${result.readability.contrast_ratio}:1`
                                                        : ''}
                                                </span>
                                            </>
                                        ) : (
                                            <>
                                                <AlertTriangle className="h-4 w-4 text-amber-500" />
                                                <span>Low contrast or small size — review warnings</span>
                                            </>
                                        )}
                                    </div>
                                    {result.readability.warnings.map((w) => (
                                        <p key={w} className="text-amber-600 dark:text-amber-400">
                                            • {w}
                                        </p>
                                    ))}
                                </div>
                            )}
                            <div className="flex flex-wrap gap-2">
                                <Button size="sm" variant="secondary" onClick={downloadPng}>
                                    <Download className="h-3.5 w-3.5" /> PNG
                                </Button>
                                <Button size="sm" variant="secondary" onClick={downloadSvg}>
                                    <Download className="h-3.5 w-3.5" /> SVG
                                </Button>
                                {onAddToPoster && result && (
                                    <Button size="sm" onClick={() => onAddToPoster(result.asset.id, result.readability)}>
                                        <PlusCircle className="h-3.5 w-3.5" /> Add to Poster
                                    </Button>
                                )}
                            </div>
                        </>
                    ) : (
                        <p className="text-xs text-[var(--atelier-muted)] text-center">
                            Configure your QR code and click &ldquo;Generate QR Code&rdquo; to preview and export.
                        </p>
                    )}
                </div>
            </div>
        </Card>
    )
}

