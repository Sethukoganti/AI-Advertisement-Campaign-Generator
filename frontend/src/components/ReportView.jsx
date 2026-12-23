import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Card, Button, Spinner, Alert, Input } from '@/components/ui'
import { SaveIcon, FileTextIcon, GridIcon, CalendarIcon, BarChart3Icon } from 'lucide-react'

export default function ReportView() {
  const { id } = useParams()
  const [navigate] = useNavigate()
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [downloadProgress, setDownloadProgress] = useState(0)

  useEffect(() => {
    if (id) {
      fetch(`/api/campaigns/${id}`)
        .then(res => res.json())
        .then(data => {
          setReport(data)
          setLoading(false)
        })
        .catch(err => {
          setError('Failed to load campaign report')
          setLoading(false)
        })
    }
  }, [id])

  const handleDownload = () => {
    if (!report) return

    setDownloadProgress(0)
    // Simulate download progress
    const interval = setInterval(() => {
      setDownloadProgress(prev => {
        if (prev >= 90) {
          clearInterval(interval)
          // Actually trigger download
          const content = JSON.stringify(report, null, 2)
          const blob = new Blob([content], { type: 'application/json' })
          const url = URL.createObjectURL(blob)
          const a = document.createElement('a')
          a.href = url
          a.download = `campaign_report_${report.report_id || 'campaign'}.json`
          a.click()
          URL.revokeObjectURL(url)
          setDownloadProgress(100)
          return 100
        }
        return prev + 1
      })
    }, 30)
  }

  if (!report && !loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Alert variant="destructive">Campaign not found</Alert>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 p-4 md:p-8">
      <div className="max-w-7xl mx-auto">
        {error && (
          <Alert variant="destructive">{error}</Alert>
        )}

        {report && (
          <div className="space-y-6">
            {/* Report Header */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pb-4 border-b border-gray-200">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">
                  Campaign Report
                </h2>
                <p className="text-sm text-gray-500">
                  Report ID: {report.report_id || 'N/A'}
                </p>
              </div>
              <Button
                variant="outline"
                onClick={handleDownload}
                disabled={loading}
                className="w-32"
              >
                <span className={loading ? "animate-spin" : ""}>
                  <SaveIcon className="mr-2 h-4 w-4" /> Download Report
                </span>
              </Button>
            </div>

            {/* Report Sections */}
            {report.report_data && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Product & Audience Summary */}
                <Card className="p-6">
                  <h3 className="text-base font-medium text-gray-500 mb-4">Product Overview</h3>
                  <p className="text-gray-600 line-clamp-3">
                    {report.report_data.product_summary || 'No product summary available'}
                  </p>
                </Card>

                {/* Audience Summary */}
                <Card className="p-6">
                  <h3 className="text-base font-medium text-gray-500 mb-4">Target Audience</h3>
                  <p className="text-gray-600 line-clamp-2">
                    {report.report_data.audience_summary || 'No audience summary available'}
                  </p>
                </Card>

                {/* Channel Strategy */}
                <Card className="p-6">
                  <h3 className="text-base font-medium text-gray-500 mb-4">Channel Strategy</h3>
                  {report.channel_strategy && report.channel_strategy.length > 0 ? (
                    <ul className="space-y-3 text-sm">
                      {report.channel_strategy.map((channel, idx) => (
                        <li key={idx} className="px-3 py-2 rounded-lg bg-gray-50">
                          <strong className="font-medium">{channel.channel}</strong>:
                          <span className="text-gray-500 ml-2">
                            {channel.allocation_percentage}% allocation,
                            ~{channel.estimated_reach.toLocaleString()} reach
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-gray-500 text-sm">No channel data available</p>
                  )}
                </Card>

                {/* Budget Allocation */}
                <Card className="p-6">
                  <h3 className="text-base font-medium text-gray-500 mb-4">Budget Allocation</h3>
                  {report.budget_allocation && Object.keys(report.budget_allocation).length > 0 ? (
                    <ul className="space-y-2 text-sm">
                      {Object.entries(report.budget_allocation).map(([channel, pct], idx) => (
                        <li key={idx} className="flex justify-between items-center">
                          <span className="font-medium">{channel}</span>
                          <span className="text-gray-500">
                            {pct}%
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-gray-500 text-sm">No budget data available</p>
                  )}
                </Card>
              </div>
            )}

            {/* Content Calendar Preview */}
            <Card className="p-6">
              <h3 className="text-base font-medium text-gray-500 mb-4">Content Calendar (Preview)</h3>
              {report.content_calendar && report.content_calendar.length > 0 ? (
                <div className="overflow-x-auto rounded-md">
                  <table className="min-w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-200">
                        <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Date</th>
                        <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Platform</th>
                        <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Content Type</th>
                        <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Time</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.content_calendar.slice(0, 7).map((item, idx) => (
                        <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                          <td className="p-2 font-medium text-gray-900">{item.date}</td>
                          <td className="p-2 text-gray-500">{item.platform}</td>
                          <td className="p-2 text-gray-500">{item.content_type}</td>
                          <td className="p-2 text-gray-500">{item.optimal_time}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-gray-500 text-sm">No calendar data available</p>
              )}
            </Card>

            {/* Implementation Checklist */}
            <Card className="p-6">
              <h3 className="text-base font-medium text-gray-500 mb-4">Implementation Checklist</h3>
              {report.implementation_checklist && report.implementation_checklist.length > 0 ? (
                <ul className="space-y-2 text-sm">
                  {report.implementation_checklist.map((item, idx) => (
                    <li key={idx} className="flex items-start">
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className="h-4 w-4 flex-shrink-0 text-gray-400 mt-0.5"
                        viewBox="0 0 24 24"
                        fill="currentColor"
                      >
                        <path d="M9 5h.5a2 2 0 012 2v3a2 2 0 01-2 h2a2 2 0 010 4h-2a2 2 0 01-2-2v-3a2 2 0 012-2H9z" />
                        <path d="M17 17H7v-2a2 2 0 00-2-2H5v2a2 2 0 002 2h6v-2a2 2 0 00-2-2h2z" />
                        <path d="M2 4h5v5H7V4H2zm12 8h2v2h-2v-2zm0 4h2v2h-2v-2z" />
                      </svg>
                      <span className="ml-3 flex-1">{item}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-gray-500 text-sm">No checklist items</p>
              )}
            </Card>
          </div>
        )}

        {/* No report state */}
        {!report && loading && (
          <div className="min-h-[400px] flex flex-col items-center justify-center py-12">
            <div className="text-gray-400 text-3xl mb-4">📊</div>
            <p className="text-gray-500">Loading campaign report...</p>
          </div>
        )}

        {!report && !loading && (
          <div className="min-h-[400px] flex flex-col items-center justify-center py-12">
            <div className="text-gray-400 text-3xl mb-4">📊</div>
            <p className="text-gray-500">No report available. View a campaign first.</p>
            <Button onClick={() => navigate('/')} className="mt-4">
              Back to Campaigns
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}