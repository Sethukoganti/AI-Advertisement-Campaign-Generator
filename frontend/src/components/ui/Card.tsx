import React from 'react'

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  elevated?: boolean
}

export function Card({ elevated = false, className = '', children, ...props }: CardProps) {
  return (
    <div
      className={`rounded-2xl bg-[var(--atelier-surface)] border border-[var(--atelier-border)] transition-all duration-200 ${
        elevated
          ? 'atelier-3d-surface'
          : 'shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]'
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  )
}
