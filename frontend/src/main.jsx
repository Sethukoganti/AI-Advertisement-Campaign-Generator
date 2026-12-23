import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import './index.css'

import Dashboard from '@/components/Dashboard'
import CampaignWizard from '@/components/CampaignWizard'
import CampaignView from '@/components/CampaignView'
import ReportView from '@/components/ReportView'
import NexusLanding from '@/components/landing/NexusLanding'

ReactDOM.createRoot(getElementByIdOrThrow('root')).render(
  <BrowserRouter>
    <Routes>
      <Route path="/landing" element={<NexusLanding />} />
      <Route path="/" element={<Dashboard />} />
      <Route path="/campaigns" element={<CampaignView />} />
      <Route path="/campaigns/wizard/:id" element={<CampaignWizard />} />
      <Route path="/campaigns/view/:id" element={<CampaignView />} />
      <Route path="/report/:id" element={<ReportView />} />
    </Routes>
  </BrowserRouter>
)

function getElementByIdOrThrow(id) {
  const el = document.getElementById(id)
  if (!el) throw new Error(`Root element #${id} not found`)
  return el
}
