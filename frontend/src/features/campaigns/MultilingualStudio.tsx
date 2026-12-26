import { useEffect, useState } from 'react'
import { Copy, Download, Globe, RefreshCw, Sparkles } from 'lucide-react'
import { Button, Card, Select } from '@/components/ui'
import { APP_CONFIG } from '@/lib/config'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface TranslationRecord {
  id: string
  language: string
  is_rtl: boolean
  provider?: string
  model?: string
  is_mock?: boolean
  updated_at?: string
  translation: {
    language: string
    is_rtl: boolean
    cultural_notes?: string
    slogans?: string[]
    taglines?: string[]
    poster_headlines?: string[]
    calls_to_action?: string[]
    descriptions?: Record<string, string>
    social_captions?: { platform: string; caption: string; hashtags?: string[]; cta?: string }[]
    email?: { subject_lines?: string[]; preview_text?: string; plain_text?: string }
    whatsapp_messages?: string[]
    executive_summary?: string
  }
}

interface MultilingualStudioProps {
  campaignId: string
  originalOutputs: {
    slogans?: string[]
    descriptions?: Record<string, string>
    social_posts?: { platform: string; caption: string }[]
    whatsapp_drafts?: { message: string }[]
    report_summary?: { executive_summary?: string }
  }
}

export function MultilingualStudio({ campaignId, originalOutputs }: MultilingualStudioProps) {
  const token = useAuthStore((s) => s.token)
  const pushToast = useToastStore((s) => s.push)

  const [language, setLanguage] = useState<string>('Telugu')
  const [generating, setGenerating] = useState(false)
  const [translations, setTranslations] = useState<TranslationRecord[]>([])
  const [selectedLang, setSelectedLang] = useState<string | null>(null)

  const loadTranslations = async () => {
    try {
      const list = await apiFetch<TranslationRecord[]>(`/campaigns/${campaignId}/translations`)
      setTranslations(list)
      if (list.length > 0 && !selectedLang) {
        setSelectedLang(list[0].language)
      }
    } catch {
      // non-blocking
    }
  }

  useEffect(() => {
    loadTranslations()
  }, [campaignId])

  const handleTranslate = async (targetLang = language) => {
    setGenerating(true)
    try {
      const res = await apiFetch<TranslationRecord>(`/campaigns/${campaignId}/translate`, {
        method: 'POST',
        body: JSON.stringify({ language: targetLang }),
      })
      await loadTranslations()
      setSelectedLang(res.language)
      pushToast(`Localized campaign generated for ${res.language}`, 'success')
    } catch (err) {
      pushToast((err as Error).message, 'error')
    } finally {
      setGenerating(false)
    }
  }

  const activeRecord = translations.find((t) => t.language === selectedLang) || translations[0] || null

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text)
    pushToast('Copied to clipboard', 'success')
  }

  const handleDownloadJson = () => {
    if (!activeRecord) return
    const blob = new Blob([JSON.stringify(activeRecord.translation, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `atelier-${activeRecord.language.toLowerCase()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleDownloadPdf = async () => {
    if (!activeRecord) return
    const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
    const res = await fetch(`${base}/campaigns/${campaignId}/translations/${encodeURIComponent(activeRecord.language)}/pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) {
      pushToast('Failed to export localized PDF', 'error')
      return
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `atelier-${activeRecord.language.toLowerCase()}-report.pdf`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      <Card elevated className="p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Globe className="h-5 w-5 text-[var(--atelier-primary)]" />
            <h3 className="text-xl font-semibold">Multilingual Campaign Localization</h3>
          </div>
          <span className="text-xs text-[var(--atelier-muted)]">
            15 Languages • Preserves Brand &amp; Price • RTL Support (Arabic, Urdu)
          </span>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <div className="w-64">
            <Select
              label="Target Language"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              options={APP_CONFIG.supportedLanguages.map((l) => ({ value: l, label: l }))}
            />
          </div>
          <Button onClick={() => handleTranslate(language)} loading={generating}>
            <Sparkles className="h-4 w-4" /> Generate Localized Version
          </Button>
        </div>

        {translations.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-2">
            <span className="text-xs text-[var(--atelier-muted)]">Saved versions:</span>
            {translations.map((t) => (
              <button
                key={t.language}
                type="button"
                onClick={() => setSelectedLang(t.language)}
                className={`rounded-full px-3 py-1 text-xs font-medium border cursor-pointer ${
                  activeRecord?.language === t.language
                    ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-transparent'
                    : 'border-[var(--atelier-border)] hover:border-[var(--atelier-primary)]'
                }`}
              >
                {t.language}
              </button>
            ))}
          </div>
        )}
      </Card>

      {activeRecord && (
        <Card elevated className="p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--atelier-border)] pb-4">
            <div>
              <h4 className="text-lg font-semibold">
                {activeRecord.language} {activeRecord.is_rtl ? '(RTL)' : ''}
              </h4>
              <p className="text-xs text-[var(--atelier-muted)]">
                Provider: {activeRecord.provider || 'mock'}
                {activeRecord.is_mock ? ' (Mock Preview)' : ''}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="secondary" onClick={() => handleTranslate(activeRecord.language)} loading={generating}>
                <RefreshCw className="h-3.5 w-3.5" /> Regenerate
              </Button>
              <Button size="sm" variant="secondary" onClick={handleDownloadJson}>
                <Download className="h-3.5 w-3.5" /> JSON
              </Button>
              <Button size="sm" onClick={handleDownloadPdf}>
                <Download className="h-3.5 w-3.5" /> Unicode PDF
              </Button>
            </div>
          </div>

          {activeRecord.translation.cultural_notes && (
            <p className="text-xs rounded-xl bg-[var(--atelier-bg)] p-3 text-[var(--atelier-muted)]">
              <strong>Cultural Adaptation Notes:</strong> {activeRecord.translation.cultural_notes}
            </p>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                Original Slogans
              </div>
              <ul className="space-y-1.5 text-sm">
                {(originalOutputs.slogans || []).slice(0, 5).map((s, i) => (
                  <li key={i}>• {s}</li>
                ))}
              </ul>
            </div>

            <div
              dir={activeRecord.is_rtl ? 'rtl' : 'ltr'}
              className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2"
            >
              <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                <span>Localized Slogans ({activeRecord.language})</span>
                <button
                  type="button"
                  onClick={() => handleCopy((activeRecord.translation.slogans || []).join('\n'))}
                  className="inline-flex items-center gap-1 text-[var(--atelier-primary)] hover:underline cursor-pointer"
                >
                  <Copy className="h-3 w-3" /> Copy
                </button>
              </div>
              <ul className="space-y-1.5 text-sm">
                {(activeRecord.translation.slogans || []).map((s, i) => (
                  <li key={i}>• {s}</li>
                ))}
              </ul>
            </div>
          </div>

          <div
            dir={activeRecord.is_rtl ? 'rtl' : 'ltr'}
            className="grid gap-4 md:grid-cols-2"
          >
            <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                Localized Descriptions
              </div>
              {Object.entries(activeRecord.translation.descriptions || {}).map(([k, v]) => (
                <div key={k} className="text-sm">
                  <strong className="capitalize">{k}:</strong> {v}
                </div>
              ))}
            </div>

            <div className="rounded-xl border border-[var(--atelier-border)] p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                WhatsApp &amp; Social Captions
              </div>
              {(activeRecord.translation.social_captions || []).map((sc, i) => (
                <div key={i} className="text-xs border-b border-[var(--atelier-border)]/50 pb-2">
                  <span className="font-semibold">{sc.platform}:</span> {sc.caption}
                </div>
              ))}
              {(activeRecord.translation.whatsapp_messages || []).map((w, i) => (
                <div key={i} className="text-xs text-[var(--atelier-muted)]">
                  WhatsApp #{i + 1}: {w}
                </div>
              ))}
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
