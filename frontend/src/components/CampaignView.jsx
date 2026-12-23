import React, { useState, useEffect } from 'react'
import { useParams, useNavigate, Link, useSearchParams } from 'react-router-dom'
import { Card, Table, TableRow, TableCell, TableHead, Button, Spinner, Alert } from '@/components/ui'

export default function CampaignView() {
  const { id: campaignId } = useParams()
  const [navigate] = useNavigate()
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filterObjective, setFilterObjective] = useState('all')
  const [filterStatus, setFilterStatus] = useState('all')

  useEffect(() => {
    if (campaignId) {
      // Get single campaign
      fetch(`/api/campaigns/${campaignId}`)
        .then(res => res.json())
        .then(data => {
          setLoading(false)
          if (data.id) {
            setCampaigns([data])
          }
        })
        .catch(err => {
          setError('Failed to load campaign')
          setLoading(false)
        })
    } else {
      // List all campaigns
      fetch('/api/campaigns')
        .then(res => res.json())
        .then(data => {
          setCampaigns(data.campaigns || [])
          setLoading(false)
        })
        .catch(err => {
          setError('Failed to load campaigns')
          setLoading(false)
        })
    }
  }, [campaignId])

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this campaign?')) return
    setLoading(true)
    try {
      await fetch(`/api/campaigns/${id}`, { method: 'DELETE' })
      setCampaigns(campaigns.filter(c => c.id !== id))
    } catch (err) {
      setError('Failed to delete campaign')
    } finally {
      setLoading(false)
    }
  }

  const objectives = ['all', 'awareness', 'leads', 'sales', 'engagement']
  const statuses = ['all', 'draft', 'active', 'completed']

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto">
        <header className="px-4 py-3 border-b border-gray-200 bg-white sticky top-0 z-10">
          <h1 className="text-xl font-bold text-gray-900">
            {campaignId ? 'Campaign Details' : 'All Campaigns'}
            <span className="text-sm text-gray-500 ml-2">#{campaignId ? campaignId.substring(0, 8) : ''}</span>
          </h1>
        </header>

        {error && (
          <Alert variant="destructive">{error}</Alert>
        )}

        {!campaignId && (
          <div className="card mx-auto mb-6 p-4 rounded-lg shadow-sm">
            <Button
              variant="outline"
              onClick={() => navigate('/')}
              className="mb-2"
            >
              Create New Campaign
            </Button>
            <select
              onChange={(e) => setFilterObjective(e.target.value)}
              className="ml-2 rounded border px-3 py-2 text-sm"
            >
              {objectives.map(opt => (
                <option key={opt} value={opt}>
                  {opt === 'awareness' ? 'Awareness' : opt === 'leads' ? 'Leads' : opt === 'sales' ? 'Sales' : 'Engagement'}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Campaigns Table or Empty State */}
        {campaigns.length === 0 && !campaignId ? (
          <div className="min-h-[400px] flex flex-col items-center justify-center py-12">
            <div className="text-gray-400 text-3xl mb-4">📊</div>
            <h3 className="text-xl font-medium text-gray-500 no-select">No campaigns found</h3>
            <p className="text-gray-400 mt-2 no-select">
              Create your first campaign using the dashboard or from the campaign creation flow.
            </p>
          </div>
        ) : null}

        {/* Campaigns List */}
        <div className="overflow-x-auto rounded-lg shadow-sm">
          <table className="w-full rounded-lg border-border">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Campaign ID
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Product
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Audience
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Objective
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Budget
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Tone
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {campaigns.map((campaign) => (
                <tr key={campaign.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="font-medium text-gray-900">
                    {campaign.campaign_id || campaign.id.substring(0, 8)}
                  </td>
                  <td className="text-gray-600">
                    {campaign.product_name || 'No product'}
                  </td>
                  <td className="text-gray-600">
                    {campaign.age_range || 'No audience'}
                  </td>
                  <td>
                    <span className="px-2 py-0.5 text-xs rounded capitalize">
                      {campaign.objective || '—'}
                    </span>
                  </td>
                  <td className="text-gray-600">
                    ${campaign.budget || 0}
                  </td>
                  <td className="text-gray-600">
                    <span className="px-2 py-0.5 text-xs rounded bg-gray-100">
                      {campaign.tone || '—'}
                    </span>
                  </td>
                  <td className="text-gray-500">
                    <span className="px-2 py-0.5 text-xs rounded">
                      {campaign.status || 'draft'}
                    </span>
                  </td>
                  <td className="text-right">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => navigate(`/campaigns/view/${campaign.id}`)}
                    >
                      View
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}