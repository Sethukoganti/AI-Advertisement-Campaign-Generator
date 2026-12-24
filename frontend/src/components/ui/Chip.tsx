import React from 'react'

export interface ChipProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  selected?: boolean
}

export function Chip({ selected = false, className = '', children, ...props }: ChipProps) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-10 items-center gap-1.5 rounded-full px-4 py-2 text-sm font-medium border transition-colors cursor-pointer ${
        selected
          ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-[var(--atelier-primary)]'
          : 'bg-[var(--atelier-surface)] text-[var(--atelier-text)] border-[var(--atelier-border)] hover:border-[var(--atelier-primary)]'
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}
