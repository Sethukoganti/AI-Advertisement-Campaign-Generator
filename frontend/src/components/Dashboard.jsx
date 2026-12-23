import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Input, Button, Alert } from '@/components/ui'

export default function Dashboard() {
  const [productName, setProductName] = useState('')
  const [productDesc, setProductDesc] = useState('')
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!productName.trim() || !productDesc.trim()) {
      setError('Please enter product name and description')
      return
    }

    setLoading(true)
    setError('')

    try {
      const res = await fetch('/api/products', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: productName,
          description: productDesc,
          category: 'E-commerce',
          usp: ['Quality', 'Innovation']
        })
      })
      const data = await res.json()
      if (res.ok) {
        navigate('/campaigns/wizard/' + data.id)
      } else {
        setError(data.detail || 'Failed to create product')
      }
    } catch (err) {
      setError('Connection error - is the backend running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-4 md:p-8">
      <div className="max-w-3xl mx-auto">
        <div className="flex justify-between items-center mb-6">
          <h1 className="text-3xl md:text-4xl font-bold text-gray-900">
            AI Ad Campaign Generator
          </h1>
          <Button variant="outline" onClick={() => navigate('/campaigns')}>
            View All Campaigns
          </Button>
        </div>

        {error && (
          <div className="mb-4">
            <Alert variant="destructive">{error}</Alert>
          </div>
        )}

        <Card className="p-6 md:p-8 shadow-md">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Start a New Campaign
          </h2>

          <form onSubmit={handleCreate} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Product Name
              </label>
              <Input
                value={productName}
                onValueChange={setProductName}
                placeholder="e.g., EcoClean - Eco-friendly cleaning solution"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Product Description
              </label>
              <Input
                value={productDesc}
                onValueChange={setProductDesc}
                placeholder="What does your product do? Describe key features and benefits."
                required
              />
            </div>

            <Button
              type="submit"
              disabled={loading || !(productName.trim() && productDesc.trim())}
              className="w-full mt-2"
            >
              {loading ? 'Creating Product...' : 'Continue to Campaign Wizard 🚀'}
            </Button>
          </form>
        </Card>

        <div className="mt-8 pt-8 border-t border-gray-200">
          <h3 className="text-base font-medium text-gray-500 mb-3">Quick Stats</h3>
          <div className="grid grid-cols-2 gap-4">
            <Card className="p-4">
              <p className="text-sm text-gray-500">Platform Status</p>
              <p className="text-lg font-bold text-green-600">Active & Connected</p>
            </Card>
            <Card className="p-4">
              <p className="text-sm text-gray-500">AI Engine</p>
              <p className="text-lg font-bold text-blue-600">Ready</p>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
