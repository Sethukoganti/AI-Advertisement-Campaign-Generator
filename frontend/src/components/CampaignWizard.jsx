import React, { useState, useEffect } from 'react'
import { Link, useParams, useNavigate } from 'react-router-dom'
import { Card, Input, Select, SelectButton, Button, Spinner, ProgressTag, Alert } from '@/components/ui'

export default function CampaignWizard() {
  const { id: productId } = useParams()
  const [navigate] = useNavigate()
  const [step, setStep] = useState(1)
  const [form, setForm] = useState({
    audience_age: '25-34',
    audience_interests: [],
    audience_category: 'B2C',
    objective: 'awareness',
    budget: 5000,
    tone: 'professional'
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Load product data if productId provided
  useEffect(() => {
    if (productId) {
      fetch(`/api/products/${productId}`)
        .then(res => res.json())
        .then(product => {
          if (product.name) {
            setForm(prev => ({ ...prev, product_name: product.name }))
          }
        })
        .catch(err => console.error('Failed to load product:', err))
    }
  }, [productId])

  const steps = [
    { label: 'Product', title: 'Product Details' },
    { label: 'Audience', title: 'Target Audience' },
    { label: 'Objective', title: 'Campaign Objective' },
    { label: 'Budget', title: 'Budget & Tone' },
    { label: 'Generate', title: 'Generate Campaign' }
  ]

  const nextStep = () => {
    if (step < steps.length) setStep(step + 1)
  }

  const prevStep = () => {
    if (step > 1) setStep(step - 1)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')

    try {
      // Save audience preferences
      const res = await fetch('/api/audiences', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          age_range: form.audience_age,
          interests: form.audience_interests,
          customer_category: form.audience_category,
          pain_points: [] // Will be populated later
        })
      })
      const audienceData = await res.json()

      if (!res.ok) throw new Error(audienceData.detail || 'Failed to save audience')

      // Create campaign
      const campaignRes = await fetch('/api/campaigns', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          product_id: productId || '',
          audience_id: audienceData.id,
          objective: form.objective,
          budget: form.budget,
          tone: form.tone,
          status: 'draft'
        })
      })
      const campaignData = await campaignRes.json()

      if (!campaignRes.ok) throw new Error(campaignData.detail || 'Failed to create campaign')

      navigate('/campaigns/view/' + campaignData.id)
    } catch (err) {
      setError(err.message || 'An error occurred. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="border-b border-gray-200 px-4 py-3 bg-white sticky top-0 z-10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row justify-between items-center">
          <div className="flex items-center gap-2">
            <span className="text-lg font-semibold text-gray-900">AI Ad Campaign Generator</span>
          </div>

          <ol className="flex gap-2 rounded-md px-2 text-sm">
            {steps.map((step, idx) => (
              <li key={idx}>
                <ProgressTag
                  className="h-2 w-2 rounded-full bg-gray-300/50 data-[state=active]:bg-primary data-[state=complete]:bg-primary"
                  small
                />
                {step.label}
              </li>
            ))}
          </ol>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto p-4 md:p-8">
        {step <= steps.length && (
          <div className="space-y-6">
            {/* Step Header */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
              <h2 className="text-xl font-bold text-gray-900">
                {steps[step - 1].title}
              </h2>
              <span className="text-sm text-gray-500 step-{step}">
                Step {step} of {steps.length}
              </span>
            </div>

            {/* Step Content */}
            {step === 1 && (
              <Card className="p-6">
                <h3 className="text-base font-medium text-gray-500 mb-3">Product Information</h3>

                {productId && (
                  <p className="text-sm text-gray-600 mb-4">
                    Using product: {productId}
                  </p>
                )}

                <form onSubmit={(e) => e.preventDefault()}>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <Input
                      placeholder="Product name"
                      defaultValue="EcoClean"
                      disabled={!!productId}
                    />
                    <Input
                      placeholder="Category"
                      defaultValue="E-commerce"
                      disabled={!!productId}
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Description
                    </label>
                    <Input
                      placeholder="What does your product do?"
                      rows={3}
                      className="w-full"
                    />
                  </div>

                  <Button type="submit" className="mt-4 w-full">
                    Continue to Audience
                  </Button>
                </form>
              </Card>
            )}

            {step === 2 && (
              <Card className="p-6">
                <h3 className="text-base font-medium text-gray-500 mb-3">Target Audience</h3>

                <form onSubmit={(e) => e.preventDefault()}>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <Select value={form.audience_age} onValueChange={(val) => setForm({ ...form, audience_age: val })}>
                      <SelectItem value="18-24">18-24</SelectItem>
                      <SelectItem value="25-34">25-34</SelectItem>
                      <SelectItem value="35-44">35-44</SelectItem>
                      <SelectItem value="45-54">45-54</SelectItem>
                      <SelectItem value="55-65">55-65</SelectItem>
                      <SelectItem value="65+">65+</SelectItem>
                    </Select>

                    <Select value={form.audience_category} onValueChange={(val) => setForm({ ...form, audience_category: val })}>
                      <SelectItem value="B2C">B2C</SelectItem>
                      <SelectItem value="B2B">B2B</SelectItem>
                      <SelectItem value="Both">Both</SelectItem>
                    </Select>
                  </div>

                  <div className="mb-4">
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Interests (select all that apply)
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {[...Array(10)].map((_, i) => (
                        <Button
                          key={i}
                          variant="outline"
                          className="px-3 py-1 text-sm"
                          onClick={() => {
                            const newInterests = [
                              ...form.audience_interests,
                              `Interest ${i + 1}`
                            ]
                            setForm(prev => ({ ...prev, audience_interests: newInterests }))
                          }}
                        >
                          Interest {i + 1}
                        </Button>
                      ))}
                    </div>
                  </div>

                  <Button type="submit" className="w-full mb-4">
                    Continue to Objective
                  </Button>
                </form>
              </Card>
            )}

            {step === 3 && (
              <Card className="p-6">
                <h3 className="text-base font-medium text-gray-500 mb-3">Campaign Objective</h3>

                <form onSubmit={(e) => e.preventDefault()}>
                  <Select value={form.objective} onValueChange={(val) => setForm({ ...form, objective: val })}>
                    <SelectItem value="awareness">Awareness</SelectItem>
                    <SelectItem value="leads">Leads</SelectItem>
                    <SelectItem value="sales">Sales</SelectItem>
                    <SelectItem value="engagement">Engagement</SelectItem>
                  </Select>

                  <Button type="submit" className="mt-4 w-full">
                    Continue to Budget
                  </Button>
                </form>
              </Card>
            )}

            {step === 4 && (
              <Card className="p-6">
                <h3 className="text-base font-medium text-gray-500 mb-3">Budget & Tone</h3>

                <form onSubmit={(e) => e.preventDefault()}>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <Input
                      type="number"
                      min="0"
                      max="1000000"
                      step="100"
                      value={form.budget}
                      onValueChange={(e) => setForm({ ...form, budget: Number(e.target.value) })}
                      placeholder="Budget in $"
                      className="w-full"
                    />
                    <Select value={form.tone} onValueChange={(val) => setForm({ ...form, tone: val })}>
                      <SelectItem value="professional">Professional</SelectItem>
                      <SelectItem value="emotional">Emotional</SelectItem>
                      <SelectItem value="humorous">Humorous</SelectItem>
                      <SelectItem value="persuasive">Persuasive</SelectItem>
                    </Select>
                  </div>

                  <div className="pt-4 border-t border-gray-200">
                    <p className="text-sm text-gray-500">
                      Budget: <strong>${form.budget.toLocaleString()}</strong>
                    </p>
                    <p className="text-sm text-gray-500">
                      Tone: <strong>{form.tone.charAt(0).toUpperCase() + form.tone.slice(1)}</strong>
                    </p>
                  </div>

                  <Button type="submit" className="w-full mt-4">
                    Generate Campaign
                  </Button>
                </form>
              </Card>
            )}

            {step === 5 && (
              <Card className="p-6">
                <h3 className="text-base font-medium text-gray-500 mb-3">Campaign Summary</h3>

                <div className="grid grid-cols-2 gap-4 mb-6">
                  <div className="p-4 bg-blue-50 rounded-lg">
                    <p className="text-sm text-gray-500">Budget</p>
                    <p className="text-2xl font-bold text-blue-600">${form.budget.toLocaleString()}</p>
                  </div>
                  <div className="p-4 bg-green-50 rounded-lg">
                    <p className="text-sm text-gray-500">Tone</p>
                    <p className="text-2xl font-bold text-green-600">{form.tone.charAt(0).toUpperCase() + form.tone.slice(1)}</p>
                  </div>
                </div>

                <p className="text-sm text-gray-600 mb-4">
                  Product: {productId ? 'Loading...' : 'Not specified'}
                </p>

                <Button
                  onClick={handleSave}
                  disabled={loading}
                  className="w-full mb-4"
                >
                  {loading ? 'Generating...' : 'Save & Generate All Content'}
                </Button>

                {error && (
                  <Alert variant="destructive">{error}</Alert>
                )}

                {(loading || form.budget > 0) && (
                  <p className="mt-4 text-sm text-gray-500">
                    Click below to generate all marketing content including slogans, social media captions, email drafts, video scripts, and campaign reports.
                  </p>
                )}
              </Card>
            )}
          </div>
        )}
      </main>
    </div>
  )
}