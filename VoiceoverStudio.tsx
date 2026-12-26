import { useEffect, useMemo, useState } from 'react'
import { Download, Mic, RefreshCw, Volume2 } from 'lucide-react'
import { Button, Card, Select } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface VoiceItem {
    id: string
    language: string
    locale: string
    gender: string
    label: string
}

interface VoiceoverAsset {
    id: string
    original_filename: string
    mime_type: string
    size_bytes: number
    model?: string | null
    duration_seconds?: number | null
    created_at: string
}

interface VoiceoverStudioProps {
    campaignId?: string
    defaultScript?: string
}

export function VoiceoverStudio({ campaignId, defaultScript = '' }: VoiceoverStudioProps) {
    const token = useAuthStore((s) => s.token)
    const pushToast = useToastStore((s) => s.push)

    const [voices, setVoices] = useState<VoiceItem[]>([])
    const [language, setLanguage] = useState('English')
    const [voice, setVoice] = useState('en-IN-NeerjaNeural')
    const [script, setScript] = useState(defaultScript)
    const [speedPct, setSpeedPct] = useState(0)
    const [pitchHz, setPitchHz] = useState(0)
    const [audioFormat, setAudioFormat] = useState<'mp3' | 'wav'>('mp3')
    const [generating, setGenerating] = useState(false)

    const [savedVoiceovers, setSavedVoiceovers] = useState<VoiceoverAsset[]>([])
    const [activeAudioUrl, setActiveAudioUrl] = useState<string | null>(null)
    const [activeAsset, setActiveAsset] = useState<VoiceoverAsset | null>(null)

    useEffect(() => {
        if (defaultScript && !script) setScript(defaultScript)
    }, [defaultScript])

    useEffect(() => {
        apiFetch<{ voices: VoiceItem[] }>('/assets/voiceover/voices')
            .then((res) => setVoices(res.voices))
            .catch(() => { })
    }, [])

    const loadSaved = async () => {
        if (!campaignId) return
        try {
            const list = await apiFetch<VoiceoverAsset[]>(`/assets/campaign/${campaignId}/creative/voiceover`)
            setSavedVoiceovers(list)
        } catch {
            // ignore
        }
    }

    useEffect(() => {
        loadSaved()
    }, [campaignId])

    const languages = useMemo(
        () => Array.from(new Set(voices.map((v) => v.language))),
        [voices],
    )

    const filteredVoices = useMemo(
        () => voices.filter((v) => v.language === language),
        [voices, language],
    )

    useEffect(() => {
        if (filteredVoices.length > 0 && !filteredVoices.some((v) => v.id === voice)) {
            setVoice(filteredVoices[0].id)
        }
    }, [filteredVoices, voice])

    const loadAudioBlob = async (asset: VoiceoverAsset) => {
        const res = await fetch(`/api/v1/assets/${asset.id}/file`, {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
        })
        if (!res.ok) return
        const blob = await res.blob()
        const url = URL.createObjectURL(blob)
        setActiveAudioUrl((prev) => {
            if (prev) URL.revokeObjectURL(prev)
            return url
        })
        setActiveAsset(asset)
    }

    const handleGenerate = async () => {
        if (!script.trim()) {
            pushToast('Enter a script to synthesize.', 'error')
            return
        }
        setGenerating(true)
        try {
            const created = await apiFetch<VoiceoverAsset>('/assets/voiceover', {
                method: 'POST',
                body: JSON.stringify({
                    campaign_id: campaignId,
                    text: script,
                    voice,
                    speed_pct: speedPct,
                    pitch_hz: pitchHz,
                    audio_format: audioFormat,
                }),
            })
            await loadAudioBlob(created)
            await loadSaved()
            pushToast('Voiceover generated', 'success')
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setGenerating(false)
        }
    }

    const handleDownload = () => {
        if (!activeAudioUrl || !activeAsset) return
        const a = document.createElement('a')
        a.href = activeAudioUrl
        a.download = activeAsset.original_filename || 'voiceover.mp3'
        a.click()
    }

    return (
        <Card elevated className="p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                    <Mic className="h-5 w-5 text-[var(--atelier-primary)]" />
                    <h3 className="text-xl font-semibold">AI Voiceover Studio</h3>
                </div>
                <span className="text-xs text-[var(--atelier-muted)]">
                    Edge TTS Neural Voices • Speed &amp; Pitch Controls
                </span>
            </div>

            <div className="space-y-1.5">
                <label className="block text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                    Advertisement Script
                </label>
                <textarea
                    rows={4}
                    value={script}
                    onChange={(e) => setScript(e.target.value)}
                    placeholder="Paste a video script or write custom promotional narration..."
                    className="w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-2.5 text-sm leading-relaxed focus:border-[var(--atelier-primary)] focus:outline-none"
                />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
                <Select
                    label="Language"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    options={languages.map((l) => ({ value: l, label: l }))}
                />
                <Select
                    label="Voice"
                    value={voice}
                    onChange={(e) => setVoice(e.target.value)}
                    options={filteredVoices.map((v) => ({ value: v.id, label: v.label }))}
                />
                <Select
                    label="Format"
                    value={audioFormat}
                    onChange={(e) => setAudioFormat(e.target.value as 'mp3' | 'wav')}
                    options={[
                        { value: 'mp3', label: 'MP3 Audio' },
                        { value: 'wav', label: 'WAV (requires ffmpeg)' },
                    ]}
                />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
                <div>
                    <div className="flex justify-between text-xs text-[var(--atelier-muted)] mb-1">
                        <span>Speed</span>
                        <span>{speedPct >= 0 ? `+${speedPct}%` : `${speedPct}%`}</span>
                    </div>
                    <input
                        type="range"
                        min={-50}
                        max={50}
                        step={5}
                        value={speedPct}
                        onChange={(e) => setSpeedPct(Number(e.target.value))}
                        className="w-full accent-[var(--atelier-primary)]"
                    />
                </div>
                <div>
                    <div className="flex justify-between text-xs text-[var(--atelier-muted)] mb-1">
                        <span>Pitch</span>
                        <span>{pitchHz >= 0 ? `+${pitchHz}Hz` : `${pitchHz}Hz`}</span>
                    </div>
                    <input
                        type="range"
                        min={-20}
                        max={20}
                        step={2}
                        value={pitchHz}
                        onChange={(e) => setPitchHz(Number(e.target.value))}
                        className="w-full accent-[var(--atelier-primary)]"
                    />
                </div>
            </div>

            <div className="flex flex-wrap gap-3">
                <Button onClick={handleGenerate} loading={generating}>
                    <Volume2 className="h-4 w-4" /> Generate Voiceover
                </Button>
                {activeAsset && (
                    <>
                        <Button variant="secondary" onClick={handleGenerate} loading={generating}>
                            <RefreshCw className="h-4 w-4" /> Regenerate
                        </Button>
                        <Button variant="secondary" onClick={handleDownload}>
                            <Download className="h-4 w-4" /> Download
                        </Button>
                    </>
                )}
            </div>

            {activeAudioUrl && activeAsset && (
                <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] p-4 space-y-2">
                    <div className="flex items-center justify-between text-xs">
                        <span className="font-medium">{activeAsset.model || voice}</span>
                        <span className="text-[var(--atelier-muted)]">
                            Est. duration: {activeAsset.duration_seconds ?? '—'}s
                        </span>
                    </div>
                    <audio controls src={activeAudioUrl} className="w-full" />
                </div>
            )}

            {savedVoiceovers.length > 0 && (
                <div className="space-y-2">
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                        Saved Campaign Voiceovers ({savedVoiceovers.length})
                    </h4>
                    <div className="grid gap-2 sm:grid-cols-2">
                        {savedVoiceovers.map((item) => (
                            <button
                                key={item.id}
                                type="button"
                                onClick={() => loadAudioBlob(item)}
                                className="flex items-center justify-between rounded-xl border border-[var(--atelier-border)] px-3 py-2 text-left text-xs hover:border-[var(--atelier-primary)] cursor-pointer"
                            >
                                <span className="truncate font-medium">{item.model || item.original_filename}</span>
                                <span className="text-[var(--atelier-muted)] shrink-0 ml-2">
                                    {item.duration_seconds ? `${item.duration_seconds}s` : 'Play'}
                                </span>
                            </button>
                        ))}
                    </div>
                </div>
            )}
        </Card>
    )
}

