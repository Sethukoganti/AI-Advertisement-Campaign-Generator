import { X } from 'lucide-react'
import { useToastStore } from '@/app/store'

export function ToastViewport() {
  const { toasts, dismiss } = useToastStore()
  if (toasts.length === 0) return null

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm">
      {toasts.map((t) => (
        <div
          key={t.id}
          role="status"
          className={`flex items-center justify-between gap-3 rounded-xl border px-4 py-3 text-sm shadow-lg ${
            t.variant === 'error'
              ? 'bg-red-950 text-red-100 border-red-800'
              : t.variant === 'success'
                ? 'bg-[var(--atelier-surface)] text-[var(--atelier-text)] border-[var(--atelier-gold)]'
                : 'bg-[var(--atelier-surface)] text-[var(--atelier-text)] border-[var(--atelier-border)]'
          }`}
        >
          <span>{t.title}</span>
          <button
            type="button"
            aria-label="Dismiss notification"
            onClick={() => dismiss(t.id)}
            className="opacity-70 hover:opacity-100 cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      ))}
    </div>
  )
}
