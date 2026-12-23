import { Check } from 'lucide-react'

export interface StepperProps {
  steps: string[]
  currentStep: number
  onStepClick?: (index: number) => void
}

export function Stepper({ steps, currentStep, onStepClick }: StepperProps) {
  return (
    <nav aria-label="Wizard progress" className="flex flex-wrap items-center gap-2">
      {steps.map((label, idx) => {
        const done = idx < currentStep
        const active = idx === currentStep
        return (
          <button
            key={label}
            type="button"
            disabled={!onStepClick || idx > currentStep}
            onClick={() => onStepClick?.(idx)}
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium border transition-colors ${
              active
                ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-[var(--atelier-primary)]'
                : done
                  ? 'bg-[var(--atelier-surface)] text-[var(--atelier-text)] border-[var(--atelier-gold)] cursor-pointer'
                  : 'bg-transparent text-[var(--atelier-muted)] border-[var(--atelier-border)] cursor-default'
            }`}
          >
            <span className="inline-flex h-4 w-4 items-center justify-center rounded-full text-[10px] border border-current">
              {done ? <Check className="h-2.5 w-2.5" /> : idx + 1}
            </span>
            <span>{label}</span>
          </button>
        )
      })}
    </nav>
  )
}
