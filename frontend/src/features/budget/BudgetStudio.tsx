import { useState } from 'react'
import { Button, Card } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'

export interface BudgetPlan {
  total_budget: number
  currency: string
  duration_days: number
  daily_average: number
  channels: {
    channel: string
    percentage: number
    amount: number
    estimated_clicks_range: [number, number]
    is_estimate: boolean
  }[]
  phases: { phase: string; percentage: number; amount: number }[]
  estimated_total_clicks_range: [number, number]
  estimated_reach_range: [number, number]
  is_estimate: boolean
  assumptions: string
}

export function BudgetStudio({
  campaignId,
  plan,
  onUpdated,
}: {
  campaignId: string
  plan: BudgetPlan
  onUpdated: (next: BudgetPlan) => void
}) {
  const pushToast = useToastStore((s) => s.push)
  const [weights, setWeights] = useState<Record<string, number>>(() =>
    Object.fromEntries(plan.channels.map((c) => [c.channel, c.percentage])),
  )
  const [saving, setSaving] = useState(false)
  const totalWeight = Object.values(weights).reduce((sum, value) => sum + value, 0)

  const handleSliderChange = (channel: string, newVal: number) => {
    const clamped = Math.max(0, Math.min(100, newVal))
    const others = Object.keys(weights).filter((k) => k !== channel)
    const othersSum = others.reduce((acc, k) => acc + weights[k], 0)
    const next: Record<string, number> = { [channel]: clamped }
    if (others.length === 0) {
      setWeights(next)
      return
    }

    const remainingTenths = Math.round((100 - clamped) * 10)
    const ratios = others.map((key) => ({
      key,
      exactTenths:
        remainingTenths * (othersSum > 0 ? weights[key] / othersSum : 1 / others.length),
    }))
    const allocatedTenths = ratios.map((entry) => Math.floor(entry.exactTenths))
    const unallocatedTenths = remainingTenths - allocatedTenths.reduce((sum, value) => sum + value, 0)
    const remainderOrder = ratios
      .map((entry, index) => ({ index, fraction: entry.exactTenths - allocatedTenths[index] }))
      .sort((a, b) => b.fraction - a.fraction)
    for (let index = 0; index < unallocatedTenths; index += 1) {
      allocatedTenths[remainderOrder[index % remainderOrder.length].index] += 1
    }
    ratios.forEach((entry, index) => {
      next[entry.key] = allocatedTenths[index] / 10
    })
    setWeights(next)
  }

  const handleRecalculate = async () => {
    setSaving(true)
    try {
      const updated = await apiFetch<BudgetPlan>(`/campaigns/${campaignId}/budget/recalculate`, {
        method: 'POST',
        body: JSON.stringify({ weights }),
      })
      onUpdated(updated)
      pushToast('Budget recalculated deterministically', 'success')
    } catch (err) {
      pushToast((err as Error).message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <Card elevated className="p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-2xl font-semibold">Deterministic Budget & Allocation</h3>
            <p className="text-xs text-[var(--atelier-muted)]">
              Total: {plan.currency} {plan.total_budget.toLocaleString()} · Daily Avg:{' '}
              {plan.currency} {plan.daily_average.toLocaleString()}
            </p>
          </div>
          <Button size="sm" loading={saving} onClick={handleRecalculate}>
            Apply Allocation (100%)
          </Button>
        </div>
        <p className="text-right text-xs text-[var(--atelier-muted)]">
          Allocation total: {totalWeight.toFixed(1)}%
        </p>

        <div className="space-y-4">
          {plan.channels.map((ch) => {
            const pct = weights[ch.channel] ?? ch.percentage
            return (
              <div key={ch.channel} className="space-y-1.5">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium">{ch.channel}</span>
                  <span>
                    {pct.toFixed(1)}% · {plan.currency}{' '}
                    {((plan.total_budget * pct) / 100).toLocaleString(undefined, {
                      maximumFractionDigits: 0,
                    })}
                  </span>
                </div>
                <div className="h-2 w-full rounded-full bg-[var(--atelier-border)]/50 overflow-hidden">
                  <div
                    className="h-full bg-[var(--atelier-primary)] transition-all"
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={1}
                  value={pct}
                  onChange={(e) => handleSliderChange(ch.channel, Number(e.target.value))}
                  className="w-full accent-[var(--atelier-primary)]"
                />
                <p className="text-xs text-[var(--atelier-muted)]">
                  Planning Estimate: {ch.estimated_clicks_range[0]}–{ch.estimated_clicks_range[1]}{' '}
                  clicks
                </p>
              </div>
            )
          })}
        </div>

        <div className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)]/50 p-4 text-xs text-[var(--atelier-muted)] space-y-1">
          <p className="font-semibold text-[var(--atelier-text)]">
            Planning Estimates (Not Guaranteed)
          </p>
          <p>
            Estimated Total Clicks: {plan.estimated_total_clicks_range[0].toLocaleString()}–
            {plan.estimated_total_clicks_range[1].toLocaleString()} · Estimated Reach:{' '}
            {plan.estimated_reach_range[0].toLocaleString()}–
            {plan.estimated_reach_range[1].toLocaleString()}
          </p>
          <p>{plan.assumptions}</p>
        </div>
      </Card>
    </div>
  )
}
