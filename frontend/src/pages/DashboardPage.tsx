import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowRight, Copy, FolderOpen, Plus, Search, Trash2 } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, EmptyState, Input, Skeleton } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useAuthStore, useToastStore } from '@/app/store'

interface CampaignSummary {
  id: string
  title: string
  status: 'draft' | 'generating' | 'ready' | 'failed'
  updated_at: string
  brief: {
    product: { name: string; category: string }
    objective_budget: { objective: string; budget: number; currency: string }
  }
}

type StatusFilter = 'all' | CampaignSummary['status']

const FILTERS: { id: StatusFilter; label: string }[] = [
  { id: 'all', label: 'All campaigns' },
  { id: 'draft', label: 'Drafts' },
  { id: 'generating', label: 'In progress' },
  { id: 'ready', label: 'Ready' },
  { id: 'failed', label: 'Needs attention' },
]

const STATUS_STYLES: Record<CampaignSummary['status'], string> = {
  draft: 'border-[var(--atelier-border)] text-[var(--atelier-muted)]',
  generating: 'border-[var(--atelier-gold)]/60 bg-[var(--atelier-gold)]/10 text-[var(--atelier-text)]',
  ready: 'border-emerald-700/25 bg-emerald-700/10 text-emerald-800 dark:text-emerald-300',
  failed: 'border-red-700/25 bg-red-700/10 text-red-700 dark:text-red-300',
}

function formatUpdatedAt(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Date unavailable'
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(date)
}

export default function DashboardPage() {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const pushToast = useToastStore((state) => state.push)
  const user = useAuthStore((state) => state.user)

  const { data: campaigns, isLoading, isError, error } = useQuery({
    queryKey: ['campaigns', search],
    queryFn: () =>
      apiFetch<CampaignSummary[]>(
        `/campaigns/${search.trim() ? `?q=${encodeURIComponent(search.trim())}` : ''}`,
      ),
  })

  const visibleCampaigns = useMemo(
    () =>
      (campaigns ?? []).filter(
        (campaign) => statusFilter === 'all' || campaign.status === statusFilter,
      ),
    [campaigns, statusFilter],
  )

  const duplicateMut = useMutation({
    mutationFn: (id: string) =>
      apiFetch<CampaignSummary>(`/campaigns/${id}/duplicate`, { method: 'POST' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['campaigns'] })
      pushToast('Campaign duplicated', 'success')
    },
    onError: (err: Error) => pushToast(err.message, 'error'),
  })

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/campaigns/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['campaigns'] })
      pushToast('Campaign deleted', 'success')
    },
    onError: (err: Error) => pushToast(err.message, 'error'),
  })

  const readyCount = campaigns?.filter((campaign) => campaign.status === 'ready').length ?? 0
  const draftCount = campaigns?.filter((campaign) => campaign.status === 'draft').length ?? 0

  return (
    <AppShell>
      <div className="mx-auto max-w-7xl px-5 py-8 sm:px-8 sm:py-12">
        <section className="relative mb-8 overflow-hidden rounded-[1.75rem] border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-6 py-8 sm:px-9 sm:py-10">
          <div className="absolute -right-10 -top-16 h-60 w-60 rounded-full border border-[var(--atelier-gold)]/20" aria-hidden="true" />
          <div className="relative flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--atelier-primary)]">
                Your workspace
              </p>
              <h1 className="mt-3 max-w-2xl text-4xl font-medium leading-tight sm:text-5xl">
                {user?.full_name ? `Welcome back, ${user.full_name.split(' ')[0]}.` : 'Your campaign desk.'}
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--atelier-muted)]">
                Every campaign, from first thought to final export, in one considered workspace.
              </p>
            </div>
            <Button onClick={() => navigate('/wizard')} className="shrink-0">
              <Plus className="h-4 w-4" /> New Campaign
            </Button>
          </div>
        </section>

        <section aria-label="Campaign overview" className="mb-8 grid gap-3 sm:grid-cols-3">
          {[
            { label: 'Campaigns in view', value: campaigns?.length ?? 0 },
            { label: 'Ready to share', value: readyCount },
            { label: 'Still taking shape', value: draftCount },
          ].map((stat) => (
            <Card key={stat.label} className="flex items-center justify-between px-5 py-4">
              <span className="text-sm text-[var(--atelier-muted)]">{stat.label}</span>
              <span className="font-editorial text-3xl font-semibold">{stat.value}</span>
            </Card>
          ))}
        </section>

        <section>
          <div className="mb-5 flex flex-col gap-4 border-b border-[var(--atelier-border)] pb-5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="font-editorial text-3xl font-semibold">Campaigns</h2>
                <p className="mt-1 text-sm text-[var(--atelier-muted)]">
                  Search, filter, and pick up where you left off.
                </p>
              </div>
              <div className="relative w-full sm:max-w-sm">
                <Search
                  className="absolute left-3.5 top-3.5 h-4 w-4 text-[var(--atelier-muted)]"
                  aria-hidden="true"
                />
                <Input
                  aria-label="Search campaigns by title"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search campaigns..."
                  className="pl-10"
                />
              </div>
            </div>
            <div className="flex gap-2 overflow-x-auto pb-1" aria-label="Filter campaigns by status">
              {FILTERS.map((filter) => (
                <button
                  key={filter.id}
                  type="button"
                  aria-pressed={statusFilter === filter.id}
                  onClick={() => setStatusFilter(filter.id)}
                  className={`shrink-0 rounded-full border px-3.5 py-2 text-xs font-medium transition-colors ${
                    statusFilter === filter.id
                      ? 'border-[var(--atelier-primary)] bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)]'
                      : 'border-[var(--atelier-border)] text-[var(--atelier-muted)] hover:text-[var(--atelier-text)]'
                  }`}
                >
                  {filter.label}
                </button>
              ))}
            </div>
          </div>

          {isLoading && (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {[1, 2, 3].map((item) => (
                <Skeleton key={item} className="h-56" />
              ))}
            </div>
          )}

          {isError && (
            <Card className="border-red-600/40 p-6 text-red-600" role="alert">
              <p className="font-medium">Your campaigns could not be loaded.</p>
              <p className="mt-1 text-sm">
                {error instanceof Error ? error.message : 'Please try again in a moment.'}
              </p>
            </Card>
          )}

          {!isLoading && !isError && campaigns?.length === 0 && (
            <EmptyState
              icon={<FolderOpen className="h-10 w-10" />}
              title="A fresh page"
              description="Create a campaign from your product brief, then shape the strategy and creative in your studio."
              action={
                <Button onClick={() => navigate('/wizard')}>
                  <Plus className="h-4 w-4" /> Create your first campaign
                </Button>
              }
            />
          )}

          {!isLoading && !isError && (campaigns?.length ?? 0) > 0 && visibleCampaigns.length === 0 && (
            <EmptyState
              icon={<Search className="h-10 w-10" />}
              title="No campaigns match this view"
              description="Try another status filter or search term."
              action={
                <Button
                  variant="secondary"
                  onClick={() => {
                    setSearch('')
                    setStatusFilter('all')
                  }}
                >
                  Clear filters
                </Button>
              }
            />
          )}

          {!isLoading && !isError && visibleCampaigns.length > 0 && (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {visibleCampaigns.map((campaign) => (
                <Card
                  key={campaign.id}
                  elevated
                  className="flex min-h-56 flex-col justify-between overflow-hidden p-5 transition-transform duration-200 hover:-translate-y-0.5"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-xs font-semibold uppercase tracking-[0.14em] text-[var(--atelier-muted)]">
                          {campaign.brief.product.category}
                        </p>
                        <h3 className="mt-2 line-clamp-2 font-editorial text-2xl font-semibold leading-tight">
                          {campaign.title}
                        </h3>
                      </div>
                      <span
                        className={`shrink-0 rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider ${STATUS_STYLES[campaign.status]}`}
                      >
                        {campaign.status === 'failed' ? 'Needs attention' : campaign.status}
                      </span>
                    </div>
                    <p className="mt-3 text-xs text-[var(--atelier-muted)]">
                      {campaign.brief.objective_budget.objective} ·{' '}
                      {campaign.brief.objective_budget.currency}{' '}
                      {campaign.brief.objective_budget.budget.toLocaleString()}
                    </p>
                  </div>

                  <div className="mt-5 flex items-center justify-between gap-2 border-t border-[var(--atelier-border)] pt-4">
                    <div>
                      <p className="text-[10px] uppercase tracking-wider text-[var(--atelier-muted)]">
                        Last updated
                      </p>
                      <p className="mt-0.5 text-xs">{formatUpdatedAt(campaign.updated_at)}</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() =>
                          navigate(
                            campaign.status === 'draft'
                              ? `/wizard/${campaign.id}`
                              : `/studio/${campaign.id}`,
                          )
                        }
                      >
                        {campaign.status === 'draft' ? 'Continue' : 'Open studio'}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label={`Duplicate ${campaign.title}`}
                        loading={duplicateMut.isPending && duplicateMut.variables === campaign.id}
                        onClick={() => duplicateMut.mutate(campaign.id)}
                      >
                        <Copy className="h-4 w-4" />
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label={`Delete ${campaign.title}`}
                        loading={deleteMut.isPending && deleteMut.variables === campaign.id}
                        onClick={() => deleteMut.mutate(campaign.id)}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  )
}
