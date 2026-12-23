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
      className="flex flex-wrap gap-1 border-b border-[var(--atelier-border)] pb-2"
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
            className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-colors cursor-pointer ${
              active
                ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)]'
                : 'text-[var(--atelier-muted)] hover:text-[var(--atelier-text)]'
            }`}
          >
            {item.label}
          </button>
        )
      })}
    </div>
  )
}
