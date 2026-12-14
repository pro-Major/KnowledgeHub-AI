import { useEffect, useRef, useState } from "react"
import { Send, Loader2, FileText } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { ScrollArea } from "@/components/ui/scroll-area"
import { sendChat, type ChatMessage, type Citation } from "@/lib/api"
import { cn } from "@/lib/utils"

interface UiMessage extends ChatMessage {
  citations?: Citation[]
}

export function ChatPanel() {
  const [messages, setMessages] = useState<UiMessage[]>([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    })
  }, [messages, loading])

  async function handleSend() {
    const text = input.trim()
    if (!text || loading) return
    const next: UiMessage[] = [...messages, { role: "user", content: text }]
    setMessages(next)
    setInput("")
    setError(null)
    setLoading(true)
    try {
      const forApi: ChatMessage[] = next.map(({ role, content }) => ({ role, content }))
      const res = await sendChat(forApi)
      setMessages([
        ...next,
        { role: "assistant", content: res.content, citations: res.citations },
      ])
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong")
    } finally {
      setLoading(false)
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      void handleSend()
    }
  }

  return (
    <section className="flex h-full flex-col">
      <header className="border-b px-6 py-4">
        <h1 className="text-lg font-semibold tracking-tight">KnowledgeHub AI</h1>
        <p className="text-xs text-muted-foreground">
          Chat with your documents
        </p>
      </header>

      <ScrollArea className="flex-1">
        <div ref={scrollRef} className="mx-auto max-w-3xl px-6 py-6 space-y-4">
          {messages.length === 0 && !loading && (
            <div className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
              Upload a document, then ask a question about it.
            </div>
          )}
          {messages.map((m, i) => (
            <MessageBubble key={i} msg={m} />
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" />
              Thinking…
            </div>
          )}
          {error && (
            <div className="rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm text-destructive">
              {error}
            </div>
          )}
        </div>
      </ScrollArea>

      <div className="border-t p-4">
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask something… (Shift+Enter for newline)"
            rows={2}
            className="resize-none"
          />
          <Button onClick={() => void handleSend()} disabled={loading || !input.trim()}>
            <Send className="size-4" />
            Send
          </Button>
        </div>
      </div>
    </section>
  )
}

function MessageBubble({ msg }: { msg: UiMessage }) {
  const isUser = msg.role === "user"
  return (
    <div className={cn("flex flex-col gap-1", isUser ? "items-end" : "items-start")}>
      <div
        className={cn(
          "max-w-[80%] rounded-lg px-4 py-2 text-sm whitespace-pre-wrap",
          isUser
            ? "bg-primary text-primary-foreground"
            : "bg-muted text-foreground",
        )}
      >
        {msg.content}
      </div>
      {!isUser && msg.citations && msg.citations.length > 0 && (
        <CitationList citations={msg.citations} />
      )}
    </div>
  )
}

function CitationList({ citations }: { citations: Citation[] }) {
  return (
    <div className="max-w-[80%] mt-1 flex flex-wrap gap-1.5">
      {citations.map((c, i) => (
        <span
          key={i}
          className="inline-flex items-center gap-1 rounded-full border bg-background px-2 py-0.5 text-[11px] text-muted-foreground"
          title={`distance: ${c.score.toFixed(3)}`}
        >
          <FileText className="size-3" />
          {c.source}
          {c.page != null && <span>· p.{c.page + 1}</span>}
        </span>
      ))}
    </div>
  )
}
