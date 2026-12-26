import React from 'react'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'
type Size = 'sm' | 'md' | 'lg'

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: Size
  loading?: boolean
}

const variantClasses: Record<Variant, string> = {
  primary:
    'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border border-transparent shadow-[0_6px_18px_-6px_rgba(140,45,35,0.45),inset_0_1px_0_rgba(255,255,255,0.24)] hover:-translate-y-0.5 hover:shadow-[0_10px_24px_-6px_rgba(140,45,35,0.55)] active:translate-y-0',
  secondary:
    'bg-[var(--atelier-surface)] text-[var(--atelier-text)] border border-[var(--atelier-border)] shadow-[0_4px_12px_-4px_rgba(27,24,21,0.08),inset_0_1px_0_rgba(255,255,255,0.2)] hover:-translate-y-0.5 hover:border-[var(--atelier-primary)] hover:shadow-[var(--atelier-shadow)] active:translate-y-0',
  ghost:
    'bg-transparent text-[var(--atelier-text)] border border-transparent hover:bg-[var(--atelier-border)]/35',
  danger:
    'bg-red-700 text-white border border-transparent shadow-[0_6px_18px_-6px_rgba(185,28,28,0.45)] hover:-translate-y-0.5 hover:bg-red-800 active:translate-y-0',
}

const sizeClasses: Record<Size, string> = {
  sm: 'min-h-10 px-4 py-2 text-sm',
  md: 'min-h-11 px-5 py-3 text-sm',
  lg: 'min-h-12 px-6 py-3.5 text-base',
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className = '',
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-xl font-medium transition-all duration-200 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none ${variantClasses[variant]} ${sizeClasses[size]} ${className}`}
      {...props}
    >
      {loading && (
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
      )}
      {children}
    </button>
  )
}
