import React from 'react'

export interface EmptyStateProps {
  icon?: React.ReactNode
  title: string
  description: string
  action?: React.ReactNode
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center text-center rounded-2xl border border-dashed border-[var(--atelier-border)] bg-[var(--atelier-surface)]/60 px-6 py-14">
      {icon && <div className="mb-3 text-[var(--atelier-muted)]">{icon}</div>}
      <h3 className="text-2xl font-semibold mb-1">{title}</h3>
      <p className="text-sm text-[var(--atelier-muted)] max-w-md mb-6">{description}</p>
      {action}
    </div>
  )
}
