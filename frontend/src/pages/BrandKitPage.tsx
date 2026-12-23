import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Palette, Trash2 } from 'lucide-react'
import { AppShell } from '@/components/AppShell'
import { Button, Card, EmptyState, Input, Textarea } from '@/components/ui'
import { apiFetch } from '@/lib/api'
import { useToastStore } from '@/app/store'

interface BrandKit {
  id: string
  name: string
  primary_color?: string
  accent_color?: string
  voice_notes: string
  website?: string
}

export default function BrandKitPage() {
  const [name, setName] = useState('')
  const [voiceNotes, setVoiceNotes] = useState('')
  const [primaryColor, setPrimaryColor] = useState('#7B2D26')
  const queryClient = useQueryClient()
  const pushToast = useToastStore((s) => s.push)

  const { data: kits } = useQuery({
    queryKey: ['brand-kits'],
    queryFn: () => apiFetch<BrandKit[]>('/brand/'),
  })

  const createMut = useMutation({
    mutationFn: () =>
      apiFetch<BrandKit>('/brand/', {
        method: 'POST',
        body: JSON.stringify({
          name,
          primary_color: primaryColor,
          voice_notes: voiceNotes,
        }),
      }),
    onSuccess: () => {
      setName('')
      setVoiceNotes('')
      queryClient.invalidateQueries({ queryKey: ['brand-kits'] })
      pushToast('Brand kit saved', 'success')
    },
    onError: (err: Error) => pushToast(err.message, 'error'),
  })

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/brand/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['brand-kits'] })
      pushToast('Brand kit removed', 'success')
    },
  })

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-8">
        <div>
          <p className="text-xs uppercase tracking-widest text-[var(--atelier-muted)] mb-1">
            Identity
          </p>
          <h1 className="text-4xl font-bold">Brand Kit</h1>
        </div>

        <Card elevated className="p-6 space-y-4">
          <h2 className="text-2xl font-semibold">Add Brand Profile</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Brand Name"
              placeholder="Atelier Roasters"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <Input
              label="Primary Accent Hex"
              type="color"
              value={primaryColor}
              onChange={(e) => setPrimaryColor(e.target.value)}
            />
          </div>
          <Textarea
            label="Brand Voice Notes"
            rows={3}
            placeholder="Editorial, warm, avoids hype and unverified claims."
            value={voiceNotes}
            onChange={(e) => setVoiceNotes(e.target.value)}
          />
          <Button
            disabled={!name.trim()}
            loading={createMut.isPending}
            onClick={() => createMut.mutate()}
          >
            Save Brand Kit
          </Button>
        </Card>

        {kits && kits.length === 0 ? (
          <EmptyState
            icon={<Palette className="h-9 w-9" />}
            title="No brand kits yet"
            description="Save your brand voice and colors once to reuse across campaigns."
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {kits?.map((k) => (
              <Card key={k.id} className="p-5 flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    {k.primary_color && (
                      <span
                        className="h-4 w-4 rounded-full border border-[var(--atelier-border)]"
                        style={{ backgroundColor: k.primary_color }}
                      />
                    )}
                    <h3 className="text-xl font-semibold">{k.name}</h3>
                  </div>
                  <p className="text-sm text-[var(--atelier-muted)]">{k.voice_notes || 'No voice notes'}</p>
                </div>
                <Button variant="ghost" size="sm" onClick={() => deleteMut.mutate(k.id)}>
                  <Trash2 className="h-4 w-4 text-red-600" />
                </Button>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  )
}
