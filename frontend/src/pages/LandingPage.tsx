import { Link } from 'react-router-dom'
import { ArrowDown, ArrowRight, ArrowUpRight, Check, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import { APP_CONFIG } from '@/lib/config'
import { AppShell } from '@/components/AppShell'
import { Button } from '@/components/ui'
import { useAuthStore } from '@/app/store'

const steps = [
  {
    number: '01',
    title: 'Begin with the brief',
    description: 'Share what you make, who it is for, and what you want your campaign to achieve.',
  },
  {
    number: '02',
    title: 'Build the whole story',
    description: 'Shape a connected direction for your copy, social posts, posters, and calendar.',
  },
  {
    number: '03',
    title: 'Make it your own',
    description: 'Edit every detail, check your plan, and export the pieces you are ready to share.',
  },
]

const deliverables = [
  'A clear campaign direction',
  'Copy for your chosen channels',
  'Posters with real, editable text',
  'A practical calendar and budget plan',
]

export default function LandingPage() {
  const user = useAuthStore((s) => s.user)
  const reduceMotion = Boolean(useReducedMotion())

  return (
    <AppShell>
      <div className="atelier-grain overflow-hidden">
        <section className="relative mx-auto grid max-w-7xl items-center gap-12 px-5 pb-20 pt-14 sm:px-8 sm:pt-20 lg:grid-cols-[1.02fr_.98fr] lg:gap-16 lg:pb-28 lg:pt-24">
          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: 'easeOut' }}
            className="relative z-10"
          >
            <p className="mb-6 inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--atelier-primary)]">
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {APP_CONFIG.tagline}
            </p>
            <h1 className="max-w-2xl text-[clamp(3.25rem,7vw,6.4rem)] font-medium leading-[.91] tracking-[-.045em]">
              Good work
              <br />
              deserves a
              <br />
              <span className="font-normal italic text-[var(--atelier-primary)]">good story.</span>
            </h1>
            <p className="mt-7 max-w-xl text-base leading-8 text-[var(--atelier-muted)] sm:text-lg">
              Atelier helps independent brands turn a product brief into a thoughtful campaign —
              from the first idea to polished, ready-to-share creative.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to={user ? '/wizard' : '/auth'}>
                <Button size="lg">
                  Create a campaign <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex min-h-11 items-center gap-2 rounded-full px-4 text-sm font-medium text-[var(--atelier-text)] transition-colors hover:text-[var(--atelier-primary)]"
              >
                See how it works <ArrowDown className="h-4 w-4" />
              </a>
            </div>
            <p className="mt-5 text-xs text-[var(--atelier-muted)]">
              You stay in control: review, edit, and export before anything is shared.
            </p>
          </motion.div>

          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: reduceMotion ? 0 : 0.12, ease: 'easeOut' }}
            className="relative mx-auto w-full max-w-[570px]"
            aria-label="Preview of a campaign created in Atelier"
            role="img"
          >
            <div className="absolute -right-10 -top-10 h-56 w-56 rounded-full bg-[var(--atelier-gold)]/10 blur-3xl" />
            <div className="relative rounded-[1.75rem] border border-[var(--atelier-border)] bg-[var(--atelier-surface)] p-3 shadow-[var(--atelier-shadow)] sm:p-5">
              <div className="flex items-center justify-between border-b border-[var(--atelier-border)] px-2 pb-4">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[var(--atelier-muted)]">
                    A campaign, considered
                  </p>
                  <p className="mt-1 font-editorial text-xl">A connected creative direction</p>
                </div>
                <span className="rounded-full border border-[var(--atelier-border)] px-3 py-1 text-[10px] uppercase tracking-wider text-[var(--atelier-muted)]">
                  Preview
                </span>
              </div>

              <div className="grid gap-3 pt-3 sm:grid-cols-[1.12fr_.88fr]">
                <div className="relative flex min-h-[290px] flex-col justify-between overflow-hidden rounded-2xl bg-[#e8dfcf] p-6 text-[#29251f] sm:min-h-[340px] sm:p-8">
                  <div className="absolute -right-14 top-12 h-48 w-48 rounded-full border border-[#8d6040]/25 sm:h-56 sm:w-56" />
                  <div className="absolute -right-5 top-24 h-36 w-36 rounded-full bg-[#a96f4e]/20 sm:h-44 sm:w-44" />
                  <div className="relative z-10 flex items-center justify-between text-[9px] font-semibold uppercase tracking-[0.2em]">
                    <span>Studio / No. 01</span>
                    <span>Daily Rituals</span>
                  </div>
                  <div className="relative z-10 max-w-[250px]">
                    <p className="text-[10px] uppercase tracking-[0.22em] text-[#655b4d]">
                      A sample creative direction
                    </p>
                    <p className="mt-3 font-editorial text-5xl leading-[.93] tracking-tight sm:text-6xl">
                      Make room
                      <br />
                      for slow.
                    </p>
                    <p className="mt-4 max-w-[210px] text-xs leading-5 text-[#655b4d]">
                      One thoughtful idea, carried through every touchpoint.
                    </p>
                  </div>
                  <span className="relative z-10 inline-flex w-fit items-center gap-2 rounded-full border border-[#29251f]/25 px-4 py-2 text-[9px] font-semibold uppercase tracking-[0.17em]">
                    Explore the collection <ArrowUpRight className="h-3 w-3" />
                  </span>
                </div>

                <div className="flex flex-col gap-3">
                  <div className="flex-1 rounded-2xl border border-[var(--atelier-border)] p-5">
                    <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[var(--atelier-muted)]">
                      Campaign includes
                    </p>
                    <ul className="mt-4 space-y-3">
                      {deliverables.map((item) => (
                        <li key={item} className="flex gap-2 text-xs leading-5">
                          <Check
                            className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--atelier-primary)]"
                            aria-hidden="true"
                          />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="rounded-2xl bg-[var(--atelier-bg)] p-5">
                    <p className="font-editorial text-2xl italic">One brief. A world of ways to tell it.</p>
                    <div className="mt-4 flex gap-2" aria-hidden="true">
                      {['#7B2D26', '#B08D57', '#D8C8A8', '#29251F'].map((color) => (
                        <span
                          key={color}
                          className="h-5 w-5 rounded-full border border-black/10"
                          style={{ backgroundColor: color }}
                        />
                      ))}
                    </div>
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 px-2 pt-4 text-[10px] uppercase tracking-[0.15em] text-[var(--atelier-muted)]">
                <span>Strategy · Copy · Visuals · Planning</span>
                <span>Made to be edited by you</span>
              </div>
            </div>
          </motion.div>
        </section>

        <section className="border-y border-[var(--atelier-border)] bg-[var(--atelier-surface)]/70">
          <div className="mx-auto grid max-w-7xl gap-6 px-5 py-9 sm:px-8 md:grid-cols-[1fr_auto] md:items-center">
            <p className="max-w-3xl font-editorial text-2xl leading-snug sm:text-3xl">
              A campaign studio for the people building something with care.
            </p>
            <p className="max-w-sm text-sm leading-6 text-[var(--atelier-muted)]">
              Clear thinking, cohesive creative, and practical tools — without handing over the
              final say.
            </p>
          </div>
        </section>

        <section id="how-it-works" className="mx-auto max-w-7xl scroll-mt-28 px-5 py-20 sm:px-8 lg:py-28">
          <div className="grid gap-10 lg:grid-cols-[.8fr_1.2fr] lg:gap-20">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--atelier-primary)]">
                From brief to brand-ready
              </p>
              <h2 className="mt-4 max-w-md text-4xl font-medium leading-tight sm:text-5xl">
                A little more clarity at every step.
              </h2>
              <p className="mt-5 max-w-md text-sm leading-7 text-[var(--atelier-muted)]">
                Bring the essentials together in one workspace. Start with a product and an
                intention; leave with a campaign you can shape, plan, and share on your terms.
              </p>
              <Link
                to={user ? '/wizard' : '/auth'}
                className="mt-7 inline-flex items-center gap-2 text-sm font-semibold text-[var(--atelier-primary)] hover:underline"
              >
                Start with your brief <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            <div className="divide-y divide-[var(--atelier-border)] border-y border-[var(--atelier-border)]">
              {steps.map((step) => (
                <div key={step.number} className="grid gap-3 py-6 sm:grid-cols-[4rem_1fr] sm:gap-5 sm:py-7">
                  <span className="font-editorial text-2xl italic text-[var(--atelier-gold)]">
                    {step.number}
                  </span>
                  <div>
                    <h3 className="text-2xl font-medium">{step.title}</h3>
                    <p className="mt-2 max-w-xl text-sm leading-6 text-[var(--atelier-muted)]">
                      {step.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-5 pb-20 sm:px-8 lg:pb-28">
          <div className="flex flex-col gap-6 rounded-[1.75rem] bg-[var(--atelier-primary)] px-6 py-9 text-[var(--atelier-primary-ink)] sm:flex-row sm:items-center sm:justify-between sm:px-10 sm:py-12">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] opacity-75">
                Your next idea starts here
              </p>
              <h2 className="mt-3 max-w-xl font-editorial text-3xl leading-tight sm:text-4xl">
                Give your good work the story it deserves.
              </h2>
            </div>
            <Link to={user ? '/wizard' : '/auth'} className="shrink-0">
              <Button size="lg" variant="secondary">
                Make your first campaign <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </section>
      </div>
    </AppShell>
  )
}
