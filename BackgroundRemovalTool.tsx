import { useEffect, useState } from 'react'
import { Download, Eraser, Image as ImageIcon, Loader2, Sparkles, Upload } from 'lucide-react'
import { Button, Card, Input, Select } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface BgAsset {
    id: string
    original_filename: string
    url: string
    width: number
    height: number
}

interface BackgroundRemovalToolProps {
    campaignId?: string
    productAssets: { id: string; label: string }[]
    onUseInPoster?: (assetId: string) => void
}

export function BackgroundRemovalTool({
    campaignId,
    productAssets,
    onUseInPoster,
}: BackgroundRemovalToolProps) {
    const token = useAuthStore((s) => s.token)
    const pushToast = useToastStore((s) => s.push)

    const [selectedAssetId, setSelectedAssetId] = useState(productAssets[0]?.id || '')
    const [uploadFile, setUploadFile] = useState<File | null>(null)
    const [bgPreset, setBgPreset] = useState<'transparent' | 'white' | 'black' | 'custom'>('transparent')
    const [customColor, setCustomColor] = useState('#F6F1E7')
    const [processing, setProcessing] = useState(false)
    const [originalPreviewUrl, setOriginalPreviewUrl] = useState<string | null>(null)
    const [processedAsset, setProcessedAsset] = useState<BgAsset | null>(null)
    const [processedPreviewUrl, setProcessedPreviewUrl] = useState<string | null>(null)
    const [sliderPct, setSliderPct] = useState(50)

    useEffect(() => {
        if (!selectedAssetId && productAssets.length > 0) {
            setSelectedAssetId(productAssets[0].id)
        }
    }, [productAssets, selectedAssetId])

    useEffect(() => {
        let active = true
        let objectUrl: string | null = null

        async function loadSourcePreview() {
            if (uploadFile) {
                objectUrl = URL.createObjectURL(uploadFile)
                if (active) setOriginalPreviewUrl(objectUrl)
                return
            }
            if (!selectedAssetId) {
                setOriginalPreviewUrl(null)
                return
            }
            const res = await fetch(`/api/v1/assets/${selectedAssetId}/file`, {
                headers: token ? { Authorization: `Bearer ${token}` } : {},
            })
            if (!res.ok) return
            const blob = await res.blob()
            objectUrl = URL.createObjectURL(blob)
            if (active) setOriginalPreviewUrl(objectUrl)
        }

        loadSourcePreview()
        return () => {
            active = false
            if (objectUrl) URL.revokeObjectURL(objectUrl)
        }
    }, [selectedAssetId, uploadFile, token])

    useEffect(() => {
        let active = true
        let objectUrl: string | null = null

        async function loadProcessedPreview() {
            if (!processedAsset) {
                setProcessedPreviewUrl(null)
                return
            }
            const res = await fetch(`/api/v1/assets/${processedAsset.id}/file`, {
                headers: token ? { Authorization: `Bearer ${token}` } : {},
            })
            if (!res.ok) return
            const blob = await res.blob()
            objectUrl = URL.createObjectURL(blob)
            if (active) setProcessedPreviewUrl(objectUrl)
        }

        loadProcessedPreview()
        return () => {
            active = false
            if (objectUrl) URL.revokeObjectURL(objectUrl)
        }
    }, [processedAsset, token])

    const handleRemoveBackground = async () => {
        if (!uploadFile && !selectedAssetId) {
            pushToast('Select an existing product image or upload one first.', 'error')
            return
        }
        setProcessing(true)
        try {
            const form = new FormData()
            if (uploadFile) {
                form.append('file', uploadFile)
            } else if (selectedAssetId) {
                form.append('asset_id', selectedAssetId)
            }
            if (campaignId) form.append('campaign_id', campaignId)
            const bgVal = bgPreset === 'custom' ? customColor : bgPreset
            form.append('background_color', bgVal)

            const res = await apiFetch<BgAsset>('/assets/remove-background', {
                method: 'POST',
                body: form,
            })
            setProcessedAsset(res)
            pushToast('Background removed successfully', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setProcessing(false)
        }
    }

    const handleDownload = () => {
        if (!processedPreviewUrl || !processedAsset) return
        const a = document.createElement('a')
        a.href = processedPreviewUrl
        a.download = processedAsset.original_filename || 'product-nobg.png'
        a.click()
    }

    return (
        <Card elevated className="p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                    <Eraser className="h-5 w-5 text-[var(--atelier-primary)]" />
                    <h3 className="text-xl font-semibold">AI Background Removal</h3>
                </div>
                <span className="text-xs text-[var(--atelier-muted)]">
                    Local ONNX cutout (rembg) • Transparent PNG output
                </span>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
                <Select
                    label="Existing Product Image"
                    value={selectedAssetId}
                    onChange={(e) => {
                        setUploadFile(null)
                        setSelectedAssetId(e.target.value)
                    }}
                    options={
                        productAssets.length > 0
                            ? productAssets.map((a) => ({ value: a.id, label: a.label }))
                            : [{ value: '', label: 'No product photos uploaded' }]
                    }
                />

                <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)] mb-1.5">
                        Or Upload New Image
                    </label>
                    <label className="flex min-h-10 cursor-pointer items-center gap-2 rounded-xl border border-dashed border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3 py-2 text-xs hover:border-[var(--atelier-primary)]">
                        <Upload className="h-4 w-4 text-[var(--atelier-primary)]" />
                        <span className="truncate">{uploadFile ? uploadFile.name : 'Choose PNG / JPG / WEBP'}</span>
                        <input
                            type="file"
                            accept="image/png,image/jpeg,image/webp"
                            className="hidden"
                            onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                        />
                    </label>
                </div>

                <div className="flex items-end gap-2">
                    <div className="flex-1">
                        <Select
                            label="Background"
                            value={bgPreset}
                            onChange={(e) => setBgPreset(e.target.value as typeof bgPreset)}
                            options={[
                                { value: 'transparent', label: 'Transparent PNG' },
                                { value: 'white', label: 'Studio White (#FFFFFF)' },
                                { value: 'black', label: 'Studio Black (#000000)' },
                                { value: 'custom', label: 'Custom Color' },
                            ]}
                        />
                    </div>
                    {bgPreset === 'custom' && (
                        <Input
                            aria-label="Custom background hex color"
                            type="color"
                            value={customColor}
                            onChange={(e) => setCustomColor(e.target.value)}
                            className="w-12 p-1 h-10"
                        />
                    )}
                </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
                <Button onClick={handleRemoveBackground} loading={processing} disabled={processing}>
                    {processing ? (
                        <>
                            <Loader2 className="h-4 w-4 animate-spin" /> Removing Background…
                        </>
                    ) : (
                        <>
                            <Sparkles className="h-4 w-4" /> Remove Background
                        </>
                    )}
                </Button>

                {processedAsset && (
                    <>
                        <Button variant="secondary" onClick={handleDownload}>
                            <Download className="h-4 w-4" /> Download PNG
                        </Button>
                        {onUseInPoster && (
                            <Button variant="secondary" onClick={() => onUseInPoster(processedAsset.id)}>
                                <ImageIcon className="h-4 w-4" /> Use in Poster
                            </Button>
                        )}
                    </>
                )}
            </div>

            {(originalPreviewUrl || processedPreviewUrl) && (
                <div className="space-y-3">
                    {originalPreviewUrl && processedPreviewUrl && (
                        <div className="space-y-2">
                            <div className="flex items-center justify-between text-xs text-[var(--atelier-muted)]">
                                <span>Before / After Comparison Slider</span>
                                <span>{sliderPct}%</span>
                            </div>
                            <div
                                className="relative h-72 w-full overflow-hidden rounded-xl border border-[var(--atelier-border)]"
                                style={{
                                    backgroundImage:
                                        'linear-gradient(45deg, #e5e5e5 25%, transparent 25%), linear-gradient(-45deg, #e5e5e5 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #e5e5e5 75%), linear-gradient(-45deg, transparent 75%, #e5e5e5 75%)',
                                    backgroundSize: '20px 20px',
                                    backgroundPosition: '0 0, 0 10px, 10px -10px, -10px 0px',
                                }}
                            >
                                <img
                                    src={originalPreviewUrl}
                                    alt="Original product"
                                    className="absolute inset-0 h-full w-full object-contain"
                                />
                                <div
                                    className="absolute inset-0 overflow-hidden"
                                    style={{ clipPath: `inset(0 ${100 - sliderPct}% 0 0)` }}
                                >
                                    <img
                                        src={processedPreviewUrl}
                                        alt="Background removed product"
                                        className="h-full w-full object-contain"
                                    />
                                </div>
                                <div
                                    className="absolute top-0 bottom-0 w-0.5 bg-[var(--atelier-primary)]"
                                    style={{ left: `${sliderPct}%` }}
                                />
                            </div>
                            <input
                                type="range"
                                min={0}
                                max={100}
                                value={sliderPct}
                                onChange={(e) => setSliderPct(Number(e.target.value))}
                                className="w-full accent-[var(--atelier-primary)]"
                                aria-label="Before and after comparison slider"
                            />
                        </div>
                    )}

                    <div className="grid gap-4 sm:grid-cols-2">
                        <div className="rounded-xl border border-[var(--atelier-border)] p-3">
                            <div className="text-xs font-medium text-[var(--atelier-muted)] mb-2">Original</div>
                            {originalPreviewUrl ? (
                                <img src={originalPreviewUrl} alt="Original" className="h-44 w-full object-contain" />
                            ) : (
                                <div className="h-44 flex items-center justify-center text-xs text-[var(--atelier-muted)]">
                                    No image selected
                                </div>
                            )}
                        </div>
                        <div className="rounded-xl border border-[var(--atelier-border)] p-3">
                            <div className="text-xs font-medium text-[var(--atelier-muted)] mb-2">Processed Cutout</div>
                            {processedPreviewUrl ? (
                                <img src={processedPreviewUrl} alt="Processed" className="h-44 w-full object-contain" />
                            ) : (
                                <div className="h-44 flex items-center justify-center text-xs text-[var(--atelier-muted)]">
                                    Click &ldquo;Remove Background&rdquo; to preview
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </Card>
    )
}

