import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card } from '@/components/ui'

export default function ReportPage() {
  const { id } = useParams()
  return (
    <AppShell>
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
        <Link to={`/studio/${id}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="h-4 w-4" />
            Back to Studio
          </Button>
        </Link>
        <Card elevated className="p-8">
          <h1 className="text-3xl font-bold mb-2">Campaign Report</h1>
          <p className="text-sm text-[var(--atelier-muted)]">
            Full PDF and ZIP export for campaign {id} will be enabled in Phase 6.
          </p>
        </Card>
      </div>
    </AppShell>
  )
}
