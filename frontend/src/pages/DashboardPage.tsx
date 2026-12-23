import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Copy, FolderOpen, Plus, Search, Trash2 } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, EmptyState, Input, Skeleton } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'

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

export default function DashboardPage() {
  const [search, setSearch] = useState('')
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const pushToast = useToastStore((s) => s.push)

  const { data: campaigns, isLoading, isError, error } = useQuery({
    queryKey: ['campaigns', search],
    queryFn: () =>
      apiFetch<CampaignSummary[]>(
        `/campaigns/${search.trim() ? `?q=${encodeURIComponent(search.trim())}` : ''}`,
      ),
  })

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

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between mb-8">
          <div>
            <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)] mb-1">
              Workspace
            </p>
            <h1 className="text-4xl font-bold">Your Campaigns</h1>
          </div>
          <Button onClick={() => navigate('/wizard')}>
            <Plus className="h-4 w-4" />
            New Campaign
          </Button>
        </div>

        <div className="mb-8 max-w-md relative">
          <Search className="h-4 w-4 text-[var(--atelier-muted)] absolute left-3.5 top-3.5" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search campaigns by title..."
            className="pl-10"
          />
        </div>

        {isLoading && (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-44" />
            ))}
          </div>
        )}

        {isError && (
          <Card className="p-6 border-red-600/40 text-red-600">
            <p className="text-sm font-medium">Failed to load campaigns: {(error as Error).message}</p>
          </Card>
        )}

        {!isLoading && !isError && campaigns && campaigns.length === 0 && (
          <EmptyState
            icon={<FolderOpen className="h-10 w-10" />}
            title="No campaigns yet"
            description="Start the 6-step campaign wizard with your product details, photo, audience, and budget."
            action={
              <Button onClick={() => navigate('/wizard')}>
                <Plus className="h-4 w-4" /> Create your first campaign
              </Button>
            }
          />
        )}

        {!isLoading && !isError && campaigns && campaigns.length > 0 && (
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {campaigns.map((camp) => (
              <Card key={camp.id} elevated className="p-6 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
                      {camp.brief.product.category}
                    </span>
                    <span className="rounded-full border border-[var(--atelier-border)] px-2.5 py-0.5 text-[11px] font-medium capitalize">
                      {camp.status}
                    </span>
                  </div>
                  <h3 className="text-2xl font-semibold mb-1">{camp.title}</h3>
                  <p className="text-xs text-[var(--atelier-muted)]">
                    {camp.brief.objective_budget.objective} · {camp.brief.objective_budget.currency}{' '}
                    {camp.brief.objective_budget.budget.toLocaleString()}
                  </p>
                </div>

                <div className="flex items-center justify-between border-t border-[var(--atelier-border)] pt-4">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() =>
                      navigate(camp.status === 'draft' ? `/wizard/${camp.id}` : `/studio/${camp.id}`)
                    }
                  >
                    {camp.status === 'draft' ? 'Continue Wizard' : 'Open Studio'}
                  </Button>
                  <div className="flex items-center gap-1">
                    <Button
                      size="sm"
                      variant="ghost"
                      aria-label="Duplicate campaign"
                      onClick={() => duplicateMut.mutate(camp.id)}
                    >
                      <Copy className="h-4 w-4" />
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      aria-label="Delete campaign"
                      onClick={() => deleteMut.mutate(camp.id)}
                    >
                      <Trash2 className="h-4 w-4 text-red-600" />
                    </Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  )
}
