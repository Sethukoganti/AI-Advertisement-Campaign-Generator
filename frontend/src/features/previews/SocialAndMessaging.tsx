import { useState } from 'react'
import { Copy, ExternalLink } from 'lucide-react'
import { Button, Card } from '@/components/ui'
import { useToastStore } from '@/app/store'

export interface SocialPostItem {
  id: string
  platform: 'Instagram' | 'Facebook' | 'LinkedIn' | 'X'
  caption: string
  hashtags: string[]
  cta: string
}

const CHAR_LIMITS: Record<string, number> = {
  Instagram: 2200,
  Facebook: 63206,
  LinkedIn: 3000,
  X: 280,
}

export function SocialMockups({
  posts,
  brandName,
}: {
  posts: SocialPostItem[]
  brandName: string
}) {
  const pushToast = useToastStore((s) => s.push)

  const copyText = (text: string) => {
    navigator.clipboard.writeText(text)
    pushToast('Copied to clipboard', 'success')
  }

  return (
    <div className="grid gap-5 md:grid-cols-2">
      {posts.map((post) => {
        const full = `${post.caption}\n\n${post.hashtags.join(' ')}\n${post.cta}`
        const limit = CHAR_LIMITS[post.platform] || 2000
        return (
          <Card key={post.id} elevated className="p-5 space-y-3">
            <div className="flex items-center justify-between border-b border-[var(--atelier-border)] pb-2">
              <div>
                <span className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-primary)]">
                  {post.platform}
                </span>
                <p className="text-xs text-[var(--atelier-muted)]">@{brandName.toLowerCase().replace(/\s+/g, '')}</p>
              </div>
              <span className="text-xs text-[var(--atelier-muted)]">
                {full.length} / {limit} chars
              </span>
            </div>
            <p className="text-sm whitespace-pre-wrap">{post.caption}</p>
            <p className="text-xs text-[var(--atelier-primary)]">{post.hashtags.join(' ')}</p>
            <div className="flex items-center justify-between pt-2">
              <span className="text-xs font-medium text-[var(--atelier-muted)]">CTA: {post.cta}</span>
              <Button size="sm" variant="secondary" onClick={() => copyText(full)}>
                <Copy className="h-3.5 w-3.5" />
                Copy
              </Button>
            </div>
          </Card>
        )
      })}
    </div>
  )
}

export function EmailAndWhatsApp({
  email,
  whatsapp,
}: {
  email?: { subject_lines: string[]; preview_text: string; plain_text: string; html_body: string }
  whatsapp?: { id: string; label: string; message: string }[]
}) {
  const [viewMode, setViewMode] = useState<'plain' | 'html'>('plain')
  const pushToast = useToastStore((s) => s.push)

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {email && (
        <Card elevated className="p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-2xl font-semibold">Email Campaign</h3>
            <div className="flex gap-1">
              <Button
                size="sm"
                variant={viewMode === 'plain' ? 'primary' : 'secondary'}
                onClick={() => setViewMode('plain')}
              >
                Plain Text
              </Button>
              <Button
                size="sm"
                variant={viewMode === 'html' ? 'primary' : 'secondary'}
                onClick={() => setViewMode('html')}
              >
                HTML
              </Button>
            </div>
          </div>

          <div className="space-y-1">
            <p className="text-xs uppercase tracking-wider text-[var(--atelier-muted)]">
              Subject Line Options
            </p>
            {email.subject_lines.map((s) => (
              <p key={s} className="text-sm font-medium">
                • {s}
              </p>
            ))}
          </div>

          <div className="rounded-lg border border-[var(--atelier-border)] bg-[var(--atelier-bg)]/60 p-4 text-sm">
            {viewMode === 'plain' ? (
              <pre className="whitespace-pre-wrap font-sans">{email.plain_text}</pre>
            ) : (
              <pre className="whitespace-pre-wrap text-xs">{email.html_body}</pre>
            )}
          </div>

          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              navigator.clipboard.writeText(viewMode === 'plain' ? email.plain_text : email.html_body)
              pushToast('Email draft copied', 'success')
            }}
          >
            <Copy className="h-3.5 w-3.5" />
            Copy Email
          </Button>
        </Card>
      )}

      <Card elevated className="p-6 space-y-4">
        <h3 className="text-2xl font-semibold">WhatsApp Drafts</h3>
        <p className="text-xs text-[var(--atelier-muted)]">
          Click-to-share drafts (no automated bulk sending).
        </p>
        <div className="space-y-3">
          {whatsapp?.map((w) => (
            <div
              key={w.id}
              className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)]/50 p-4 space-y-2"
            >
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-muted)]">
                {w.label}
              </p>
              <p className="text-sm">{w.message}</p>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    navigator.clipboard.writeText(w.message)
                    pushToast('WhatsApp draft copied', 'success')
                  }}
                >
                  <Copy className="h-3.5 w-3.5" />
                  Copy
                </Button>
                <a
                  href={`https://wa.me/?text=${encodeURIComponent(w.message)}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Button size="sm">
                    <ExternalLink className="h-3.5 w-3.5" />
                    Share on WhatsApp
                  </Button>
                </a>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}
