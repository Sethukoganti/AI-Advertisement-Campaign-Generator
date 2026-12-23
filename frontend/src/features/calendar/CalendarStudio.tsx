import { useState } from 'react'
import { Calendar as CalendarIcon, Download } from 'lucide-react'
import { Button, Card } from '@/components/ui'
import { useAuthStore } from '@/app/store'

export interface CalendarEventItem {
  id: string
  date: string
  platform: string
  phase: string
  title: string
  notes: string
}

export function CalendarStudio({
  campaignId,
  events,
  onReschedule,
}: {
  campaignId: string
  events: CalendarEventItem[]
  onReschedule: (updated: CalendarEventItem[]) => void
}) {
  const [view, setView] = useState<'month' | 'week'>('month')
  const [dragId, setDragId] = useState<string | null>(null)
  const token = useAuthStore((s) => s.token)

  const visible = view === 'week' ? events.slice(0, 7) : events

  const downloadExport = async (ext: 'csv' | 'ics') => {
    const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
    const res = await fetch(`${base}/export/campaigns/${campaignId}/calendar.${ext}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!res.ok) return
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `calendar-${campaignId}.${ext}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Card elevated className="p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <CalendarIcon className="h-5 w-5 text-[var(--atelier-primary)]" />
          <h3 className="text-2xl font-semibold">Content Calendar</h3>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant={view === 'month' ? 'primary' : 'secondary'}
            onClick={() => setView('month')}
          >
            Month
          </Button>
          <Button
            size="sm"
            variant={view === 'week' ? 'primary' : 'secondary'}
            onClick={() => setView('week')}
          >
            Week
          </Button>
          <Button size="sm" variant="secondary" onClick={() => downloadExport('csv')}>
            <Download className="h-3.5 w-3.5" /> CSV
          </Button>
          <Button size="sm" variant="secondary" onClick={() => downloadExport('ics')}>
            <Download className="h-3.5 w-3.5" /> .ICS
          </Button>
        </div>
      </div>

      <p className="text-xs text-[var(--atelier-muted)]">
        Drag any scheduled card onto another card to swap/reschedule dates.
      </p>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {visible.map((ev) => (
          <div
            key={ev.id}
            draggable
            onDragStart={() => setDragId(ev.id)}
            onDragOver={(e) => e.preventDefault()}
            onDrop={() => {
              if (!dragId || dragId === ev.id) return
              const src = events.find((x) => x.id === dragId)
              if (!src) return
              const updated = events.map((x) => {
                if (x.id === src.id) return { ...x, date: ev.date }
                if (x.id === ev.id) return { ...x, date: src.date }
                return x
              })
              onReschedule(updated)
              setDragId(null)
            }}
            className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)]/50 p-4 cursor-grab active:cursor-grabbing hover:border-[var(--atelier-primary)] transition-colors"
          >
            <div className="flex items-center justify-between text-xs text-[var(--atelier-muted)] mb-1">
              <span>{ev.date}</span>
              <span className="font-medium text-[var(--atelier-primary)]">{ev.platform}</span>
            </div>
            <p className="text-sm font-semibold">{ev.title}</p>
            <p className="text-xs text-[var(--atelier-muted)] mt-1">{ev.phase} phase</p>
          </div>
        ))}
      </div>
    </Card>
  )
}
