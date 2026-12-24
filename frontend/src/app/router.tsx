import React from 'react'
import { lazy, Suspense } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { useAuthStore } from '@/app/store'
import LandingPage from '@/pages/LandingPage'

const AuthPage = lazy(() => import('@/pages/AuthPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const WizardPage = lazy(() => import('@/pages/WizardPage'))
const StudioPage = lazy(() => import('@/pages/StudioPage'))
const BrandKitPage = lazy(() => import('@/pages/BrandKitPage'))
const ReportPage = lazy(() => import('@/pages/ReportPage'))
const SettingsPage = lazy(() => import('@/pages/SettingsPage'))

function loadPage(page: React.ReactNode) {
  return (
    <Suspense
      fallback={
        <main className="flex min-h-[60vh] items-center justify-center px-4" role="status">
          <span className="font-editorial text-2xl italic text-[var(--atelier-muted)]">
            Preparing your studio…
          </span>
        </main>
      }
    >
      {page}
    </Suspense>
  )
}

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token)
  if (!token) return <Navigate to="/auth" replace />
  return <>{children}</>
}

export const router = createBrowserRouter([
  { path: '/', element: <LandingPage /> },
  { path: '/auth', element: loadPage(<AuthPage />) },
  {
    path: '/dashboard',
    element: (
      <ProtectedRoute>
        {loadPage(<DashboardPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/wizard',
    element: (
      <ProtectedRoute>
        {loadPage(<WizardPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/wizard/:id',
    element: (
      <ProtectedRoute>
        {loadPage(<WizardPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/studio/:id',
    element: (
      <ProtectedRoute>
        {loadPage(<StudioPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/brand-kit',
    element: (
      <ProtectedRoute>
        {loadPage(<BrandKitPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/report/:id',
    element: (
      <ProtectedRoute>
        {loadPage(<ReportPage />)}
      </ProtectedRoute>
    ),
  },
  {
    path: '/settings',
    element: (
      <ProtectedRoute>
        {loadPage(<SettingsPage />)}
      </ProtectedRoute>
    ),
  },
])
