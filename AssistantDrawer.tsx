import { useEffect, useState } from 'react'
import { Bot, CheckCircle2, Copy, MessageSquarePlus, RefreshCw, Send, Sparkles, X } from 'lucide-react'
import { Button, Card, Modal } from '@/components/ui'
import { useAuthStore, useToastStore } from '@/app/store'
import { apiFetch } from '@/lib/api'

interface ProposedAction {
    tool_name: string
    summary: string
    requires_confirmation: boolean
    arguments: Record<string, unknown>
}

interface ChatMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
    proposed_action?: ProposedAction | null
}

interface ConversationSummary {
    id: string
    title: string
    updated_at?: string
}

interface AssistantDrawerProps {
    campaignId: string
    campaignTitle: string
    onCampaignUpdated?: () => void
}

const SUGGESTED_PROMPTS = [
    'Generate a new slogan for this campaign.',
    'Translate this campaign into Telugu.',
    'Create a Diwali promotion.',
    'Reduce my campaign budget to 5000.',
    'Analyze my advertisement quality.',
]

export function AssistantDrawer({
    campaignId,
    campaignTitle,
    onCampaignUpdated,
}: AssistantDrawerProps) {
    const token = useAuthStore((s) => s.token)
    const pushToast = useToastStore((s) => s.push)

    const [open, setOpen] = useState(false)
    const [conversations, setConversations] = useState<ConversationSummary[]>([])
    const [conversationId, setConversationId] = useState<string | null>(null)
    const [messages, setMessages] = useState<ChatMessage[]>([])
    const [input, setInput] = useState('')
    const [streaming, setStreaming] = useState(false)
    const [pendingConfirm, setPendingConfirm] = useState<ProposedAction | null>(null)
    const [applyingTool, setApplyingTool] = useState(false)

    const loadConversations = async () => {
        try {
            const list = await apiFetch<ConversationSummary[]>(`/assistant/conversations?campaign_id=${campaignId}`)
            setConversations(list)
        } catch {
            // non-blocking
        }
    }

    useEffect(() => {
        if (open) loadConversations()
    }, [open, campaignId])

    const loadMessages = async (cid: string) => {
        try {
            const msgs = await apiFetch<ChatMessage[]>(`/assistant/conversations/${cid}/messages`)
            setConversationId(cid)
            setMessages(msgs)
        } catch (err) {
            pushToast((err as Error).message, 'error')
        }
    }

    const sendMessage = async (textOverride?: string) => {
        const text = (textOverride ?? input).trim()
        if (!text || streaming) return
        if (!textOverride) setInput('')

        const userMsg: ChatMessage = { id: `u-${Date.now()}`, role: 'user', content: text }
        const assistantMsgId = `a-${Date.now()}`
        setMessages((prev) => [...prev, userMsg, { id: assistantMsgId, role: 'assistant', content: '' }])
        setStreaming(true)

        try {
            const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
            const res = await fetch(`${base}/assistant/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    ...(token ? { Authorization: `Bearer ${token}` } : {}),
                },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    campaign_id: campaignId,
                    message: text,
                    stream: true,
                }),
            })
            if (!res.ok || !res.body) {
                throw new Error('Assistant request failed')
            }

            const reader = res.body.getReader()
            const decoder = new TextDecoder()
            let buffer = ''

            while (true) {
                const { done, value } = await reader.read()
                if (done) break
                buffer += decoder.decode(value, { stream: true })
                const lines = buffer.split('\n\n')
                buffer = lines.pop() || ''
                for (const line of lines) {
                    if (!line.startsWith('data: ')) continue
                    const payload = JSON.parse(line.slice(6))
                    if (payload.delta) {
                        setMessages((prev) =>
                            prev.map((m) =>
                                m.id === assistantMsgId ? { ...m, content: m.content + payload.delta } : m,
                            ),
                        )
                    }
                    if (payload.done) {
                        if (payload.conversation_id) setConversationId(payload.conversation_id)
                        if (payload.proposed_action) {
                            setMessages((prev) =>
                                prev.map((m) =>
                                    m.id === assistantMsgId ? { ...m, proposed_action: payload.proposed_action } : m,
                                ),
                            )
                        }
                    }
                }
            }
            await loadConversations()
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setStreaming(false)
        }
    }

    const handleConfirmTool = async () => {
        if (!pendingConfirm || !conversationId) return
        setApplyingTool(true)
        try {
            await apiFetch(`/assistant/conversations/${conversationId}/confirm`, {
                method: 'POST',
                body: JSON.stringify({
                    tool_name: pendingConfirm.tool_name,
                    arguments: pendingConfirm.arguments,
                }),
            })
            pushToast(`Applied: ${pendingConfirm.summary}`, 'success')
            setPendingConfirm(null)
            onCampaignUpdated?.()
        } catch (err) {
            pushToast((err as Error).message, 'error')
        } finally {
            setApplyingTool(false)
        }
    }

    const lastUserMessage = [...messages].reverse().find((m) => m.role === 'user')?.content

    return (
        <>
            <Button variant="secondary" size="sm" onClick={() => setOpen(true)}>
                <Bot className="h-4 w-4" /> AI Assistant
            </Button>

            {open && (
                <div className="fixed inset-y-0 right-0 z-40 flex w-full max-w-md flex-col border-l border-[var(--atelier-border)] bg-[var(--atelier-surface)] shadow-2xl">
                    <div className="flex items-center justify-between border-b border-[var(--atelier-border)] px-4 py-3">
                        <div>
                            <div className="flex items-center gap-2 font-semibold text-sm">
                                <Sparkles className="h-4 w-4 text-[var(--atelier-primary)]" />
                                Atelier Marketing Assistant
                            </div>
                            <p className="text-[11px] text-[var(--atelier-muted)] truncate max-w-[260px]">
                                Context: {campaignTitle}
                            </p>
                        </div>
                        <div className="flex items-center gap-1">
                            <Button
                                size="sm"
                                variant="ghost"
                                aria-label="New conversation"
                                onClick={() => {
                                    setConversationId(null)
                                    setMessages([])
                                }}
                            >
                                <MessageSquarePlus className="h-4 w-4" />
                            </Button>
                            <Button size="sm" variant="ghost" aria-label="Close assistant" onClick={() => setOpen(false)}>
                                <X className="h-4 w-4" />
                            </Button>
                        </div>
                    </div>

                    {conversations.length > 0 && (
                        <div className="flex gap-1.5 overflow-x-auto border-b border-[var(--atelier-border)] px-4 py-2">
                            {conversations.slice(0, 6).map((c) => (
                                <button
                                    key={c.id}
                                    type="button"
                                    onClick={() => loadMessages(c.id)}
                                    className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] border cursor-pointer ${conversationId === c.id
                                            ? 'bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)] border-transparent'
                                            : 'border-[var(--atelier-border)] text-[var(--atelier-muted)]'
                                        }`}
                                >
                                    {c.title}
                                </button>
                            ))}
                        </div>
                    )}

                    <div className="flex-1 overflow-y-auto p-4 space-y-3">
                        {messages.length === 0 && (
                            <div className="space-y-2">
                                <p className="text-xs text-[var(--atelier-muted)]">
                                    Ask anything about your campaign, or try a quick command:
                                </p>
                                {SUGGESTED_PROMPTS.map((p) => (
                                    <button
                                        key={p}
                                        type="button"
                                        onClick={() => sendMessage(p)}
                                        className="block w-full rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] px-3 py-2 text-left text-xs hover:border-[var(--atelier-primary)] cursor-pointer"
                                    >
                                        {p}
                                    </button>
                                ))}
                            </div>
                        )}

                        {messages.map((m) => (
                            <div
                                key={m.id}
                                className={`rounded-xl p-3 text-xs leading-relaxed space-y-2 ${m.role === 'user'
                                        ? 'ml-8 bg-[var(--atelier-primary)] text-[var(--atelier-primary-ink)]'
                                        : 'mr-4 border border-[var(--atelier-border)] bg-[var(--atelier-bg)]'
                                    }`}
                            >
                                <p className="whitespace-pre-wrap">{m.content || (streaming ? 'Thinking…' : '')}</p>

                                {m.role === 'assistant' && m.content && (
                                    <div className="flex flex-wrap items-center gap-2 pt-1">
                                        <button
                                            type="button"
                                            onClick={() => {
                                                navigator.clipboard.writeText(m.content)
                                                pushToast('Copied response', 'success')
                                            }}
                                            className="inline-flex items-center gap-1 text-[11px] text-[var(--atelier-muted)] hover:text-[var(--atelier-text)] cursor-pointer"
                                        >
                                            <Copy className="h-3 w-3" /> Copy
                                        </button>
                                        {lastUserMessage && (
                                            <button
                                                type="button"
                                                onClick={() => sendMessage(lastUserMessage)}
                                                className="inline-flex items-center gap-1 text-[11px] text-[var(--atelier-muted)] hover:text-[var(--atelier-text)] cursor-pointer"
                                            >
                                                <RefreshCw className="h-3 w-3" /> Regenerate
                                            </button>
                                        )}
                                        {m.proposed_action && (
                                            <Button
                                                size="sm"
                                                onClick={() => setPendingConfirm(m.proposed_action || null)}
                                            >
                                                <CheckCircle2 className="h-3.5 w-3.5" /> Apply to Campaign
                                            </Button>
                                        )}
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>

                    <form
                        onSubmit={(e) => {
                            e.preventDefault()
                            sendMessage()
                        }}
                        className="flex items-center gap-2 border-t border-[var(--atelier-border)] p-3"
                    >
                        <input
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder="Ask Atelier AI..."
                            className="flex-1 rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)] px-3 py-2 text-xs focus:border-[var(--atelier-primary)] focus:outline-none"
                        />
                        <Button type="submit" size="sm" loading={streaming}>
                            <Send className="h-4 w-4" />
                        </Button>
                    </form>
                </div>
            )}

            <Modal
                open={Boolean(pendingConfirm)}
                onClose={() => setPendingConfirm(null)}
                title="Confirm Campaign Modification"
            >
                {pendingConfirm && (
                    <Card className="p-4 space-y-4">
                        <p className="text-sm">
                            Are you sure you want to run <strong>{pendingConfirm.summary}</strong> on{' '}
                            <strong>{campaignTitle}</strong>?
                        </p>
                        <div className="flex justify-end gap-2">
                            <Button variant="ghost" size="sm" onClick={() => setPendingConfirm(null)}>
                                Cancel
                            </Button>
                            <Button size="sm" loading={applyingTool} onClick={handleConfirmTool}>
                                Confirm &amp; Apply
                            </Button>
                        </div>
                    </Card>
                )}
            </Modal>
        </>
    )
}

