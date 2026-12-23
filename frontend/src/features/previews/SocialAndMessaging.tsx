import { useState } from 'react'
import { Copy, ExternalLink } from 'lucide-react'
import { Button, Card, Select } from '@/components/ui'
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

const TONE_OPTIONS = [
  { value: 'professional', label: 'Professional' },
  { value: 'emotional', label: 'Emotional' },
  { value: 'humorous', label: 'Humorous' },
  { value: 'persuasive', label: 'Persuasive' },
]

export function SocialMockups({
  posts,
  brandName,
  defaultTone,
  onRegenerate,
}: {
  posts: SocialPostItem[]
  brandName: string
  defaultTone: string
  onRegenerate: (section: string, tone: string) => void
}) {
  const pushToast = useToastStore((s) => s.push)
  const [device, setDevice] = useState<'phone' | 'desktop'>('phone')
  const [tone, setTone] = useState(defaultTone)

  const copyText = (text: string) => {
    navigator.clipboard.writeText(text)
    pushToast('Copied to clipboard', 'success')
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h3 className="text-2xl font-semibold">Social feed previews</h3>
          <p className="text-xs text-[var(--atelier-muted)]">Preview each platform before copying its draft.</p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Select
            label="Preview device"
            value={device}
            onChange={(event) => setDevice(event.target.value as typeof device)}
            options={[
              { value: 'phone', label: 'Phone' },
              { value: 'desktop', label: 'Desktop' },
            ]}
          />
          <Select
            label="Social copy tone"
            value={tone}
            onChange={(event) => setTone(event.target.value)}
            options={TONE_OPTIONS}
          />
          <Button size="sm" variant="secondary" onClick={() => onRegenerate('social_posts', tone)}>
            Regenerate social copy
          </Button>
        </div>
      </div>

      {posts.length === 0 ? (
        <Card className="p-8 text-center text-sm text-[var(--atelier-muted)]">
          No social posts are available yet. Generate the campaign to create platform-specific drafts.
        </Card>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {posts.map((post) => {
            const full = `${post.caption}\n\n${post.hashtags.join(' ')}\n${post.cta}`
            const limit = CHAR_LIMITS[post.platform] || 2000
            return (
              <Card key={post.id} elevated className="p-5 space-y-3">
                <div
                  className={`mx-auto overflow-hidden border border-[var(--atelier-border)] bg-[var(--atelier-bg)] ${
                    device === 'phone'
                      ? 'max-w-[340px] rounded-[2rem] border-[5px] p-3 shadow-lg'
                      : 'max-w-3xl rounded-xl p-4'
                  }`}
                >
                  {device === 'phone' && (
                    <div className="mx-auto mb-3 h-1 w-14 rounded-full bg-[var(--atelier-border)]" />
                  )}
                  <div className="mb-3 flex items-center justify-between border-b border-[var(--atelier-border)] pb-2">
                    <div>
                      <span className="text-xs font-semibold uppercase tracking-wider text-[var(--atelier-primary)]">
                        {post.platform}
                      </span>
                      <p className="text-xs text-[var(--atelier-muted)]">
                        @{brandName.toLowerCase().replace(/\s+/g, '')}
                      </p>
                    </div>
                    <span className="text-xs text-[var(--atelier-muted)]">
                      {full.length} / {limit} chars
                    </span>
                  </div>
                  <p className="text-sm whitespace-pre-wrap">{post.caption}</p>
                  <p className="mt-2 text-xs text-[var(--atelier-primary)]">{post.hashtags.join(' ')}</p>
                  <div className="mt-3 flex items-center justify-between border-t border-[var(--atelier-border)] pt-2">
                    <span className="text-xs font-medium text-[var(--atelier-muted)]">CTA: {post.cta}</span>
                    <Button size="sm" variant="secondary" onClick={() => copyText(full)}>
                      <Copy className="h-3.5 w-3.5" />
                      Copy
                    </Button>
                  </div>
                </div>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}

export function EmailAndWhatsApp({
  email,
  whatsapp,
  defaultTone,
  onRegenerate,
}: {
  email?: { subject_lines: string[]; preview_text: string; plain_text: string; html_body: string }
  whatsapp?: { id: string; label: string; message: string }[]
  defaultTone: string
  onRegenerate: (section: string, tone: string) => void
}) {
  const [viewMode, setViewMode] = useState<'plain' | 'html'>('plain')
  const [emailTone, setEmailTone] = useState(defaultTone)
  const [whatsappTone, setWhatsappTone] = useState(defaultTone)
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
            <div className="flex flex-wrap items-end gap-2">
              <Select
                label="Email tone"
                value={emailTone}
                onChange={(event) => setEmailTone(event.target.value)}
                options={TONE_OPTIONS}
              />
              <Button size="sm" variant="secondary" onClick={() => onRegenerate('email', emailTone)}>
                Regenerate email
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
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-2xl font-semibold">WhatsApp Drafts</h3>
          <div className="flex flex-wrap items-end gap-2">
            <Select
              label="WhatsApp tone"
              value={whatsappTone}
              onChange={(event) => setWhatsappTone(event.target.value)}
              options={TONE_OPTIONS}
            />
            <Button size="sm" variant="secondary" onClick={() => onRegenerate('whatsapp_drafts', whatsappTone)}>
              Regenerate drafts
            </Button>
          </div>
        </div>
        <p className="text-xs text-[var(--atelier-muted)]">
          Click-to-share drafts (no automated bulk sending).
        </p>
        <div className="space-y-3">
          {whatsapp?.length ? whatsapp.map((w) => (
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
          )) : (
            <p className="text-sm text-[var(--atelier-muted)]">No WhatsApp drafts are available yet.</p>
          )}
        </div>
      </Card>
    </div>
  )
}
