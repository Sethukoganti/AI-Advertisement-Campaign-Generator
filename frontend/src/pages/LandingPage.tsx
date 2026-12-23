import { lazy, Suspense } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import { APP_CONFIG } from '@/lib/config'
import { AppShell } from '@/components/AppShell'
import { Button, Card } from '@/components/ui'
import { useAuthStore } from '@/app/store'

const CampaignArtwork = lazy(() => import('@/features/landing/CampaignArtwork'))

export default function LandingPage() {
  const user = useAuthStore((s) => s.user)
  const reduceMotion = Boolean(useReducedMotion())

  return (
    <AppShell>
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6 md:py-20">
        <div className="grid items-center gap-8 lg:grid-cols-[1.05fr_.95fr] lg:gap-4">
          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="relative z-10 max-w-3xl"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-[var(--atelier-border)] bg-[var(--atelier-surface)] px-3.5 py-1 text-xs uppercase tracking-widest text-[var(--atelier-muted)] mb-6">
              <Sparkles className="h-3.5 w-3.5 text-[var(--atelier-gold)]" />
              <span>{APP_CONFIG.tagline}</span>
            </div>

            <h1 className="font-bold mb-6">
              Product details go in. A complete editorial campaign comes out.
            </h1>

            <p className="text-lg text-[var(--atelier-muted)] max-w-2xl mb-8">
              Built for founders, small businesses, and lean marketing teams. Turn a product brief
              and photo into slogans, multi-channel copy, composed posters, calendars, and a
              deterministic budget plan.
            </p>

            <div className="flex flex-wrap gap-3">
              <Link to={user ? '/dashboard' : '/auth'}>
                <Button size="lg">
                  {user ? 'Open Studio Dashboard' : 'Start Your First Campaign'}
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/wizard">
                <Button size="lg" variant="secondary">
                  Launch Campaign Wizard
                </Button>
              </Link>
            </div>
          </motion.div>

          <motion.div
            initial={reduceMotion ? false : { opacity: 0, scale: 0.94 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.7, delay: reduceMotion ? 0 : 0.12 }}
            className="relative mx-auto h-[360px] w-full max-w-[500px] sm:h-[440px]"
            aria-hidden="true"
          >
            <div className="absolute inset-8 rounded-full bg-[var(--atelier-primary)]/10 blur-3xl" />
            <Suspense fallback={<div className="h-full w-full rounded-3xl bg-[var(--atelier-surface)]" />}>
              <CampaignArtwork reduceMotion={reduceMotion} />
            </Suspense>
            <motion.div
              initial={reduceMotion ? false : { opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: reduceMotion ? 0 : 0.55 }}
              className="absolute bottom-5 right-4 rounded-full border border-[var(--atelier-border)] bg-[var(--atelier-surface)]/90 px-4 py-2 text-[10px] uppercase tracking-[0.2em] text-[var(--atelier-muted)] shadow-sm backdrop-blur"
            >
              Brief to brand-ready campaign
            </motion.div>
          </motion.div>
        </div>

        <div className="mt-16 h-px w-full bg-[var(--atelier-gold)]/40" />

        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {[
            {
              title: 'Real Product Compositor',
              body: 'Place your actual product photo and logo onto curated templates with crisp typography—never garbled AI text.',
            },
            {
              title: 'Deterministic Budget Math',
              body: 'Channel and phase allocations computed in Python with interactive 100% sliders and labelled reach ranges.',
            },
            {
              title: 'Honest, Versioned Copy',
              body: 'Edit, regenerate, or restore any slogan, email, video script, or social post with claim-checking built in.',
            },
          ].map((item) => (
            <Card key={item.title} elevated className="p-6">
              <h3 className="text-2xl font-semibold mb-2">{item.title}</h3>
              <p className="text-sm text-[var(--atelier-muted)]">{item.body}</p>
            </Card>
          ))}
        </div>
      </section>
    </AppShell>
  )
}
