import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ArrowLeft, Download, FileText } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, EmptyState, Skeleton } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useAuthStore, useToastStore } from '@/app/store'

interface ReportCampaign {
  id: string
  title: string
  brief: {
    product: {
      name: string
      category: string
      description: string
      features: string[]
      price?: string
      usp: string
      website?: string
    }
    audience?: { location: string; age_groups: string[]; interests: string[]; customer_categories: string[] }
    objective_budget?: { objective: string; budget: number; currency: string; duration_days: number }
  }
  outputs: {
    positioning?: string
    personas?: { name: string; age_range: string; occupation: string; pain_points: string[]; motivations: string[]; preferred_channels: string[] }[]
    persona_strategies?: Record<string, string>
    channels?: { channel: string; priority: string; rationale: string; recommended_format: string }[]
    slogans?: string[]
    descriptions?: { short: string; medium: string; long: string; promotional: string }
    variations?: { angle_name: string; hook: string; headline: string; body: string; cta: string }[]
    social_posts?: { platform: string; caption: string; hashtags: string[]; cta: string }[]
    email?: { subject_lines: string[]; preview_text: string; plain_text: string; html_body: string }
    whatsapp_drafts?: { id: string; label: string; message: string }[]
    video_scripts?: { title: string; duration_target: number; scenes: { duration_seconds: number; visual: string; voiceover: string; on_screen_text: string }[] }[]
    visual_concepts?: { title: string; mood: string; composition: string; color_direction: string }[]
    calendar_events?: { date: string; platform: string; phase: string; title: string }[]
    budget_plan?: {
      total_budget: number
      currency: string
      daily_average: number
      channels: { channel: string; percentage: number; amount: number; estimated_clicks_range: number[] }[]
      phases: { phase: string; percentage: number; amount: number }[]
      estimated_total_clicks_range: number[]
      estimated_reach_range: number[]
      assumptions: string
    }
    report_summary?: { executive_summary: string; kpis: string[]; risks_and_mitigations: string[] }
    flagged_claims?: { location: string; phrase: string; reason: string }[]
  }
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card elevated className="p-6 space-y-4">
      <h2 className="text-2xl font-semibold">{title}</h2>
      {children}
    </Card>
  )
}

export default function ReportPage() {
  const { id } = useParams()
  const token = useAuthStore((s) => s.token)
  const pushToast = useToastStore((s) => s.push)
  const [downloading, setDownloading] = useState<'pdf' | 'zip' | null>(null)
  const { data: campaign, isLoading, isError, error } = useQuery({
    queryKey: ['campaign', id],
    queryFn: () => apiFetch<ReportCampaign>(`/campaigns/${id}`),
    enabled: Boolean(id),
  })

  const downloadFile = async (format: 'pdf' | 'zip') => {
    if (!id) return
    setDownloading(format)
    try {
      const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
      const path = format === 'pdf' ? 'report.pdf' : 'bundle.zip'
      const res = await fetch(`${base}/export/campaigns/${id}/${path}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!res.ok) {
        const body = await res.json().catch(() => null)
        throw new Error(body?.error?.message || `Unable to export ${format.toUpperCase()}`)
      }
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `atelier-${format === 'pdf' ? 'report' : 'bundle'}-${id}.${format}`
      a.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (err) {
      pushToast((err as Error).message, 'error')
    } finally {
      setDownloading(null)
    }
  }

  const outputs = campaign?.outputs
  const brief = campaign?.brief
  const summary = outputs?.report_summary
  const budget = outputs?.budget_plan
  const hasGeneratedContent = Boolean(
    outputs && (outputs.slogans?.length || outputs.personas?.length || summary?.executive_summary),
  )

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 space-y-6">
        <Link to={`/studio/${id}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="h-4 w-4" /> Back to Studio
          </Button>
        </Link>

        {isLoading && <Skeleton className="h-48" />}
        {isError && (
          <Card className="p-6 text-red-600">
            Unable to load this report: {(error as Error).message}
          </Card>
        )}
        {!isLoading && !isError && !campaign && (
          <EmptyState
            icon={<FileText className="h-8 w-8" />}
            title="Campaign report not found"
            description="This campaign may have been removed or you may not have access to it."
            action={<Link to="/dashboard"><Button>Go to Dashboard</Button></Link>}
          />
        )}
        {campaign && !hasGeneratedContent && (
          <EmptyState
            icon={<FileText className="h-8 w-8" />}
            title="Your report is not ready yet"
            description="Generate this campaign in Studio to populate the audience, strategy, creative, schedule, and budget sections."
            action={<Link to={`/studio/${id}`}><Button>Open Campaign Studio</Button></Link>}
          />
        )}

        {campaign && hasGeneratedContent && (
          <>
            <header className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)]">Campaign report</p>
                <h1 className="text-3xl font-bold">{campaign.title}</h1>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button loading={downloading === 'pdf'} onClick={() => downloadFile('pdf')}>
                  <Download className="h-4 w-4" /> Export PDF
                </Button>
                <Button
                  variant="secondary"
                  loading={downloading === 'zip'}
                  onClick={() => downloadFile('zip')}
                >
                  <Download className="h-4 w-4" /> Export All Assets
                </Button>
              </div>
            </header>

            <Section title="Summary">
              <p className="text-sm text-[var(--atelier-muted)]">
                {summary?.executive_summary || 'No executive summary has been generated.'}
              </p>
              <div className="grid gap-3 sm:grid-cols-3 text-sm">
                <p><strong>Product:</strong> {brief?.product.name} ({brief?.product.category})</p>
                <p><strong>Objective:</strong> {brief?.objective_budget?.objective || 'Not specified'}</p>
                <p><strong>Budget:</strong> {brief?.objective_budget?.currency || 'INR'} {brief?.objective_budget?.budget?.toLocaleString() || '0'}</p>
              </div>
              <p className="text-sm"><strong>Brief:</strong> {brief?.product.description}</p>
              <p className="text-sm"><strong>Features provided:</strong> {brief?.product.features?.join(', ') || 'None specified'}</p>
              {brief?.product.price && <p className="text-sm"><strong>Provided price:</strong> {brief.product.price}</p>}
              {brief?.product.usp && <p className="text-sm"><strong>Provided unique selling point:</strong> {brief.product.usp}</p>}
              {brief?.product.website && <p className="text-sm"><strong>Website provided:</strong> {brief.product.website}</p>}
            </Section>

            <Section title="Audience and strategy">
              <p className="text-sm">{outputs?.positioning || 'No positioning has been generated.'}</p>
              <p className="text-xs text-[var(--atelier-muted)]">
                {brief?.audience?.location || 'Location not set'} ·{' '}
                {brief?.audience?.age_groups?.join(', ') || 'Age groups not specified'} ·{' '}
                {brief?.audience?.interests?.join(', ') || 'Interests not specified'}
              </p>
              <div className="grid gap-3 md:grid-cols-2">
                {outputs?.personas?.map((persona) => (
                  <div key={persona.name} className="rounded-lg border border-[var(--atelier-border)] p-4 space-y-2">
                    <h3 className="font-semibold">{persona.name}</h3>
                    <p className="text-xs text-[var(--atelier-muted)]">{persona.age_range} · {persona.occupation}</p>
                    <p className="text-sm"><strong>Strategy:</strong> {outputs.persona_strategies?.[persona.name] || 'Not specified'}</p>
                    <p className="text-xs"><strong>Motivations:</strong> {persona.motivations.join(', ')}</p>
                  </div>
                ))}
              </div>
            </Section>

            <Section title="Creative overview">
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <h3 className="font-semibold mb-2">Slogans and taglines</h3>
                  <ul className="list-disc pl-5 text-sm space-y-1">
                    {(outputs?.slogans || []).map((slogan, index) => <li key={`${index}-${slogan}`}>{slogan}</li>)}
                  </ul>
                </div>
                <div>
                  <h3 className="font-semibold mb-2">Descriptions</h3>
                  {Object.entries(outputs?.descriptions || {}).map(([kind, text]) => (
                    <p key={kind} className="mb-2 text-sm"><strong className="capitalize">{kind}:</strong> {text}</p>
                  ))}
                </div>
              </div>
              <div className="grid gap-3 md:grid-cols-3">
                {(outputs?.variations || []).map((variation) => (
                  <div key={variation.angle_name} className="rounded-lg border border-[var(--atelier-border)] p-4">
                    <p className="text-xs uppercase tracking-wider text-[var(--atelier-primary)]">{variation.angle_name}</p>
                    <h3 className="font-semibold">{variation.headline}</h3>
                    <p className="mt-1 text-sm">{variation.body}</p>
                  </div>
                ))}
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                {(outputs?.social_posts || []).map((post, index) => (
                  <div key={`${post.platform}-${index}`} className="rounded-lg border border-[var(--atelier-border)] p-4">
                    <p className="text-xs font-semibold uppercase text-[var(--atelier-primary)]">{post.platform}</p>
                    <p className="my-2 text-sm whitespace-pre-wrap">{post.caption}</p>
                    <p className="text-xs text-[var(--atelier-muted)]">{post.hashtags.join(' ')} · {post.cta}</p>
                  </div>
                ))}
              </div>
              {outputs?.email && (
                <div className="rounded-lg border border-[var(--atelier-border)] p-4">
                  <h3 className="font-semibold">Email draft</h3>
                  <p className="text-sm"><strong>Subject options:</strong> {outputs.email.subject_lines.join(' · ')}</p>
                  <p className="mt-2 text-sm whitespace-pre-wrap">{outputs.email.plain_text}</p>
                </div>
              )}
              {outputs?.whatsapp_drafts?.map((draft) => (
                <p key={draft.id} className="text-sm"><strong>WhatsApp - {draft.label}:</strong> {draft.message}</p>
              ))}
              {outputs?.visual_concepts?.map((concept) => (
                <div key={concept.title} className="rounded-lg bg-[var(--atelier-bg)] p-4 text-sm">
                  <strong>{concept.title}:</strong> {concept.mood}; {concept.composition}; colors: {concept.color_direction}
                </div>
              ))}
              {outputs?.video_scripts?.map((script) => {
                const total = script.scenes.reduce((seconds, scene) => seconds + scene.duration_seconds, 0)
                return (
                  <div key={script.title} className="rounded-lg border border-[var(--atelier-border)] p-4">
                    <h3 className="font-semibold">{script.title} · {total}s / {script.duration_target}s</h3>
                    <ul className="mt-2 space-y-1 text-sm">
                      {script.scenes.map((scene, index) => (
                        <li key={`${script.title}-${index}`}>
                          {scene.duration_seconds}s: {scene.visual} · VO: {scene.voiceover} · On-screen: {scene.on_screen_text}
                        </li>
                      ))}
                    </ul>
                  </div>
                )
              })}
            </Section>

            <Section title="Channels and calendar">
              <div className="grid gap-3 md:grid-cols-2">
                {(outputs?.channels || []).map((channel) => (
                  <div key={channel.channel} className="rounded-lg border border-[var(--atelier-border)] p-4">
                    <p className="font-semibold">{channel.channel} · {channel.priority}</p>
                    <p className="text-sm">{channel.rationale}</p>
                    <p className="text-xs text-[var(--atelier-muted)]">{channel.recommended_format}</p>
                  </div>
                ))}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead><tr className="border-b border-[var(--atelier-border)]"><th className="py-2">Date</th><th>Platform</th><th>Phase</th><th>Content</th></tr></thead>
                  <tbody>
                    {(outputs?.calendar_events || []).map((event, index) => (
                      <tr key={`${event.date}-${index}`} className="border-b border-[var(--atelier-border)]/50">
                        <td className="py-2 pr-3">{event.date}</td><td className="pr-3">{event.platform}</td><td className="pr-3">{event.phase}</td><td>{event.title}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Section>

            <Section title="Budget and estimates">
              {budget ? (
                <>
                  <p className="text-sm">
                    Total {budget.currency} {budget.total_budget.toLocaleString()} · Daily average {budget.currency} {budget.daily_average.toLocaleString()}
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead><tr className="border-b border-[var(--atelier-border)]"><th className="py-2">Channel</th><th>Share</th><th>Amount</th><th>Estimated clicks</th></tr></thead>
                      <tbody>
                        {budget.channels.map((channel) => (
                          <tr key={channel.channel} className="border-b border-[var(--atelier-border)]/50">
                            <td className="py-2 pr-3">{channel.channel}</td><td className="pr-3">{channel.percentage}%</td><td className="pr-3">{budget.currency} {channel.amount.toLocaleString()}</td><td>{channel.estimated_clicks_range.join(' - ')}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <ul className="space-y-1 text-sm">
                    {budget.phases.map((phase) => <li key={phase.phase}>{phase.phase}: {phase.percentage}% ({budget.currency} {phase.amount.toLocaleString()})</li>)}
                  </ul>
                  <div className="rounded-lg bg-[var(--atelier-bg)] p-4 text-xs text-[var(--atelier-muted)]">
                    <p>Estimates only - not guaranteed. Estimated clicks: {budget.estimated_total_clicks_range.join(' - ')}; estimated reach: {budget.estimated_reach_range.join(' - ')}.</p>
                    <p className="mt-1">{budget.assumptions}</p>
                  </div>
                </>
              ) : <p className="text-sm text-[var(--atelier-muted)]">Budget has not been generated.</p>}
            </Section>

            <Section title="Risks, proof checks, and KPIs">
              {outputs?.flagged_claims?.length ? (
                <div className="space-y-2">
                  {outputs.flagged_claims.map((claim, index) => (
                    <p key={`${claim.location}-${index}`} className="flex gap-2 text-sm">
                      <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
                      <span><strong>{claim.phrase}</strong> - {claim.reason} ({claim.location})</span>
                    </p>
                  ))}
                </div>
              ) : <p className="text-sm">No generated claims were flagged for proof review.</p>}
              <div className="grid gap-4 sm:grid-cols-2">
                <div><h3 className="font-semibold mb-2">Risks and mitigations</h3><ul className="list-disc pl-5 text-sm space-y-1">{summary?.risks_and_mitigations?.map((risk) => <li key={risk}>{risk}</li>)}</ul></div>
                <div><h3 className="font-semibold mb-2">Key performance indicators</h3><ul className="list-disc pl-5 text-sm space-y-1">{summary?.kpis?.map((kpi) => <li key={kpi}>{kpi}</li>)}</ul></div>
              </div>
            </Section>
          </>
        )}
      </div>
    </AppShell>
  )
}
