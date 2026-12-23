import React from 'react'

export function Card({ className, children, ...props }) {
  return (
    <div className={`rounded-lg border border-border bg-card p-6 shadow-sm ${className || ''}`} {...props}>
      {children}
    </div>
  )
}