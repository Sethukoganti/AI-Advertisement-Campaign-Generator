import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Upload, Sparkles, ArrowLeft, ArrowRight } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Chip, Input, Select, Stepper, Textarea } from '@/components/ui'
import { APP_CONFIG } from '@/lib/config'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'
import { ImageCropModal } from '@/features/wizard/ImageCropModal'

const STEPS = ['Product', 'Media', 'Audience', 'Budget', 'Tone', 'Review']
const AGE_OPTIONS = ['All age groups', '18–24', '25–34', '35–44', '45–54', '55+']
const PLATFORM_OPTIONS = ['Instagram', 'Facebook', 'LinkedIn', 'X', 'Email', 'WhatsApp']
const TONE_OPTIONS = [
  { value: 'professional', label: 'Professional — calm, authoritative, editorial' },
  { value: 'emotional', label: 'Emotional — story-driven, warm, human' },
  { value: 'humorous', label: 'Humorous — witty, memorable, conversational' },
  { value: 'persuasive', label: 'Persuasive — benefit-led, conversion-focused' },
]

interface UploadedAsset {
  id: string
  kind: 'product_photo' | 'logo'
  original_filename: string
  dominant_colors: string[]
  url: string
}

interface WizardDraft {
  product: {
    name: string
    category: string
    description: string
    featuresText: string
    price: string
    usp: string
    website: string
  }
  audience: {
    age_groups: string[]
    interestsText: string
    categoriesText: string
    location: string
  }
  objective_budget: {
    objective: string
    platforms: string[]
    duration_days: number
    budget: number
    currency: string
  }
  tone_language: {
    tone: 'professional' | 'emotional' | 'humorous' | 'persuasive'
    language: string
  }
  assets: UploadedAsset[]
}

const DEFAULT_DRAFT: WizardDraft = {
  product: {
    name: '',
    category: 'Consumer Goods',
    description: '',
    featuresText: '',
    price: '',
    usp: '',
    website: '',
  },
  audience: {
    age_groups: ['25–34'],
    interestsText: 'Design, Quality craftsmanship',
    categoriesText: 'Urban professionals',
    location: 'India',
  },
  objective_budget: {
    objective: 'Brand Awareness & Launch',
    platforms: ['Instagram', 'Facebook', 'WhatsApp'],
    duration_days: 30,
    budget: 25000,
    currency: APP_CONFIG.defaultCurrency,
  },
  tone_language: {
    tone: 'professional',
    language: 'English',
  },
  assets: [],
}

const DRAFT_KEY = 'atelier-wizard-draft'

export default function WizardPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const pushToast = useToastStore((s) => s.push)
  const [step, setStep] = useState(0)
  const [saving, setSaving] = useState(false)
  const [pendingCrop, setPendingCrop] = useState<{
    file: File
    kind: 'product_photo' | 'logo'
  } | null>(null)

  const [draft, setDraft] = useState<WizardDraft>(() => {
    try {
      const saved = localStorage.getItem(DRAFT_KEY)
      return saved ? { ...DEFAULT_DRAFT, ...JSON.parse(saved) } : DEFAULT_DRAFT
    } catch {
      return DEFAULT_DRAFT
    }
  })

  useEffect(() => {
    localStorage.setItem(DRAFT_KEY, JSON.stringify(draft))
  }, [draft])

  const handleUploadCropped = async (croppedFile: File) => {
    if (!pendingCrop) return
    const kind = pendingCrop.kind
    setPendingCrop(null)
    try {
      const form = new FormData()
      form.append('file', croppedFile)
      form.append('kind', kind)
      const asset = await apiFetch<UploadedAsset>('/assets/upload', {
        method: 'POST',
        body: form,
      })
      setDraft((d) => ({ ...d, assets: [...d.assets, asset] }))
      pushToast('Image uploaded and colors extracted', 'success')
    } catch (err) {
      pushToast((err as Error).message, 'error')
    }
  }

  const toggleArrayItem = (arr: string[], value: string) =>
    arr.includes(value) ? arr.filter((v) => v !== value) : [...arr, value]

  const toggleAgeGroup = (arr: string[], value: string) => {
    if (value === 'All age groups') return arr.includes(value) ? [] : AGE_OPTIONS
    const next = toggleArrayItem(arr.filter((v) => v !== 'All age groups'), value)
    return next.length === AGE_OPTIONS.length - 1 ? AGE_OPTIONS : next
  }

  const canAdvance = () => {
    if (step === 0) {
      return draft.product.name.trim().length >= 1 && draft.product.description.trim().length >= 5
    }
    return true
  }

  const handleSubmit = async () => {
    setSaving(true)
    try {
      const brief = {
        product: {
          name: draft.product.name.trim(),
          category: draft.product.category.trim() || 'General',
          description: draft.product.description.trim(),
          features: draft.product.featuresText
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          price: draft.product.price.trim() || null,
          usp: draft.product.usp.trim(),
          website: draft.product.website.trim() || null,
        },
        audience: {
          age_groups: draft.audience.age_groups,
          interests: draft.audience.interestsText
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          customer_categories: draft.audience.categoriesText
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
          location: draft.audience.location.trim() || 'India',
        },
        objective_budget: draft.objective_budget,
        tone_language: draft.tone_language,
        asset_ids: draft.assets.map((a) => a.id),
      }

      const endpoint = id ? `/campaigns/${id}` : '/campaigns/'
      const method = id ? 'PATCH' : 'POST'
      const saved = await apiFetch<{ id: string }>(endpoint, {
        method,
        body: JSON.stringify({ title: brief.product.name, brief }),
      })
      localStorage.removeItem(DRAFT_KEY)
      pushToast('Campaign brief saved', 'success')
      navigate(`/studio/${saved.id}`)
    } catch (err) {
      pushToast((err as Error).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
        <div className="mb-8">
          <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)] mb-1">
            Campaign Brief
          </p>
          <h1 className="text-4xl font-bold mb-4">New Campaign Wizard</h1>
          <Stepper steps={STEPS} currentStep={step} onStepClick={setStep} />
        </div>

        <Card elevated className="p-6 sm:p-8">
          {step === 0 && (
            <div className="space-y-4">
              <h2 className="text-2xl font-semibold">1. Product or Service</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Product / Service Name *"
                  placeholder="Kora Ceramic Pour-Over"
                  value={draft.product.name}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, product: { ...d.product, name: e.target.value } }))
                  }
                />
                <Input
                  label="Category *"
                  placeholder="Homeware, SaaS, Skincare..."
                  value={draft.product.category}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, product: { ...d.product, category: e.target.value } }))
                  }
                />
              </div>
              <Textarea
                label="Description *"
                rows={3}
                placeholder="Describe what it is, how it works, and who benefits."
                value={draft.product.description}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    product: { ...d.product, description: e.target.value },
                  }))
                }
              />
              <Input
                label="Key Features (comma-separated)"
                placeholder="Hand-glazed stoneware, Heat retaining, Dishwasher safe"
                value={draft.product.featuresText}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    product: { ...d.product, featuresText: e.target.value },
                  }))
                }
              />
              <div className="grid gap-4 sm:grid-cols-3">
                <Input
                  label="Price"
                  placeholder="₹2,400"
                  value={draft.product.price}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, product: { ...d.product, price: e.target.value } }))
                  }
                />
                <Input
                  label="Unique Selling Point"
                  placeholder="Small-batch Jaipur pottery"
                  value={draft.product.usp}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, product: { ...d.product, usp: e.target.value } }))
                  }
                />
                <Input
                  label="Website"
                  placeholder="https://example.com"
                  value={draft.product.website}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, product: { ...d.product, website: e.target.value } }))
                  }
                />
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-6">
              <h2 className="text-2xl font-semibold">2. Product Photo & Brand Logo</h2>
              <p className="text-sm text-[var(--atelier-muted)]">
                Upload JPG, PNG, or WEBP. We strip metadata, let you crop 1:1, and extract your
                brand palette automatically.
              </p>

              <div className="grid gap-4 sm:grid-cols-2">
                {(['product_photo', 'logo'] as const).map((kind) => (
                  <label
                    key={kind}
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault()
                      const file = e.dataTransfer.files?.[0]
                      if (file) setPendingCrop({ file, kind })
                    }}
                    className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-[var(--atelier-border)] bg-[var(--atelier-bg)]/50 p-8 text-center hover:border-[var(--atelier-primary)] cursor-pointer transition-colors"
                  >
                    <Upload className="h-7 w-7 text-[var(--atelier-muted)] mb-2" />
                    <span className="text-sm font-medium">
                      {kind === 'product_photo' ? 'Upload Product Photo' : 'Upload Brand Logo'}
                    </span>
                    <span className="text-xs text-[var(--atelier-muted)] mt-1">
                      Drag & drop or click to select
                    </span>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      className="hidden"
                      onChange={(e) => {
                        const file = e.target.files?.[0]
                        if (file) setPendingCrop({ file, kind })
                      }}
                    />
                  </label>
                ))}
              </div>

              {draft.assets.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
                    Uploaded Assets & Extracted Colors
                  </p>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {draft.assets.map((a) => (
                      <div
                        key={a.id}
                        className="flex items-center justify-between rounded-lg border border-[var(--atelier-border)] p-3"
                      >
                        <div>
                          <p className="text-sm font-medium">{a.original_filename}</p>
                          <p className="text-xs text-[var(--atelier-muted)] capitalize">
                            {a.kind.replace('_', ' ')}
                          </p>
                        </div>
                        <div className="flex gap-1">
                          {a.dominant_colors.slice(0, 4).map((hex) => (
                            <span
                              key={hex}
                              title={hex}
                              className="h-5 w-5 rounded-full border border-[var(--atelier-border)]"
                              style={{ backgroundColor: hex }}
                            />
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              <h2 className="text-2xl font-semibold">3. Target Audience</h2>
              <div>
                <p className="text-sm font-medium mb-2">Age Groups</p>
                <p className="text-xs text-[var(--atelier-muted)] mb-3">Choose one or more segments, or include every age group.</p>
                <div className="flex flex-wrap gap-2">
                  {AGE_OPTIONS.map((age) => (
                    <Chip
                      key={age}
                      selected={draft.audience.age_groups.includes(age)}
                      onClick={() =>
                        setDraft((d) => ({
                          ...d,
                          audience: {
                            ...d.audience,
                            age_groups: toggleAgeGroup(d.audience.age_groups, age),
                          },
                        }))
                      }
                    >
                      {age}
                    </Chip>
                  ))}
                </div>
              </div>
              <Input
                label="Interests (comma-separated)"
                value={draft.audience.interestsText}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    audience: { ...d.audience, interestsText: e.target.value },
                  }))
                }
              />
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Customer Categories"
                  value={draft.audience.categoriesText}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      audience: { ...d.audience, categoriesText: e.target.value },
                    }))
                  }
                />
                <Input
                  label="Target Location"
                  value={draft.audience.location}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      audience: { ...d.audience, location: e.target.value },
                    }))
                  }
                />
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-5">
              <h2 className="text-2xl font-semibold">4. Objective, Platforms & Budget</h2>
              <Input
                label="Campaign Objective"
                value={draft.objective_budget.objective}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    objective_budget: { ...d.objective_budget, objective: e.target.value },
                  }))
                }
              />
              <div>
                <p className="text-sm font-medium mb-2">Platforms</p>
                <div className="flex flex-wrap gap-2">
                  {PLATFORM_OPTIONS.map((p) => (
                    <Chip
                      key={p}
                      selected={draft.objective_budget.platforms.includes(p)}
                      onClick={() =>
                        setDraft((d) => ({
                          ...d,
                          objective_budget: {
                            ...d.objective_budget,
                            platforms: toggleArrayItem(d.objective_budget.platforms, p),
                          },
                        }))
                      }
                    >
                      {p}
                    </Chip>
                  ))}
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <Input
                  label="Duration (days)"
                  type="number"
                  min={7}
                  max={365}
                  value={draft.objective_budget.duration_days}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      objective_budget: {
                        ...d.objective_budget,
                        duration_days: Number(e.target.value) || 30,
                      },
                    }))
                  }
                />
                <Input
                  label="Total Budget"
                  type="number"
                  min={0}
                  value={draft.objective_budget.budget}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      objective_budget: {
                        ...d.objective_budget,
                        budget: Number(e.target.value) || 0,
                      },
                    }))
                  }
                />
                <Select
                  label="Currency"
                  value={draft.objective_budget.currency}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      objective_budget: { ...d.objective_budget, currency: e.target.value },
                    }))
                  }
                  options={[
                    { value: 'INR', label: 'INR (₹)' },
                    { value: 'USD', label: 'USD ($)' },
                    { value: 'EUR', label: 'EUR (€)' },
                    { value: 'GBP', label: 'GBP (£)' },
                  ]}
                />
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-5">
              <h2 className="text-2xl font-semibold">5. Tone & Output Language</h2>
              <Select
                label="Campaign Tone"
                value={draft.tone_language.tone}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    tone_language: {
                      ...d.tone_language,
                      tone: e.target.value as WizardDraft['tone_language']['tone'],
                    },
                  }))
                }
                options={TONE_OPTIONS}
              />
              <Select
                label="Output Language"
                value={draft.tone_language.language}
                onChange={(e) =>
                  setDraft((d) => ({
                    ...d,
                    tone_language: { ...d.tone_language, language: e.target.value },
                  }))
                }
                options={APP_CONFIG.supportedLanguages.map((l) => ({ value: l, label: l }))}
              />
            </div>
          )}

          {step === 5 && (
            <div className="space-y-4">
              <h2 className="text-2xl font-semibold">6. Review & Save Brief</h2>
              <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)]/50 p-4 text-sm space-y-2">
                <p>
                  <strong>Product:</strong> {draft.product.name} ({draft.product.category})
                </p>
                <p>
                  <strong>Audience:</strong> {draft.audience.age_groups.join(', ')} ·{' '}
                  {draft.audience.location}
                </p>
                <p>
                  <strong>Objective & Budget:</strong> {draft.objective_budget.objective} ·{' '}
                  {draft.objective_budget.currency}{' '}
                  {draft.objective_budget.budget.toLocaleString()} ({draft.objective_budget.duration_days}{' '}
                  days)
                </p>
                <p>
                  <strong>Platforms:</strong> {draft.objective_budget.platforms.join(', ')}
                </p>
                <p>
                  <strong>Tone & Language:</strong> {draft.tone_language.tone} ·{' '}
                  {draft.tone_language.language}
                </p>
              </div>
            </div>
          )}

          <div className="mt-8 flex items-center justify-between border-t border-[var(--atelier-border)] pt-5">
            <Button
              variant="secondary"
              disabled={step === 0}
              onClick={() => setStep((s) => Math.max(0, s - 1))}
            >
              <ArrowLeft className="h-4 w-4" />
              Back
            </Button>

            {step < STEPS.length - 1 ? (
              <Button disabled={!canAdvance()} onClick={() => setStep((s) => s + 1)}>
                Next
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : (
              <Button loading={saving} onClick={handleSubmit}>
                <Sparkles className="h-4 w-4" />
                Save & Open Studio
              </Button>
            )}
          </div>
        </Card>
      </div>

      <ImageCropModal
        file={pendingCrop?.file || null}
        onClose={() => setPendingCrop(null)}
        onConfirm={handleUploadCropped}
      />
    </AppShell>
  )
}
