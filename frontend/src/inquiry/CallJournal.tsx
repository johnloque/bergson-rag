import { CallSaid, Cite, Press, Tool } from './bits'
import { fr, index, toolDetail } from './model'
import type { Call, Inquiry, OnOpen } from './types'
import './inquiry.css'

/** Every call of the agent, in the order they were made: the trace stores them so. The tree sorts the same by question. */
export function CallJournal({ inquiry, onOpen }: { inquiry: Inquiry; onOpen: OnOpen }) {
  const { calls } = inquiry.trace
  if (!calls.length) return null
  return (
    <details className="inq inq-journal">
      <summary>
        <h2 className="font-display">Le journal des démarches</h2>
        <span className="inq-small">
          {calls.length > 1 ? `${calls.length} démarches, dans l’ordre où elles ont eu lieu` : 'Une seule démarche'}
        </span>
      </summary>
      <ol>
        {calls.map((call, i) => (
          <Line key={call.id} inquiry={inquiry} call={call} rank={i + 1} onOpen={onOpen} />
        ))}
      </ol>
    </details>
  )
}

function Line({ inquiry, call, rank, onOpen }: { inquiry: Inquiry; call: Call; rank: number; onOpen: OnOpen }) {
  const question = index(inquiry).questions.get(call.question)
  const works = (call.arguments.work_ids ?? []).map((id) => inquiry.works[id]).filter(Boolean)
  const gave = call.tool === 'search' && call.returned ? count(inquiry, call.returned) : null
  return (
    <li>
      <span className="inq-num">{rank}</span>
      <div>
        <Tool name={call.tool} detail={toolDetail(call.tool, call.arguments.mode)} />{' '}
        <CallSaid inquiry={inquiry} call={call} onOpen={onOpen} />
        {works.length > 0 && ', dans '}
        {works.map((title, i) => (
          <span key={title}>
            {i > 0 && (i === works.length - 1 ? ' et ' : ', ')}
            <em>{title}</em>
          </span>
        ))}
        {call.tool === 'read_span' && call.arguments.passage_id && (
          <>
            {' : '}
            <Cite passages={inquiry.passages} passage={call.arguments.passage_id} onOpen={onOpen} />
          </>
        )}
        {gave && <p className="inq-small">{gave}</p>}
        {question && (
          <p className="inq-small">
            Pour :{' '}
            <Press className="inq-link" onPress={() => onOpen({ kind: 'questions', ids: [question.id] })}>
              {question.parent ? fr(question.text) : 'Question de départ'}
            </Press>
          </p>
        )}
      </div>
    </li>
  )
}

function count(inquiry: Inquiry, returned: string[]): string {
  const { cited } = index(inquiry)
  const some = returned.length > 1 ? `${returned.length} passages rendus` : returned.length ? 'Un passage rendu' : 'Aucun passage rendu'
  // Without the final page, nothing tells what is cited
  if (!inquiry.trace.answer || !returned.length) return some
  const kept = returned.filter((p) => cited.has(p)).length
  return `${some}, ${kept ? `dont ${kept} cité${kept > 1 ? 's' : ''}` : 'aucun cité'} dans la réponse`
}
