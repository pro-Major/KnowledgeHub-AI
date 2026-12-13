import { useRef } from "react"
import { FileText, Loader2, Plus, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Separator } from "@/components/ui/separator"
import type { DocumentDto } from "@/lib/api"

interface Props {
  docs: DocumentDto[]
  uploading: boolean
  error: string | null
  onAdd: (files: FileList) => void
  onRemove: (id: string) => void
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function DocumentPanel({ docs, uploading, error, onAdd, onRemove }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)

  return (
    <aside className="flex h-full w-72 flex-col border-r bg-muted/20">
      <div className="p-4">
        <h2 className="text-sm font-semibold tracking-tight">Documents</h2>
        <p className="text-xs text-muted-foreground mt-1">
          Add files to use as context
        </p>
      </div>

      <div className="px-4 pb-3">
        <Button
          className="w-full"
          disabled={uploading}
          onClick={() => inputRef.current?.click()}
        >
          {uploading ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <Plus className="size-4" />
          )}
          {uploading ? "Uploading…" : "Add document"}
        </Button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.json,.csv"
          className="hidden"
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              onAdd(e.target.files)
              e.target.value = ""
            }
          }}
        />
        {error && (
          <p className="mt-2 text-[11px] text-destructive">{error}</p>
        )}
      </div>

      <Separator />

      <div className="px-4 pt-3 pb-1 text-xs font-medium text-muted-foreground">
        Uploaded ({docs.length})
      </div>

      <ScrollArea className="flex-1">
        <ul className="p-2 space-y-1">
          {docs.length === 0 && (
            <li className="px-2 py-6 text-center text-xs text-muted-foreground">
              No documents yet
            </li>
          )}
          {docs.map((doc) => (
            <li
              key={doc.id}
              className="group flex items-center gap-2 rounded-md px-2 py-2 hover:bg-muted"
            >
              <FileText className="size-4 shrink-0 text-muted-foreground" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm">{doc.filename}</div>
                <div className="text-[11px] text-muted-foreground">
                  {formatSize(doc.size_bytes)}
                </div>
              </div>
              <button
                aria-label={`Remove ${doc.filename}`}
                className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition"
                onClick={() => onRemove(doc.id)}
              >
                <Trash2 className="size-4" />
              </button>
            </li>
          ))}
        </ul>
      </ScrollArea>
    </aside>
  )
}
