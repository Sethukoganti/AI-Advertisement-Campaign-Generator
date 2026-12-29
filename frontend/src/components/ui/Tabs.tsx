import React from 'react'

export interface TabItem {
  id: string
  label: string
}

export interface TabsProps {
  items: TabItem[]
  activeId: string
  onChange: (id: string) => void
}

export function Tabs({ items, activeId, onChange }: TabsProps) {
  return (
    <div
      role="tablist"
      className="flex flex-wrap gap-1.5 rounded-2xl border border-[var(--atelier-border)] bg-[var(--atelier-surface)]/80 p-1.5 backdrop-blur-md shadow-[var(--atelier-shadow)]"
    >
      {items.map((item) => {
        const active = item.id === activeId
        return (
          <button
            key={item.id}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onChange(item.id)}
            className={`px-3.5 py-2 rounded-xl text-sm font-medium transition-all duration-200 cursor-pointer ${
              active
                ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] shadow-[0_6px_16px_-6px_rgba(140,45,35,0.45)] -translate-y-px'
                : 'text-[var(--atelier-muted)] hover:text-[var(--atelier-text)] hover:bg-[var(--atelier-bg)]/70'
            }`}
          >
            {item.label}
          </button>
        )
      })}
    </div>
  )
}
