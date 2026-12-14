const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://127.0.0.1:8000"

export type ChatRole = "system" | "user" | "assistant"

export interface ChatMessage {
  role: ChatRole
  content: string
}

export interface Citation {
  source: string
  page: number | null
  chunk_index: number | null
  score: number
}

export interface ChatResponse {
  content: string
  model: string
  citations: Citation[]
}

export interface DocumentDto {
  id: string
  filename: string
  content_type: string
  size_bytes: number
  created_at: string
}

async function parseError(res: Response): Promise<never> {
  const detail = await res.json().catch(() => ({ detail: res.statusText }))
  throw new Error(detail.detail ?? `Request failed: ${res.status}`)
}

export async function sendChat(messages: ChatMessage[]): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  })
  if (!res.ok) return parseError(res)
  return res.json()
}

export async function listDocuments(): Promise<DocumentDto[]> {
  const res = await fetch(`${API_BASE}/api/documents`)
  if (!res.ok) return parseError(res)
  return res.json()
}

export interface IngestResult {
  document: DocumentDto
  num_chunks: number
  embedding_model: string
}

export async function uploadDocument(file: File): Promise<IngestResult> {
  const form = new FormData()
  form.append("file", file)
  const res = await fetch(`${API_BASE}/api/documents`, {
    method: "POST",
    body: form,
  })
  if (!res.ok) return parseError(res)
  return res.json()
}

export async function deleteDocument(id: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/documents/${id}`, { method: "DELETE" })
  if (!res.ok) return parseError(res)
}
