import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Download } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, Skeleton } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useAuthStore } from '@/app/store'

interface ReportCampaign {
  id: string
  title: string
  outputs: {
    report_summary?: { executive_summary: string; kpis: string[]; risks_and_mitigations: string[] }
  }
}

export default function ReportPage() {
  const { id } = useParams()
  const token = useAuthStore((s) => s.token)
  const { data: campaign, isLoading } = useQuery({
    queryKey: ['campaign', id],
    queryFn: () => apiFetch<ReportCampaign>(`/campaigns/${id}`),
    enabled: Boolean(id),
  })

  const downloadFile = async (path: string, filename: string) => {
    const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
    const res = await fetch(`${base}${path}`, { headers: { Authorization: `Bearer ${token}` } })
    if (!res.ok) return
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
        <Link to={`/studio/${id}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="h-4 w-4" /> Back to Studio
          </Button>
        </Link>

        {isLoading && <Skeleton className="h-48" />}

        {campaign && (
          <Card elevated className="p-8 space-y-5">
            <h1 className="text-3xl font-bold">{campaign.title} — Report</h1>
            <p className="text-sm text-[var(--atelier-muted)]">
              {campaign.outputs.report_summary?.executive_summary || 'Generate the campaign in Studio first.'}
            </p>
            <div className="flex flex-wrap gap-3">
              <Button onClick={() => downloadFile(`/export/campaigns/${id}/report.pdf`, `atelier-report-${id}.pdf`)}>
                <Download className="h-4 w-4" /> Export PDF (₹)
              </Button>
              <Button variant="secondary" onClick={() => downloadFile(`/export/campaigns/${id}/bundle.zip`, `atelier-bundle-${id}.zip`)}>
                <Download className="h-4 w-4" /> Export Asset ZIP
              </Button>
            </div>
          </Card>
        )}
      </div>
    </AppShell>
  )
}
