import React from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Sparkles, ArrowRight, Zap, Shield, BarChart3, Layers } from 'lucide-react'
import { Button, Card } from '@/components/ui'

export default function LandingHUD() {
  const navigate = useNavigate()

  return (
    <div className="relative z-10 min-h-screen flex flex-col justify-between p-6 md:p-12 pointer-events-none">
      {/* Navigation Header */}
      <motion.header
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.6 }}
        className="max-w-7xl mx-auto w-full flex justify-between items-center backdrop-blur-md bg-white/10 border border-white/20 rounded-full px-6 py-3 pointer-events-auto shadow-lg"
      >
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-orange-500 flex items-center justify-center text-white font-bold">
            ⚡
          </div>
          <span className="text-xl font-bold bg-gradient-to-r from-blue-400 to-orange-400 bg-clip-text text-transparent">
            NexusAI
          </span>
        </div>

        <nav className="hidden md:flex gap-6 text-sm font-medium text-gray-200">
          <a href="#features" className="hover:text-blue-400 transition">Features</a>
          <a href="#workflow" className="hover:text-blue-400 transition">Workflow</a>
          <a href="#analytics" className="hover:text-blue-400 transition">Analytics</a>
        </nav>

        <Button
          onClick={() => navigate('/')}
          className="bg-blue-600 hover:bg-blue-500 text-white rounded-full px-6 shadow-md transition transform hover:scale-105"
        >
          Launch App
        </Button>
      </motion.header>

      {/* Hero Content */}
      <main className="max-w-5xl mx-auto text-center my-auto py-12">
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ duration: 0.8, delay: 0.2 }}
        >
          <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold bg-blue-500/10 border border-blue-400/30 text-blue-300 mb-6 backdrop-blur-md">
            <Sparkles className="w-3.5 h-3.5" /> Next-Gen Autonomous AI Ad Engine
          </span>

          <h1 className="text-4xl md:text-7xl font-extrabold tracking-tight text-white mb-6 leading-tight">
            Transform Products into <br />
            <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-orange-400 bg-clip-text text-transparent">
              Full-Funnel Ad Campaigns
            </span>
          </h1>

          <p className="text-lg md:text-xl text-gray-300 max-w-2xl mx-auto mb-10">
            Generate high-converting slogans, AIDA descriptions, social captions, multi-platform videos, and instant ROI budget allocations in seconds using Generative AI.
          </p>

          <div className="flex flex-col sm:flex-row justify-center gap-4 pointer-events-auto">
            <Button
              onClick={() => navigate('/')}
              className="bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-semibold text-lg px-8 py-4 rounded-full shadow-xl transition transform hover:scale-105 flex items-center justify-center gap-2"
            >
              Start Generating <ArrowRight className="w-5 h-5" />
            </Button>
            <Button
              variant="outline"
              onClick={() => navigate('/campaigns')}
              className="bg-white/10 border-white/20 text-white hover:bg-white/20 text-lg px-8 py-4 rounded-full backdrop-blur-md transition"
            >
              View Campaigns
            </Button>
          </div>
        </motion.div>

        {/* Feature Grid Preview */}
        <motion.div
          initial={{ y: 40, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 0.8, delay: 0.4 }}
          className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-20 pointer-events-auto"
        >
          <div className="backdrop-blur-md bg-white/5 border border-white/10 rounded-2xl p-6 text-left shadow-xl hover:border-blue-400/50 transition">
            <Zap className="w-8 h-8 text-blue-400 mb-4" />
            <h3 className="text-lg font-semibold text-white mb-2">Instant Prompt Chaining</h3>
            <p className="text-sm text-gray-400">Generate 10+ slogan variations, AIDA copy, and platform-specific social captions instantly.</p>
          </div>

          <div className="backdrop-blur-md bg-white/5 border border-white/10 rounded-2xl p-6 text-left shadow-xl hover:border-indigo-400/50 transition">
            <BarChart3 className="w-8 h-8 text-indigo-400 mb-4" />
            <h3 className="text-lg font-semibold text-white mb-2">Smart Budget Allocator</h3>
            <p className="text-sm text-gray-400">AI-powered channel recommender optimizing ad spend across TikTok, LinkedIn, Meta, and Google.</p>
          </div>

          <div className="backdrop-blur-md bg-white/5 border border-white/10 rounded-2xl p-6 text-left shadow-xl hover:border-orange-400/50 transition">
            <Layers className="w-8 h-8 text-orange-400 mb-4" />
            <h3 className="text-lg font-semibold text-white mb-2">Full Campaign Reports</h3>
            <p className="text-sm text-gray-400">Export comprehensive 30-day content calendars, video scripts, and executive summaries.</p>
          </div>
        </motion.div>
      </main>

      {/* Footer */}
      <footer className="text-center text-xs text-gray-400 pt-6">
        © {new Date().getFullYear()} NexusAI Ad Campaign Generator. Powered by React, Vite, Tailwind & Three.js.
      </footer>
    </div>
  )
}
