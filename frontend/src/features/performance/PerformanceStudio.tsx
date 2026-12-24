import { useMemo, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { BarChart3, Plus, Trash2 } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'
import { Button, Card, Input, Skeleton } from '@/components/ui'

interface PerformanceMetric {
  id: string
  platform: string
  variant: string
  recorded_on: string
  spend: number
  impressions: number
  clicks: number
  conversions: number
  revenue: number
  ctr: number | null
  conversion_rate: number | null
  roas: number | null
}

interface PerformanceStudioProps {
  campaignId: string
  currency: string
}

function formatNumber(value: number) {
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 }).format(value)
}

function formatMoney(value: number, currency: string) {
  return `${currency} ${new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(value)}`
}

export function PerformanceStudio({ campaignId, currency }: PerformanceStudioProps) {
  const queryClient = useQueryClient()
  const pushToast = useToastStore((state) => state.push)
  const queryKey = ['campaign-performance', campaignId]
  const {
    data: records = [],
    isLoading,
    isError,
    error,
  } = useQuery({
    queryKey,
    queryFn: () =>
      apiFetch<PerformanceMetric[]>(`/campaigns/${campaignId}/performance`),
  })

  const saveMetric = useMutation({
    mutationFn: (payload: Omit<PerformanceMetric, 'id' | 'ctr' | 'conversion_rate' | 'roas'>) =>
      apiFetch<PerformanceMetric>(`/campaigns/${campaignId}/performance`, {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey })
      pushToast('Performance saved', 'success')
    },
    onError: (cause: Error) => pushToast(cause.message, 'error'),
  })

  const removeMetric = useMutation({
    mutationFn: (metricId: string) =>
      apiFetch<void>(`/campaigns/${campaignId}/performance/${metricId}`, {
        method: 'DELETE',
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey })
      pushToast('Performance record removed', 'success')
    },
    onError: (cause: Error) => pushToast(cause.message, 'error'),
  })

  const variants = useMemo(() => {
    const totals = new Map<
      string,
      { spend: number; impressions: number; clicks: number; conversions: number; revenue: number }
    >()
    for (const record of records) {
      const total = totals.get(record.variant) ?? {
        spend: 0,
        impressions: 0,
        clicks: 0,
        conversions: 0,
        revenue: 0,
      }
      total.spend += record.spend
      total.impressions += record.impressions
      total.clicks += record.clicks
      total.conversions += record.conversions
      total.revenue += record.revenue
      totals.set(record.variant, total)
    }
    return Array.from(totals, ([variant, total]) => ({ variant, ...total })).sort(
      (a, b) => a.variant.localeCompare(b.variant),
    )
  }, [records])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    saveMetric.mutate(
      {
        platform: String(values.get('platform') ?? '').trim(),
        variant: String(values.get('variant') ?? '').trim(),
        recorded_on: String(values.get('recorded_on') ?? ''),
        spend: Number(values.get('spend') ?? 0),
        impressions: Number(values.get('impressions') ?? 0),
        clicks: Number(values.get('clicks') ?? 0),
        conversions: Number(values.get('conversions') ?? 0),
        revenue: Number(values.get('revenue') ?? 0),
      },
      { onSuccess: () => form.reset() },
    )
  }

  return (
    <div className="space-y-6">
      <Card elevated className="flex gap-4 p-5 sm:p-6">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[var(--atelier-primary)]/10 text-[var(--atelier-primary)]">
          <BarChart3 className="h-5 w-5" aria-hidden="true" />
        </div>
        <div>
          <h2 className="font-editorial text-2xl font-semibold">Learn from what you launch</h2>
          <p className="mt-1 max-w-3xl text-sm leading-6 text-[var(--atelier-muted)]">
            Add results when they are available and label each creative as Control, A, or B to
            compare variants. These are your reported figures, not estimates from Atelier.
          </p>
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <div className="mb-5">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--atelier-primary)]">
            Record results
          </p>
          <p className="mt-1 text-sm text-[var(--atelier-muted)]">
            Enter one platform, creative variant, and reporting date per record.
          </p>
        </div>
        <form className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" onSubmit={handleSubmit}>
          <Input name="platform" label="Platform" required maxLength={50} defaultValue="Instagram" />
          <Input
            name="variant"
            label="Creative label"
            required
            maxLength={60}
            defaultValue="Control"
            hint="Use the same label to group results."
          />
          <Input
            name="recorded_on"
            label="Reporting date"
            type="date"
            required
            defaultValue={new Date().toISOString().slice(0, 10)}
          />
          <Input name="spend" label={`Spend (${currency})`} type="number" min="0" step="0.01" defaultValue="0" />
          <Input name="impressions" label="Impressions" type="number" min="0" step="1" defaultValue="0" />
          <Input name="clicks" label="Clicks" type="number" min="0" step="1" defaultValue="0" />
          <Input name="conversions" label="Conversions" type="number" min="0" step="1" defaultValue="0" />
          <Input name="revenue" label={`Revenue (${currency})`} type="number" min="0" step="0.01" defaultValue="0" />
          <div className="sm:col-span-2 lg:col-span-4">
            <Button type="submit" loading={saveMetric.isPending}>
              <Plus className="h-4 w-4" /> Save performance
            </Button>
          </div>
        </form>
      </Card>

      {isLoading && <Skeleton className="h-36" />}
      {isError && (
        <Card className="p-5 text-sm text-red-600">
          {error instanceof Error ? error.message : 'Could not load performance records.'}
        </Card>
      )}

      {!isLoading && !isError && variants.length > 0 && (
        <section aria-labelledby="variant-comparison-title">
          <div className="mb-3">
            <h2 id="variant-comparison-title" className="font-editorial text-2xl font-semibold">
              Variant comparison
            </h2>
            <p className="text-sm text-[var(--atelier-muted)]">
              Totals combine records with the same creative label.
            </p>
          </div>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {variants.map((variant) => (
              <Card key={variant.variant} elevated className="p-5">
                <div className="flex items-baseline justify-between gap-3">
                  <h3 className="font-editorial text-2xl font-semibold">{variant.variant}</h3>
                  <span className="text-xs text-[var(--atelier-muted)]">
                    {formatNumber(variant.impressions)} impressions
                  </span>
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-x-3 gap-y-4 text-sm">
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Click-through rate</dt>
                    <dd className="mt-1 font-semibold">
                      {variant.impressions ? `${((variant.clicks / variant.impressions) * 100).toFixed(2)}%` : '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Conversion rate</dt>
                    <dd className="mt-1 font-semibold">
                      {variant.clicks ? `${((variant.conversions / variant.clicks) * 100).toFixed(2)}%` : '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Spend</dt>
                    <dd className="mt-1 font-semibold">{formatMoney(variant.spend, currency)}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Return on ad spend</dt>
                    <dd className="mt-1 font-semibold">
                      {variant.spend ? `${(variant.revenue / variant.spend).toFixed(2)}×` : '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Conversions</dt>
                    <dd className="mt-1 font-semibold">{formatNumber(variant.conversions)}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-[var(--atelier-muted)]">Revenue</dt>
                    <dd className="mt-1 font-semibold">{formatMoney(variant.revenue, currency)}</dd>
                  </div>
                </dl>
              </Card>
            ))}
          </div>
        </section>
      )}

      {!isLoading && !isError && records.length > 0 && (
        <Card className="overflow-hidden">
          <div className="border-b border-[var(--atelier-border)] p-5">
            <h2 className="font-editorial text-2xl font-semibold">Reported results</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-[var(--atelier-bg)]/70 text-xs text-[var(--atelier-muted)]">
                <tr>
                  <th scope="col" className="px-5 py-3 font-medium">Date</th>
                  <th scope="col" className="px-5 py-3 font-medium">Platform</th>
                  <th scope="col" className="px-5 py-3 font-medium">Creative</th>
                  <th scope="col" className="px-5 py-3 font-medium">Spend</th>
                  <th scope="col" className="px-5 py-3 font-medium">Clicks</th>
                  <th scope="col" className="px-5 py-3 font-medium">Conversions</th>
                  <th scope="col" className="px-5 py-3 font-medium">ROAS</th>
                  <th scope="col" className="px-5 py-3">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--atelier-border)]">
                {records.map((record) => (
                  <tr key={record.id}>
                    <td className="whitespace-nowrap px-5 py-3">{record.recorded_on}</td>
                    <td className="px-5 py-3">{record.platform}</td>
                    <td className="px-5 py-3">{record.variant}</td>
                    <td className="whitespace-nowrap px-5 py-3">{formatMoney(record.spend, currency)}</td>
                    <td className="px-5 py-3">{formatNumber(record.clicks)}</td>
                    <td className="px-5 py-3">{formatNumber(record.conversions)}</td>
                    <td className="px-5 py-3">{record.roas === null ? '—' : `${record.roas.toFixed(2)}×`}</td>
                    <td className="px-5 py-3 text-right">
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label={`Remove ${record.variant} results from ${record.platform} on ${record.recorded_on}`}
                        loading={removeMetric.isPending && removeMetric.variables === record.id}
                        onClick={() => removeMetric.mutate(record.id)}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {!isLoading && !isError && records.length === 0 && (
        <Card className="p-8 text-center">
          <p className="font-editorial text-2xl">Your first results will tell a story.</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-[var(--atelier-muted)]">
            Add reported performance above to compare creative variants. Estimates in your campaign
            plan remain separate from these actuals.
          </p>
        </Card>
      )}
    </div>
  )
}
