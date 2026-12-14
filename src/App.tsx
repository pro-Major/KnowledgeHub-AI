import { useEffect, useState } from "react"
import { DocumentPanel } from "@/components/document-panel"
import { ChatPanel } from "@/components/chat-panel"
import {
  deleteDocument,
  listDocuments,
  uploadDocument,
  type DocumentDto,
} from "@/lib/api"

function App() {
  const [docs, setDocs] = useState<DocumentDto[]>([])
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    listDocuments()
      .then(setDocs)
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [])

  async function handleAdd(files: FileList) {
    setUploading(true)
    setError(null)
    try {
      const uploaded: DocumentDto[] = []
      for (const file of Array.from(files)) {
        const res = await uploadDocument(file)
        uploaded.push(res.document)
      }
      setDocs((prev) => [...uploaded, ...prev])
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

  return (
    <div className="flex h-svh">
      <DocumentPanel
        docs={docs}
        uploading={uploading}
        error={error}
        onAdd={handleAdd}
        onRemove={handleRemove}
      />
      <main className="flex-1 min-w-0">
        <ChatPanel />
      </main>
    </div>
  )
}

export default App
