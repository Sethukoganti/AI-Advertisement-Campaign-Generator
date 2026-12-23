import { useMemo, useState } from 'react'
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, Download } from 'lucide-react'
import { Button, Card } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'

export interface CalendarEventItem {
  id: string
  date: string
  platform: string
  phase: string
  title: string
  notes: string
}

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

function parseDate(value: string): Date {
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

function dateKey(value: Date): string {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function mondayStart(value: Date): Date {
  const result = new Date(value.getFullYear(), value.getMonth(), value.getDate())
  result.setDate(result.getDate() - ((result.getDay() + 6) % 7))
  return result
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
  const [anchorDate, setAnchorDate] = useState(() =>
    events.length ? parseDate(events[0].date) : new Date(),
  )
  const [dragId, setDragId] = useState<string | null>(null)
  const token = useAuthStore((s) => s.token)
  const pushToast = useToastStore((s) => s.push)

  const days = useMemo(() => {
    const start =
      view === 'week'
        ? mondayStart(anchorDate)
        : mondayStart(new Date(anchorDate.getFullYear(), anchorDate.getMonth(), 1))
    const count = view === 'week' ? 7 : 42
    return Array.from({ length: count }, (_, index) => {
      const date = new Date(start)
      date.setDate(start.getDate() + index)
      return date
    })
  }, [anchorDate, view])

  const eventsByDate = useMemo(() => {
    const grouped = new Map<string, CalendarEventItem[]>()
    events.forEach((event) => {
      const current = grouped.get(event.date) || []
      current.push(event)
      grouped.set(event.date, current)
    })
    return grouped
  }, [events])

  const navigate = (direction: -1 | 1) => {
    setAnchorDate((current) => {
      const next = new Date(current)
      if (view === 'week') next.setDate(next.getDate() + direction * 7)
      else next.setMonth(next.getMonth() + direction)
      return next
    })
  }

  const moveEvent = (date: string) => {
    if (!dragId) return
    const updated = events.map((event) => (event.id === dragId ? { ...event, date } : event))
    onReschedule(updated)
    setDragId(null)
  }

  const downloadExport = async (ext: 'csv' | 'ics') => {
    try {
      const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
      const res = await fetch(`${base}/export/campaigns/${campaignId}/calendar.${ext}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!res.ok) throw new Error(`Unable to export calendar as ${ext.toUpperCase()}`)
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `calendar-${campaignId}.${ext}`
      a.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (err) {
      pushToast((err as Error).message, 'error')
    }
  }

  const heading =
    view === 'month'
      ? anchorDate.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
      : `${days[0].toLocaleDateString(undefined, { month: 'short', day: 'numeric' })} - ${days[6].toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}`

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

      <div className="flex items-center justify-between gap-3">
        <Button size="sm" variant="secondary" aria-label="Previous calendar period" onClick={() => navigate(-1)}>
          <ChevronLeft className="h-4 w-4" />
        </Button>
        <h4 className="text-lg font-semibold">{heading}</h4>
        <Button size="sm" variant="secondary" aria-label="Next calendar period" onClick={() => navigate(1)}>
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>

      <p className="text-xs text-[var(--atelier-muted)]">
        Drag a scheduled post onto a date to reschedule it. {events.length} scheduled item(s).
      </p>

      {events.length === 0 ? (
        <div className="rounded-xl border border-dashed border-[var(--atelier-border)] p-8 text-center text-sm text-[var(--atelier-muted)]">
          No scheduled posts yet. Generate a campaign to build the calendar.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <div className="min-w-[700px]">
            <div className="grid grid-cols-7 border-l border-t border-[var(--atelier-border)]">
              {WEEKDAYS.map((day) => (
                <div key={day} className="border-b border-r border-[var(--atelier-border)] px-2 py-2 text-center text-xs font-semibold text-[var(--atelier-muted)]">
                  {day}
                </div>
              ))}
              {days.map((day) => {
                const key = dateKey(day)
                const dayEvents = eventsByDate.get(key) || []
                const isCurrentMonth = day.getMonth() === anchorDate.getMonth()
                return (
                  <div
                    key={key}
                    onDragOver={(event) => event.preventDefault()}
                    onDrop={() => moveEvent(key)}
                    className={`min-h-28 border-b border-r border-[var(--atelier-border)] p-2 transition-colors ${
                      isCurrentMonth || view === 'week' ? 'bg-[var(--atelier-surface)]' : 'bg-[var(--atelier-bg)]/60'
                    }`}
                  >
                    <p className={`mb-1 text-xs ${isCurrentMonth || view === 'week' ? '' : 'text-[var(--atelier-muted)]/50'}`}>
                      {day.getDate()}
                    </p>
                    <div className="space-y-1">
                      {dayEvents.map((event) => (
                        <div
                          key={event.id}
                          draggable
                          onDragStart={() => setDragId(event.id)}
                          onDragEnd={() => setDragId(null)}
                          className="cursor-grab rounded-md bg-[var(--atelier-primary)]/10 px-2 py-1 text-[10px] leading-snug text-[var(--atelier-text)] active:cursor-grabbing"
                          title={`${event.title} - ${event.platform} - ${event.phase}`}
                        >
                          <span className="font-semibold">{event.platform}</span>
                          <span className="block truncate">{event.title}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}
    </Card>
  )
}
