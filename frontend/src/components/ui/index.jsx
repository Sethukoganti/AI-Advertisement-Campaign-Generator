import React from 'react'
export { Button } from './button'
export { Card } from './card'
export { Input } from './input'
export { Select, SelectItem } from './select'
export { ProgressTag } from './progress-tag'

export function Spinner({ className, ...props }) {
  return (
    <svg
      className={`animate-spin h-5 w-5 text-blue-600 ${className || ''}`}
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      {...props}
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
    </svg>
  )
}

export function SelectButton({ children, className, ...props }) {
  return (
    <button
      type="button"
      className={`px-3 py-1.5 border rounded-md text-sm font-medium hover:bg-gray-50 ${className || ''}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function Alert({ variant = 'default', children, className, ...props }) {
  const variantStyles = {
    default: 'bg-blue-50 border-blue-200 text-blue-800',
    destructive: 'bg-red-50 border-red-200 text-red-800',
    success: 'bg-green-50 border-green-200 text-green-800',
  }
  return (
    <div className={`p-4 rounded-md border text-sm ${variantStyles[variant] || variantStyles.default} ${className || ''}`} {...props}>
      {children}
    </div>
  )
}

export function Table({ className, children, ...props }) {
  return (
    <div className="w-full overflow-auto">
      <table className={`w-full caption-bottom text-sm ${className || ''}`} {...props}>
        {children}
      </table>
    </div>
  )
}

export function TableHead({ className, children, ...props }) {
  return <th className={`h-12 px-4 text-left align-middle font-medium text-muted-foreground ${className || ''}`} {...props}>{children}</th>
}

export function TableRow({ className, children, ...props }) {
  return <tr className={`border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted ${className || ''}`} {...props}>{children}</tr>
}

export function TableCell({ className, children, ...props }) {
  return <td className={`p-4 align-middle ${className || ''}`} {...props}>{children}</td>
}
