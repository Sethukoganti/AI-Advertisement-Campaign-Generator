import React from 'react'

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string
  error?: string
  hint?: string
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, hint, className = '', id, ...props }, ref) => {
    const inputId = id || React.useId()
    return (
      <div className="space-y-1.5">
        {label && (
          <label htmlFor={inputId} className="block text-sm font-medium text-[var(--atelier-text)]">
            {label}
          </label>
        )}
        <input
          id={inputId}
          ref={ref}
          className={`w-full rounded-lg bg-[var(--atelier-bg)]/60 border px-3.5 py-2.5 text-sm text-[var(--atelier-text)] placeholder:text-[var(--atelier-muted)]/70 transition-colors ${
            error
              ? 'border-red-600'
              : 'border-[var(--atelier-border)] focus:border-[var(--atelier-primary)]'
          } ${className}`}
          {...props}
        />
        {hint && !error && <p className="text-xs text-[var(--atelier-muted)]">{hint}</p>}
        {error && <p className="text-xs text-red-600">{error}</p>}
      </div>
    )
  },
)
Input.displayName = 'Input'

export interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string
  error?: string
}

export const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, className = '', id, ...props }, ref) => {
    const areaId = id || React.useId()
    return (
      <div className="space-y-1.5">
        {label && (
          <label htmlFor={areaId} className="block text-sm font-medium text-[var(--atelier-text)]">
            {label}
          </label>
        )}
        <textarea
          id={areaId}
          ref={ref}
          className={`w-full rounded-lg bg-[var(--atelier-bg)]/60 border px-3.5 py-2.5 text-sm text-[var(--atelier-text)] placeholder:text-[var(--atelier-muted)]/70 transition-colors ${
            error
              ? 'border-red-600'
              : 'border-[var(--atelier-border)] focus:border-[var(--atelier-primary)]'
          } ${className}`}
          {...props}
        />
        {error && <p className="text-xs text-red-600">{error}</p>}
      </div>
    )
  },
)
Textarea.displayName = 'Textarea'
