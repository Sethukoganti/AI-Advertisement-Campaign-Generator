import React from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { LogOut, Moon, Palette, Plus, Settings, Sun } from 'lucide-react'
import { APP_CONFIG } from '@/lib/config'
import { useTheme } from '@/hooks/useTheme'
import { useAuthStore } from '@/app/store'
import { Button } from '@/components/ui'

export function AppShell({ children }: { children: React.ReactNode }) {
  const { theme, toggleTheme } = useTheme()
  const { user, logout } = useAuthStore()
  const location = useLocation()
  const navigate = useNavigate()

  const navItems = [
    { to: '/dashboard', label: 'Campaigns' },
    { to: '/brand-kit', label: 'Brand Kit' },
    { to: '/settings', label: 'Settings' },
  ]

  return (
    <div className="min-h-screen flex flex-col atelier-grain">
      <header className="sticky top-0 z-30 border-b border-[var(--atelier-border)] bg-[var(--atelier-bg)]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-8">
            <Link to={user ? '/dashboard' : '/'} className="flex items-baseline gap-2">
              <span className="font-editorial text-2xl font-bold tracking-tight">
                {APP_CONFIG.appName}
              </span>
              <span className="hidden sm:inline text-xs uppercase tracking-widest text-[var(--atelier-muted)]">
                {APP_CONFIG.tagline}
              </span>
            </Link>

            {user && (
              <nav className="hidden md:flex items-center gap-1">
                {navItems.map((item) => {
                  const active = location.pathname.startsWith(item.to)
                  return (
                    <Link
                      key={item.to}
                      to={item.to}
                      className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                        active
                          ? 'bg-[var(--atelier-surface)] text-[var(--atelier-primary)] border border-[var(--atelier-border)]'
                          : 'text-[var(--atelier-muted)] hover:text-[var(--atelier-text)]'
                      }`}
                    >
                      {item.label}
                    </Link>
                  )
                })}
              </nav>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
              className="rounded-lg border border-[var(--atelier-border)] bg-[var(--atelier-surface)] p-2 text-[var(--atelier-text)] hover:border-[var(--atelier-primary)] cursor-pointer"
            >
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            {user ? (
              <>
                <Button size="sm" onClick={() => navigate('/wizard')}>
                  <Plus className="h-4 w-4" />
                  <span className="hidden sm:inline">New Campaign</span>
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  aria-label="Sign out"
                  onClick={() => {
                    logout()
                    navigate('/')
                  }}
                >
                  <LogOut className="h-4 w-4" />
                </Button>
              </>
            ) : (
              <Button size="sm" onClick={() => navigate('/auth')}>
                Sign in
              </Button>
            )}
          </div>
        </div>

        {user && (
          <div className="flex md:hidden items-center gap-4 border-t border-[var(--atelier-border)] px-4 py-2 text-xs">
            <Link to="/dashboard" className="text-[var(--atelier-text)] font-medium">
              Campaigns
            </Link>
            <Link to="/brand-kit" className="flex items-center gap-1 text-[var(--atelier-muted)]">
              <Palette className="h-3.5 w-3.5" /> Brand Kit
            </Link>
            <Link to="/settings" className="flex items-center gap-1 text-[var(--atelier-muted)]">
              <Settings className="h-3.5 w-3.5" /> Settings
            </Link>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>
    </div>
  )
}
