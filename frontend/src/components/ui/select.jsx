import React from 'react'

export function Select({ className, value, onValueChange, children, ...props }) {
  return (
    <div className={`rounded-md border border-input bg-background ${className || ''}`}>
      <select
        value={value}
        onChange={(e) => onValueChange(e.target.value)}
        {...props}
      >
        {children}
      </select>
    </div>
  )
}

export function SelectItem({ value, children, ...props }) {
  return (
    <option value={value} {...props}>
      {children}
    </option>
  )
}