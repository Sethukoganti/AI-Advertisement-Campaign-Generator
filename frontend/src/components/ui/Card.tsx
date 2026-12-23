import React from 'react'

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  elevated?: boolean
}

export function Card({ elevated = false, className = '', children, ...props }: CardProps) {
  return (
    <div
      className={`rounded-xl bg-[var(--atelier-surface)] border border-[var(--atelier-border)] ${
        elevated ? 'shadow-[var(--atelier-shadow)]' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  )
}
