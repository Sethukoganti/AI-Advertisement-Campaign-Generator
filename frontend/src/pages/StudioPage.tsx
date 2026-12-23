import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Sparkles } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Skeleton, Tabs } from '@/components/ui'
import { apiFetch } from '@/lib/api'

const STUDIO_TABS = [
  { id: 'strategy', label: 'Strategy' },
  { id: 'copy', label: 'Copy' },
  { id: 'posters', label: 'Posters' },
  { id: 'social', label: 'Social' },
  { id: 'email_whatsapp', label: 'Email & WhatsApp' },
  { id: 'video_scripts', label: 'Video Scripts' },
  { id: 'channels', label: 'Channels' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'budget', label: 'Budget' },
  { id: 'report', label: 'Report' },
]

interface CampaignDetail {
  id: string
  title: string
  status: string
  brief: {
    product: { name: string; category: string; description: string; usp: string }
    objective_budget: { objective: string; budget: number; currency: string; duration_days: number }
    tone_language: { tone: string; language: string }
  }
}

export default function StudioPage() {
  const { id } = useParams()
  const [activeTab, setActiveTab] = useState('strategy')

  const { data: campaign, isLoading, isError, error } = useQuery({
    queryKey: ['campaign', id],
    queryFn: () => apiFetch<CampaignDetail>(`/campaigns/${id}`),
    enabled: Boolean(id),
  })

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link to="/dashboard">
              <Button variant="ghost" size="sm">
                <ArrowLeft className="h-4 w-4" />
                Back
              </Button>
            </Link>
            <div>
              <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)]">
                Campaign Studio
              </p>
              <h1 className="text-3xl font-bold">{campaign?.title || 'Loading...'}</h1>
            </div>
          </div>

          <Button disabled>
            <Sparkles className="h-4 w-4" />
            Generate Campaign (Phase 4)
          </Button>
        </div>

        {isLoading && <Skeleton className="h-64" />}

        {isError && (
          <Card className="p-6 border-red-600/40 text-red-600">
            <p className="text-sm">{(error as Error).message}</p>
          </Card>
        )}

        {campaign && (
          <>
            <Tabs items={STUDIO_TABS} activeId={activeTab} onChange={setActiveTab} />
            <Card elevated className="p-6 space-y-3">
              <h2 className="text-2xl font-semibold capitalize">
                {activeTab.replace('_', ' ')} Workspace
              </h2>
              <p className="text-sm text-[var(--atelier-muted)]">
                Brief saved for <strong>{campaign.brief.product.name}</strong> (
                {campaign.brief.objective_budget.currency}{' '}
                {campaign.brief.objective_budget.budget.toLocaleString()} ·{' '}
                {campaign.brief.tone_language.tone} tone in {campaign.brief.tone_language.language}).
                AI generation and interactive editing for this tab will be wired in Phase 4–6.
              </p>
            </Card>
          </>
        )}
      </div>
    </AppShell>
  )
}
