export type Analysis = {
  status: 'break' | 'needs_review' | 'original_changed' | 'progress' | 'solved'
  line: number | null; category: string | null; label?: string; title: string; detail: string
}
export type Hint = { level: number; attempt: number; text: string; question: string; source: 'ai' | 'support'; created_at: string }
export type Session = {
  id: string; lines: string[]; original: string; source: string; consent: boolean
  created_at: string; updated_at: string; analysis: Analysis; help_requested: boolean
  hints: Hint[]; hints_this_attempt: number; hint_available: boolean
  attempts: { number: number; lines: string[]; analysis: Analysis; created_at: string }[]
}
export type HistoryItem = { id: string; first_line: string; created_at: string; updated_at: string; status: Analysis['status']; attempt_count: number }
export type Health = { online: boolean; vision_ready: boolean; hint_ready: boolean; vision_model?: string; hint_model?: string }
export type Atlas = { total: number; solved: number; help_requested: number; categories: { id: string; label: string; count: number }[]; scope: string }

export async function api<T>(path: string, method = 'GET', data?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch('/api' + path, {
      method, headers: data instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
      body: data === undefined ? undefined : data instanceof FormData ? data : JSON.stringify(data),
    })
  } catch {
    throw new Error('Não consegui conectar à Math Trace. Confira se o servidor da plataforma está aberto e tente novamente.')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(typeof error.detail === 'string' ? error.detail : 'Confira as linhas da resolução e tente novamente.')
  }
  return response.status === 204 ? undefined as T : response.json()
}
