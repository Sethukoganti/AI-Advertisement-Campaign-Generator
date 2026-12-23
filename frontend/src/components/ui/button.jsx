import React from 'react'

export function Button({ className, variant = 'default', children, onClick, disabled, type = 'button', ...props }) {
  const variantStyles = {
    default: 'bg-blue-600 text-white hover:bg-blue-700 px-4 py-2 rounded-md shadow-sm transition-colors',
    destructive: 'bg-red-600 text-white hover:bg-red-700 px-4 py-2 rounded-md shadow-sm transition-colors',
    outline: 'border border-gray-300 bg-white hover:bg-gray-50 text-gray-700 px-4 py-2 rounded-md shadow-sm transition-colors',
    secondary: 'bg-slate-800 text-slate-100 hover:bg-slate-700 px-4 py-2 rounded-md shadow-sm transition-colors',
    ghost: 'hover:bg-gray-100 text-gray-700 px-4 py-2 rounded-md transition-colors',
  }

  return (
    <button
      type={type}
      className={`
        inline-flex items-center justify-center text-sm font-medium focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:pointer-events-none
        ${variantStyles[variant] || variantStyles.default}
        ${className || ''}
      `}
      onClick={onClick}
      disabled={disabled}
      {...props}
    >
      {children}
    </button>
  )
}
