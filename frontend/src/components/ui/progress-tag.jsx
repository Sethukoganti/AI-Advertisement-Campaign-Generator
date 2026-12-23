import React from 'react'

export function ProgressTag({ small = false, className, children, ...props }) {
  const baseClasses = `
    inline-flex h-2 w-2 rounded-full
    transition-colors duration-200
    data-[state=active]:bg-primary
    data-[state=complete]:bg-primary
  `

  return (
    <span className={`${baseClasses} ${className || ''}`} {...props}>
      {children}
    </span>
  )
}