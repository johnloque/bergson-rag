import { computeConsideredSources } from '../lib/retrievalScope'
import type { RetrieveFilterParams } from '../state/retrievalFilter'
import { useTurnController } from '../state/useTurnController'
import { ChunkRail } from './ChunkRail'
import { ConsideredSourceEntry } from './ConsideredSourceEntry'
import { QueryBubble } from './QueryBubble'
import { StepLine } from './StepLine'

interface TurnCardProps {
  turnId?: number
  pendingQuery?: string
  conversationId?: number
  draftId?: string
  filterParams?: RetrieveFilterParams
  onCreated?: (turnId: number, conversationId: number) => void
  onUnknownDraft?: () => void
}

export function TurnCard({
  turnId,
  pendingQuery,
  conversationId,
  draftId,
  filterParams,
  onCreated,
  onUnknownDraft,
}: TurnCardProps) {
  const turn = useTurnController({
    turnId,
    pendingQuery,
    conversationId,
    draftId,
    filterParams,
    onCreated,
    onUnknownDraft,
  })
  const consideredSources = computeConsideredSources(turn.filterParams)
  return (
    // Each turn renders as one visually self-contained unit (query,
    // processing steps, chunk rail) — a bordered card, not a continuous chat
    // bubble — because there is no cross-turn context: every query triggers
    // its own independent retrieval. Answers come from an agent using the
    // retrieval tools, not from this app.
    <div
      className="flex flex-col gap-4 rounded-2xl p-6"
      style={{ background: 'var(--paper)', border: '1px solid var(--hairline)' }}
      data-testid="turn-card"
    >
      {turn.query && <QueryBubble query={turn.query} />}

      {turn.retrieveState !== 'pending' && (
        <StepLine label="Recherche des passages pertinents" done={turn.retrieveState === 'done'}>
          {consideredSources && (
            <ul className="flex flex-col gap-2 text-xs" style={{ color: 'var(--ink-3)' }} data-testid="considered-sources">
              {consideredSources.length === 0 && <li>Aucune œuvre ne correspond au filtre.</li>}
              {consideredSources.map((entry) => (
                <ConsideredSourceEntry key={entry.workId} entry={entry} />
              ))}
            </ul>
          )}
        </StepLine>
      )}

      {turn.error && (
        <p className="text-sm" style={{ color: 'var(--red)' }}>
          {turn.error}
        </p>
      )}

      <div className="min-w-0" data-testid="chunk-rail-row">
        <ChunkRail chunks={turn.chunks} turnId={turn.turnId} conversationId={turn.conversationId} />
      </div>
    </div>
  )
}
