import React from 'react'
import Hero3DCanvas from './Hero3DCanvas'
import LandingHUD from './LandingHUD'

export default function NexusLanding() {
  return (
    <div className="relative w-full min-h-screen bg-slate-950 overflow-hidden">
      <Hero3DCanvas />
      <LandingHUD />
    </div>
  )
}
