import { useEffect, useState } from 'react'
import { useAuthStore } from '@/app/store'

export interface JobStep {
  name: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress_pct: number
  error_message?: string | null
}

export interface JobState {
  id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  current_step?: string | null
  steps: JobStep[]
}

export function useJobStream(jobId: string | null, onComplete: () => void) {
  const token = useAuthStore((s) => s.token)
  const [job, setJob] = useState<JobState | null>(null)

  useEffect(() => {
    if (!jobId || !token) return
    const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
    const es = new EventSource(`${base}/generate/jobs/${jobId}/events?token=${encodeURIComponent(token)}`)

    const refresh = async () => {
      try {
        const res = await fetch(`${base}/generate/jobs/${jobId}`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        if (res.ok) {
          const data = (await res.json()) as JobState
          setJob(data)
          if (data.status === 'completed') {
            es.close()
            onComplete()
          }
          if (data.status === 'failed') {
            es.close()
          }
        }
      } catch {
        // ignore transient poll error
      }
    }

    es.addEventListener('snapshot', (e) => {
      try {
        setJob(JSON.parse((e as MessageEvent).data))
      } catch {
        // ignore
      }
    })
    es.addEventListener('step_started', refresh)
    es.addEventListener('step_completed', refresh)
    es.addEventListener('step_failed', refresh)
    es.addEventListener('job_completed', () => {
      refresh()
      es.close()
      onComplete()
    })

    return () => es.close()
  }, [jobId, token, onComplete])

  return job
}
