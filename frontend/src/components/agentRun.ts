// What answers in the chat, and how it says so (src/api/runs.py).

/** The part `run` of a message of the agent. Absent from the messages kept before it existed. */
export interface AgentRun {
  engine: 'claude' | 'replay'
  model?: string
  /** An API key pays, not the subscription. */
  key?: boolean
  /** Present once the agent has something in memory. */
  session?: string
  /** The inquiry has no answer yet. */
  unfinished?: boolean
  /** The text of the message is the answer kept in the trace. */
  answered?: boolean
  /** The page kept in the trace is only a beginning: the text of the message is the whole answer. */
  partial_page?: boolean
  /** The text is being written, and the server has not accepted it yet. */
  draft?: boolean
  /** The user does not want it taken up again. */
  declined?: boolean
  /** Remarks sent, which the agent has not read. */
  waiting?: { id: string; parts: { type: 'text'; text: string }[] }[]
  /** This message goes on under a remark the agent has read. */
  remark?: boolean
  problem?: string
  detail?: string
  seconds?: number
  cost?: number
}

export interface Engine {
  engine: string | null
  model: string | null
  problem: string | null
}

const PROBLEMS: Record<string, string> = {
  mcp_down: 'La recherche dans les textes est éteinte. Arrêtez l’outil puis relancez-le : « uv run bergson.py arreter », puis « uv run bergson.py lancer » (« make mcp » pour qui développe).',
  claude_missing: 'Claude Code est introuvable sur cette machine. Installez-le, connectez-vous, puis relancez l’outil.',
  signed_out: 'Claude Code n’est pas connecté. Lancez « claude » dans un terminal, puis « /login ».',
  quota: 'La limite d’utilisation de votre compte Claude est atteinte.',
  overloaded: 'Le service de Claude est surchargé. Réessayez un peu plus tard.',
  budget: 'Le budget prévu pour cette enquête est atteint.',
  time: 'La durée prévue pour cette enquête est atteinte.',
  busy: 'Une enquête est déjà en cours dans une autre conversation. Attendez sa fin, ou arrêtez-la.',
  failed: 'L’agent s’est arrêté sur une erreur.',
}

/** The words for a code of the server, or null when it is not one. */
export const problemText = (code: string | null | undefined) => (code && PROBLEMS[code]) || null

/** The code a refused request holds in its message. */
export const problemIn = (error: unknown) => {
  const text = error instanceof Error ? error.message : ''
  return Object.keys(PROBLEMS).find((code) => text.includes(`"${code}"`)) ?? null
}

/** claude-opus-5-6: Opus 5.6 */
export function modelName(model: string): string {
  const [, family, version] = /^claude-([a-z]+)-(\d+(?:-\d{1,2})*)/.exec(model) ?? []
  return family ? `${family[0].toUpperCase()}${family.slice(1)} ${version.replaceAll('-', '.')}` : model
}

export const engineName = ({ engine, model }: { engine: string | null; model?: string | null }) =>
  engine === 'replay' ? 'Rejeu d’une enquête enregistrée' : `Claude Code${model ? `, ${modelName(model)}` : ''}`

/** What answered, in how long, and for how much. */
export function runLine(run: AgentRun): string {
  const parts = [engineName(run)]
  if (run.key) parts.push('payé par une clé API')
  if (run.seconds !== undefined) {
    const minutes = Math.floor(run.seconds / 60)
    parts.push(minutes ? `${minutes} min ${run.seconds % 60} s` : `${run.seconds} s`)
  }
  if (run.cost !== undefined) {
    const cost = run.cost > 0 && run.cost < 0.01 ? 'moins de 0,01' : run.cost.toFixed(2).replace('.', ',')
    parts.push(`coût estimé ${cost} $`)
  }
  return parts.join(' · ')
}
