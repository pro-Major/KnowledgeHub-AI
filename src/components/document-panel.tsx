import { useRef } from "react"
import { FileText, Loader2, Plus, RefreshCw, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Separator } from "@/components/ui/separator"
import type { DocumentDto, DocStatus } from "@/lib/api"
import { cn } from "@/lib/utils"

interface Props {
  docs: DocumentDto[]
  uploading: boolean
  error: string | null
  onAdd: (files: FileList) => void
  onRemove: (id: string) => void
  onReingest: (id: string) => void
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

const STATUS_STYLES: Record<DocStatus, string> = {
  pending: "bg-muted text-muted-foreground",
  processing: "bg-blue-500/15 text-blue-600 dark:text-blue-400",
  ready: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
  failed: "bg-destructive/15 text-destructive",
}

function StatusBadge({ status, numChunks }: { status: DocStatus; numChunks: number | null }) {
  const label =
    status === "ready" && numChunks != null
      ? `ready · ${numChunks} chunks`
      : status
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium",
        STATUS_STYLES[status],
      )}
    >
      {(status === "pending" || status === "processing") && (
        <Loader2 className="size-2.5 animate-spin" />
      )}
      {label}
    </span>
  )
}

export function DocumentPanel({
  docs,
  uploading,
  error,
  onAdd,
  onRemove,
  onReingest,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null)

  return (
    <aside className="flex h-full w-80 flex-col border-r bg-muted/20">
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
        {error && <p className="mt-2 text-[11px] text-destructive">{error}</p>}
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
              className="group flex items-start gap-2 rounded-md px-2 py-2 hover:bg-muted"
            >
              <FileText className="size-4 mt-0.5 shrink-0 text-muted-foreground" />
              <div className="min-w-0 flex-1 space-y-1">
                <div className="truncate text-sm">{doc.filename}</div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={doc.status} numChunks={doc.num_chunks} />
                  <span className="text-[11px] text-muted-foreground">
                    {formatSize(doc.size_bytes)}
                  </span>
                </div>
                {doc.status === "failed" && doc.error && (
                  <div className="text-[11px] text-destructive line-clamp-2">
                    {doc.error}
                  </div>
                )}
              </div>
              <div className="flex flex-col items-end gap-1">
                {doc.status === "failed" && (
                  <button
                    aria-label={`Retry ${doc.filename}`}
                    className="text-muted-foreground hover:text-foreground transition"
                    onClick={() => onReingest(doc.id)}
                  >
                    <RefreshCw className="size-4" />
                  </button>
                )}
                <button
                  aria-label={`Remove ${doc.filename}`}
                  className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition"
                  onClick={() => onRemove(doc.id)}
                >
                  <Trash2 className="size-4" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      </ScrollArea>
    </aside>
  )
}
