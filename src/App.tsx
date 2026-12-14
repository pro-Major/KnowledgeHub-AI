import { useCallback, useEffect, useState } from "react"
import { DocumentPanel } from "@/components/document-panel"
import { ChatPanel } from "@/components/chat-panel"
import {
  deleteDocument,
  listDocuments,
  reingestDocument,
  uploadDocument,
  type DocumentDto,
} from "@/lib/api"

function App() {
  const [docs, setDocs] = useState<DocumentDto[]>([])
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const upsertDoc = useCallback((doc: DocumentDto) => {
    setDocs((prev) => {
      const idx = prev.findIndex((d) => d.id === doc.id)
      if (idx === -1) return [doc, ...prev]
      const next = prev.slice()
      next[idx] = doc
      return next
    })
  }, [])

  useEffect(() => {
    listDocuments()
      .then(setDocs)
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [])

  async function handleAdd(files: FileList) {
    setUploading(true)
    setError(null)
    try {
      for (const file of Array.from(files)) {
        const doc = await uploadDocument(file)
        upsertDoc(doc)
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setUploading(false)
    }
  }

  async function handleRemove(id: string) {
    const prev = docs
    setDocs((d) => d.filter((x) => x.id !== id))
    try {
      await deleteDocument(id)
    } catch (e) {
      setDocs(prev)
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  async function handleReingest(id: string) {
    try {
      const doc = await reingestDocument(id)
      upsertDoc(doc)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  return (
    <div className="flex h-svh">
      <DocumentPanel
        docs={docs}
        uploading={uploading}
        error={error}
        onAdd={handleAdd}
        onRemove={handleRemove}
        onReingest={handleReingest}
      />
      <main className="flex-1 min-w-0">
        <ChatPanel />
      </main>
    </div>
  )
}

export default App
