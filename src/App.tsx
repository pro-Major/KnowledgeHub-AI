import { useState } from "react"
import { Button } from "@/components/ui/button"

function App() {
  const [count, setCount] = useState(0)

  return (
    <main className="min-h-svh flex flex-col items-center justify-center gap-6 p-8">
      <h1 className="text-4xl font-semibold tracking-tight">KnowledgeHub AI</h1>
      <p className="text-muted-foreground">
        React + TypeScript + Vite · Tailwind CSS v4 · ShadCN UI
      </p>
      <div className="flex items-center gap-3">
        <Button onClick={() => setCount((c) => c + 1)}>Count is {count}</Button>
        <Button variant="outline" onClick={() => setCount(0)}>
          Reset
        </Button>
      </div>
    </main>
  )
}

export default App
