import { useCallback, useEffect, useState } from 'react'

export type ThemeMode = 'light' | 'dark'

const STORAGE_KEY = 'atelier-theme'

function getInitialTheme(): ThemeMode {
  if (typeof document !== 'undefined') {
    const attr = document.documentElement.dataset.theme
    if (attr === 'light' || attr === 'dark') return attr
  }
  if (typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    return 'dark'
  }
  return 'light'
}

export function useTheme() {
  const [theme, setTheme] = useState<ThemeMode>(getInitialTheme)

  const applyTheme = useCallback((next: ThemeMode) => {
    document.documentElement.dataset.theme = next
    document.documentElement.classList.toggle('dark', next === 'dark')
    localStorage.setItem(STORAGE_KEY, next)
    setTheme(next)
  }, [])

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = () => {
      if (!localStorage.getItem(STORAGE_KEY)) {
        applyTheme(mq.matches ? 'dark' : 'light')
      }
    }
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [applyTheme])

  const toggleTheme = useCallback(
    (event?: React.MouseEvent<HTMLElement>) => {
      const next: ThemeMode = theme === 'light' ? 'dark' : 'light'
      const x = event ? `${event.clientX}px` : '50%'
      const y = event ? `${event.clientY}px` : '50%'
      document.documentElement.style.setProperty('--reveal-x', x)
      document.documentElement.style.setProperty('--reveal-y', y)

      const docWithVT = document as Document & {
        startViewTransition?: (cb: () => void) => void
      }
      if (docWithVT.startViewTransition && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        docWithVT.startViewTransition(() => applyTheme(next))
      } else {
        applyTheme(next)
      }
    },
    [theme, applyTheme],
  )

  return { theme, setTheme: applyTheme, toggleTheme }
}
