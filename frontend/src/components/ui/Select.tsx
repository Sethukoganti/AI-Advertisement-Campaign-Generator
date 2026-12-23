import React from 'react'

export interface SelectOption {
  value: string
  label: string
}

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string
  options: SelectOption[]
  error?: string
}

export function Select({ label, options, error, className = '', id, ...props }: SelectProps) {
  const selectId = id || React.useId()
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={selectId} className="block text-sm font-medium text-[var(--atelier-text)]">
          {label}
        </label>
      )}
      <select
        id={selectId}
        className={`w-full rounded-lg bg-[var(--atelier-bg)]/60 border border-[var(--atelier-border)] px-3.5 py-2.5 text-sm text-[var(--atelier-text)] focus:border-[var(--atelier-primary)] ${className}`}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  )
}
