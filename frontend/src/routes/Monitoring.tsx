import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import type { AnswerUse, Bounds, Monitoring as Figures } from '../api/types'
import { LEXICAL_TOOLS, QUESTION_TYPES, VERDICTS, INQUIRY } from '../inquiry/model'
import { toolName } from '../inquiry/tools'
import { WORKS } from '../lib/works'
import { BookPile } from '../monitoring/BookPile'
import { Activity, DOTS, Split, Spread, TreeShapes } from '../monitoring/charts'
import {
  books, count, dayIn, dayOf, daysBefore, dollars, duration, gaps, isEmpty, longDate, median, milliseconds, number, percent, sum, type Book,
} from '../monitoring/figures'
import { Commented, Said } from '../monitoring/Comment'
import { Mark, Marks } from '../monitoring/Marks'
import '../inquiry/inquiry.css'
import '../monitoring/monitoring.css'

/** How the tool is used on this computer. Every figure says what it counts, and what was not recorded
 * is said so. */
export function Monitoring() {
  const [params, setParams] = useSearchParams()
  const bounds: Bounds = { since: dayIn(params.get('du')), until: dayIn(params.get('au')) }
  const { data, isError, refetch, isFetching, isPlaceholderData, dataUpdatedAt } = useQuery({
    queryKey: ['monitoring', bounds.since, bounds.until],
    queryFn: () => api.getMonitoring(bounds),
    placeholderData: keepPreviousData, // the figures stay in place while those of another period come
    retry: 1,
  })
  const choose = ({ since, until }: Bounds) =>
    setParams({ ...(since && { du: since }), ...(until && { au: until }) }, { replace: true })
  return (
    <article className="inq suivi">
      <h1>Ce que vous avez demandé, et où l’agent a cherché</h1>
      {data && !isEmpty(data) && <When data={data} bounds={bounds} choose={choose} />}
      {isError ? (
        <div role="alert">
          <p className="suivi-lead">Les chiffres n’ont pas pu être lus.</p>
          <p>Vérifiez que l’outil est lancé, puis réessayez. Vos conversations et vos enquêtes ne sont pas touchées.</p>
          <button type="button" className="inq-action" disabled={isFetching} onClick={() => void refetch()}>Réessayer</button>
        </div>
      ) : data ? (
        <div className="suivi-figures" aria-busy={isPlaceholderData}><Loaded data={data} bounds={bounds} at={dataUpdatedAt} /></div>
      ) : (
        <p role="status" className="suivi-lead">Lecture des conversations et des enquêtes…</p>
      )}
    </article>
  )
}

const SPANS = [
  { name: 'Depuis le début', days: 0 },
  { name: '7 derniers jours', days: 7 },
  { name: '30 derniers jours', days: 30 },
  { name: '12 derniers mois', days: 365 },
]

/** The period of every figure of the page, kept in its address. */
function When({ data, bounds: { since, until }, choose }: { data: Figures; bounds: Bounds; choose: (bounds: Bounds) => void }) {
  return (
    <fieldset className="when">
      <legend className="sr-only">Période</legend>
      <div className="when-spans">
        {SPANS.map(({ name, days }) => {
          const from = days ? daysBefore(data.today, days) : undefined
          return <button key={name} type="button" aria-pressed={since === from && !until} onClick={() => choose({ since: from })}>{name}</button>
        })}
      </div>
      <label>du <input type="date" value={since ?? data.first_day ?? ''} max={until ?? data.today} onChange={(e) => choose({ since: dayIn(e.target.value), until })} /></label>
      <label>au <input type="date" value={until ?? data.today} min={since ?? data.first_day ?? undefined} max={data.today} onChange={(e) => choose({ since, until: dayIn(e.target.value) })} /></label>
    </fieldset>
  )
}

const ledOf = (data: Figures) => ({ read: data.inquiries, cited: data.inquiries_with_citations })

function Loaded({ data, bounds, at }: { data: Figures; bounds: Bounds; at: number }) {
  if (isEmpty(data)) return <Nothing data={data} />
  if (!data.activity.length && !data.unreadable_traces) return <p className="suivi-lead">Rien sur cette période. Choisissez-en une autre pour retrouver vos conversations.</p>
  return (
    <>
      <Lead data={data} bounds={bounds} />
      <Commented bounds={bounds} figures={at}>
        <Works data={data} />
        <section>
          <h2>Au fil du temps</h2>
          <Said of="time" />
          <Activity activity={data.activity} today={data.today} bounds={bounds} />
          <p className="inq-small">Une conversation supprimée n’est plus comptée, ni ses enquêtes.</p>
        </section>
        <Tools data={data} />
        <Trees data={data} />
        <Spending data={data} />
        <Endings data={data} />
      </Commented>
    </>
  )
}

const Private = () => (
  <p className="inq-small">
    Ces chiffres viennent des conversations gardées sur cet ordinateur et de leurs enquêtes. Rien n’est envoyé ailleurs sans que vous le demandiez.
  </p>
)

function Nothing({ data }: { data: Figures }) {
  return (
    <>
      <p className="suivi-lead">Rien encore. Après votre première enquête, cette page montrera dans quels livres l’agent a cherché, lesquels il a cités et lesquels il a laissés de côté.</p>
      <p><Link to="/new" className="inq-link">Poser une première question</Link></p>
      <h2>Les huit livres où il cherchera</h2>
      <BookPile works={data.works} led={ledOf(data)} />
      <Private />
    </>
  )
}

function Lead({ data, bounds: { since, until } }: { data: Figures; bounds: Bounds }) {
  const { totals } = books(data.works, ledOf(data))
  const from = longDate(dayOf(since ?? data.first_day!))
  const conversations = sum(data.activity.map((d) => d.conversations))
  const messages = sum(data.activity.map((d) => d.messages))
  return (
    <>
      <p className="suivi-lead">
        {until ? <>Du {from} au {longDate(dayOf(until))}, </> : <>Depuis le {from}, </>}
        {conversations > 0 && <>vous avez ouvert {count(conversations, 'conversation')} et envoyé {count(messages, 'message')}, et </>}
        {data.inquiries
          ? <>l’agent a mené {count(data.inquiries, 'enquête')}{data.inquiries_with_citations > 0 && totals.cited > 0 && <> et cité {count(totals.cited, 'passage')}</>}.</>
          : <>l’agent a toujours répondu directement, sans ouvrir d’enquête.</>}
      </p>
      <p>{INQUIRY} À une remarque ou à une question brève, il répond directement. <Link to="/guide" className="inq-link">Voir un exemple dans le guide</Link></p>
      <Private />
      {data.unreadable_traces > 0 && (
        <p className="suivi-warn">{count(data.unreadable_traces, 'enquête n’a pas pu être lue et n’est comptée', 'enquêtes n’ont pas pu être lues et ne sont comptées')} nulle part ici.</p>
      )}
    </>
  )
}

const title = (book: Book) => <cite>{WORKS.find((w) => w.id === book.work.work_id)?.short ?? book.work.title}</cite>

function Works({ data }: { data: Figures }) {
  const found = gaps(data.works, ledOf(data))
  const missing = data.inquiries - data.inquiries_with_citations
  const word = found?.stage === 'cited' ? 'cité' : 'lu'
  return (
    <section>
      <h2>L’agent néglige-t-il des livres ?</h2>
      <Said of="books" />
      {!data.inquiries && <p>Aucune enquête encore : voici seulement les huit livres. Les réponses directes n’enregistrent pas les passages lus.</p>}
      {data.inquiries > 0 && !found && <p>Trop peu d’enquêtes pour le dire sur cette période : voici le nombre de passages de chaque livre.</p>}
      {found && (
        <p>
          {found.behind && (
            <>
              Le plus en retrait est {title(found.behind)} : {found.behind.stages[found.stage].n ? count(found.behind.stages[found.stage].n, `passage ${word}`, `passages ${word}s`) : `aucun passage ${word}`} sur {number(found.total)}, alors qu’il fait {percent(found.behind.part!)} du corpus.{' '}
            </>
          )}
          {found.ahead && (
            <>
              Le plus sollicité est {title(found.ahead)} : {percent(found.ahead.stages[found.stage].share)} des passages {word}s, pour {percent(found.ahead.part!)} du corpus.
            </>
          )}
          {!found.behind && !found.ahead && <>Aucun livre ne s’écarte nettement de sa part du corpus parmi les passages {word}s.</>}
        </p>
      )}
      <BookPile works={data.works} led={ledOf(data)} />
      {data.inquiries > 0 && (
        <p className="inq-small">
          Dans les enquêtes seulement ; un passage compte une fois par enquête.{' '}
          {missing > 0 && data.inquiries_with_citations > 0 && <>Les citations viennent de {count(data.inquiries_with_citations, 'enquête')} ; {missing > 1 ? `les ${number(missing)} autres, anciennes ou sans réponse finale, n’en ont` : 'une autre, ancienne ou sans réponse finale, n’en a'} pas enregistré.{' '}</>}
          Un écart n’est pas toujours un défaut : une question sur un seul livre suffit à le creuser.
        </p>
      )}
    </section>
  )
}

function Tools({ data }: { data: Figures }) {
  if (!data.inquiries) return null
  const known = ['search', 'read_span', ...LEXICAL_TOOLS]
  const unused = known.filter((t) => !data.tools.some((u) => u.tool === t))
  const most = Math.max(1, ...data.tools.map((t) => t.calls))
  return (
    <section>
      <h2>Les outils de l’agent</h2>
      <Said of="tools" />
      <p>{count(sum(data.tools.map((t) => t.calls)), 'appel')} en {count(data.inquiries, 'enquête')}. La durée est celle de l’outil sur votre ordinateur. La médiane partage les appels en deux moitiés ; le P95 est la durée que 95 appels sur 100 ne dépassent pas.</p>
      <Marks label="Appels de chaque outil">
        <table className="tools">
          <thead><tr><th scope="col">Outil</th><th scope="col">Appels</th><th scope="col">Durée médiane</th><th scope="col">P95</th></tr></thead>
          <tbody>
            {data.tools.map((t) => (
              <tr key={t.tool}>
                <th scope="row">{toolName(t.tool)}</th>
                <td>
                  <Mark className="tools-mark" told={[count(t.calls, 'appel'), toolName(t.tool), ...(t.failed ? [`dont ${number(t.failed)} en échec`] : [])]}>
                    <span className="tools-bar" style={{ width: `calc((100% - var(--room)) * ${t.calls / most})` }} />
                    <span>{number(t.calls)}{t.failed > 0 && <small>, dont {number(t.failed)} en échec</small>}</span>
                  </Mark>
                </td>
                <td>{t.median_ms === null ? <small>non enregistrée</small> : milliseconds(t.median_ms)}</td>
                <td>{t.p95_ms !== null ? milliseconds(t.p95_ms) : t.timed > 0 && <small>trop peu d’appels</small>}</td>
              </tr>
            ))}
            {unused.map((tool) => (
              <tr key={tool}><th scope="row">{toolName(tool)}</th><td><small>jamais appelé</small></td><td /><td /></tr>
            ))}
          </tbody>
        </table>
      </Marks>
      <p className="inq-small">Le P95 demande au moins 20 appels : en dessous, il ne dirait que le plus lent. Une recherche peut porter plusieurs questions : chacune compte pour un appel. Les écritures dans la trace ne sont pas enregistrées comme des appels.</p>
    </section>
  )
}

const kind = (name: string, tone: string) => <b className={`inq-kind is-${tone}`}>{name}</b>
const status = (name: string, tone: string) => <span className={`inq-status is-${tone}`}>{name}</span>

function Trees({ data }: { data: Figures }) {
  const { shapes, types, untyped, counter_checks, trees_with_counter_check, starts, starts_unrecorded, verdicts, verdicts_unrecorded } = data.trees
  if (!shapes.length) return null
  const ranked = Object.entries(types).sort((a, b) => b[1] - a[1])
  const most = Math.max(1, counter_checks, untyped, ...ranked.map(([, n]) => n))
  const begun = sum(Object.values(starts))
  const judged = sum(Object.values(verdicts))
  const questions = sum(shapes.map((s) => s.questions))
  const row = (name: string, n: number, tone = '') => (
    <Mark key={name} className={`types-row ${tone}`} told={[count(n, 'question'), name]}>
      <span>{name}</span>
      <span className="types-track"><i style={{ width: `${(100 * n) / most}%` }} /></span>
      <span>{number(n)}</span>
    </Mark>
  )
  return (
    <section>
      <h2>Les arbres de questions</h2>
      <Said of="trees" />
      <p>
        {shapes.length > 1
          ? <>{number(shapes.length)} enquêtes ont divisé votre question, en {number(questions)} sous-questions. L’arbre du milieu en compte {number(Math.round(median(shapes.map((s) => s.questions))!))}, sur {count(Math.round(median(shapes.map((s) => s.depth))!), 'niveau', 'niveaux')}.</>
          : <>Une enquête a divisé votre question, en {count(questions, 'sous-question')} sur {count(shapes[0].depth, 'niveau', 'niveaux')}.</>}
      </p>
      <TreeShapes shapes={shapes} />
      <div className="suivi-pair">
        <div>
          <h3>Ce que les sous-questions demandent</h3>
          <Marks label="Sous-questions selon leur type" className="types">
            {ranked.map(([type, n]) => row(QUESTION_TYPES[Number(type)] ?? `type ${type}`, n))}
            {untyped > 0 && row('type non enregistré', untyped, 'is-unknown')}
            {row('contre-épreuve', counter_checks, 'is-counter')}
          </Marks>
          <p className="inq-small">Une contre-épreuve cherche des textes contraires ; elle n’a pas de type. {trees_with_counter_check ? `Arbres qui en ont au moins une : ${number(trees_with_counter_check)} sur ${number(shapes.length)}.` : 'Aucun arbre n’en a encore.'}</p>
        </div>
        <div>
          <h3>D’où elles partent</h3>
          {begun > 0 && (
            <Split
              label="Points de départ des sous-questions"
              one="question"
              parts={[
                { name: kind('Part d’un passage', 'passage'), label: 'part d’un passage', n: starts.passage ?? 0, tone: 'passage' },
                { name: kind('Part d’un résultat', 'result'), label: 'part d’un résultat d’outil', n: starts.result ?? 0, tone: 'result' },
                { name: kind('Part d’une conclusion', 'conclusion'), label: 'part d’une conclusion', n: starts.conclusion ?? 0, tone: 'conclusion' },
              ]}
            />
          )}
          {starts_unrecorded > 0 && <p className="inq-small">Non enregistré pour {count(starts_unrecorded, 'question')} : les enquêtes anciennes ne notaient pas toujours cette provenance.</p>}
          <h3>Ce que deviennent les hypothèses</h3>
          {judged > 0 && (
            <Split
              label="Verdicts sur les hypothèses"
              one="hypothèse"
              parts={(['confirmed', 'partly', 'refuted', 'open'] as const).map((v) => ({
                name: status(VERDICTS[v], v), label: VERDICTS[v], n: verdicts[v] ?? 0, tone: v,
              }))}
            />
          )}
          {verdicts_unrecorded > 0 && <p className="inq-small">Verdict non enregistré pour {count(verdicts_unrecorded, 'autre hypothèse', 'autres hypothèses')}.</p>}
          {!judged && !verdicts_unrecorded && <p className="inq-small">Non enregistré : ces enquêtes ne notaient pas d’hypothèse.</p>}
        </div>
      </div>
    </section>
  )
}

function Spending({ data }: { data: Figures }) {
  const over = data.answers.filter((a) => a.status !== 'running')
  const costs = over.filter((a) => a.cost !== null)
  const timed = over.filter((a) => a.seconds !== null)
  const missing = [
    over.length > costs.length && `le coût de ${count(over.length - costs.length, 'réponse')}`,
    over.length > timed.length && `la durée de ${count(over.length - timed.length, 'réponse')}`,
  ].filter(Boolean)
  return (
    <section>
      <h2>Coût et durée des réponses</h2>
      <Said of="cost" />
      {over.length ? (
        <p>
          {costs.length > 0 ? <>En tout, <strong>{dollars(sum(costs.map((a) => a.cost!)))}</strong> pour {count(costs.length, 'réponse')}{timed.length > 0 && ', et '}</> : 'Coût non enregistré. '}
          {timed.length > 0 && <><strong>{duration(sum(timed.map((a) => a.seconds!)))}</strong> de travail de l’agent</>}
          {(costs.length > 0 || timed.length > 0) && '. '}
          Le coût est une estimation de Claude Code : avec un abonnement, il ne vous est pas facturé.
        </p>
      ) : <p>Non enregistrés : aucune réponse n’a encore été donnée dans une conversation gardée ici.</p>}
      {(costs.length > 0 || timed.length > 0) && (
        <div className="suivi-pair">
          {costs.length > 0 && <Spread answers={over} title="Coût estimé" value={(a) => a.cost} format={(v) => (v ? dollars(v) : '0')} steps={[0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10]} />}
          {timed.length > 0 && <Spread answers={over} title="Durée" value={(a) => a.seconds} format={(v) => (v ? duration(v) : '0')} steps={[2, 5, 10, 30, 60, 120, 300, 600]} />}
        </div>
      )}
      <p className="inq-small">
        {(costs.length > 0 || timed.length > 0) && ([true, false].every((k) => over.filter((a) => a.inquiry === k).length > DOTS)
          ? 'La hauteur d’une colonne est le nombre de réponses. '
          : 'Un rond est une réponse ; il ouvre sa conversation. ')}
        {missing.length > 0 && `Non enregistré : ${missing.join(' et ')}, souvent parce que l’agent a été arrêté. Le total est donc un minimum. `}
        {data.replays > 0 && `${count(data.replays, 'rejeu d’une enquête enregistrée n’est pas compté', 'rejeux d’enquêtes enregistrées ne sont pas comptés')}.`}
      </p>
    </section>
  )
}

/** Told afterwards: what to do about it is said in the conversation. */
const REASONS: Record<string, string> = {
  mcp_down: 'la recherche dans les textes était éteinte',
  signed_out: 'Claude Code n’était pas connecté',
  quota: 'la limite d’utilisation du compte Claude était atteinte',
  overloaded: 'le service de Claude était surchargé',
  budget: 'le budget prévu pour l’enquête était atteint',
  time: 'la durée prévue pour l’enquête était atteinte',
  failed: 'l’agent s’est arrêté sur une erreur',
}

function reasons(answers: AnswerUse[]) {
  const found = new Map<string, number>()
  for (const a of answers) if (a.status === 'failed') found.set(a.problem ?? '', (found.get(a.problem ?? '') ?? 0) + 1)
  return [...found].sort((a, b) => b[1] - a[1])
}

function Endings({ data }: { data: Figures }) {
  const { outcomes, answers } = data
  const ended = (s: AnswerUse['status']) => answers.filter((a) => a.status === s).length
  const failures = reasons(answers)
  const seen = (parts: { label: string; n: number; tone: string; always?: boolean }[]) =>
    parts.filter((p) => p.n || p.always).map((p) => ({ ...p, name: status(p.label, p.tone) }))
  return (
    <section>
      <h2>L’agent va-t-il au bout ?</h2>
      <Said of="endings" />
      <div className="suivi-pair">
        <div>
          <h3>Enquêtes</h3>
          {data.inquiries ? (
            <Split
              label="Issue des enquêtes"
              one="enquête"
              parts={seen([
                { label: 'terminées', n: outcomes.finished, tone: 'confirmed', always: true },
                { label: 'interrompues', n: outcomes.interrupted, tone: 'open', always: true },
                { label: 'en échec', n: outcomes.failed, tone: 'refuted', always: true },
                { label: 'en cours', n: outcomes.running, tone: 'partly' },
                { label: 'inachevées, raison non enregistrée', n: outcomes.unfinished, tone: 'unknown' },
              ])}
            />
          ) : <p>Aucune enquête encore.</p>}
        </div>
        <div>
          <h3>Réponses dans les conversations</h3>
          {answers.length ? (
            <Split
              label="Issue des réponses"
              one="réponse"
              parts={seen([
                { label: 'terminées', n: ended('complete'), tone: 'confirmed', always: true },
                { label: 'arrêtées par vous', n: ended('stopped'), tone: 'open', always: true },
                { label: 'coupées par l’arrêt de l’outil', n: ended('interrupted'), tone: 'unknown' },
                { label: 'en échec', n: ended('failed'), tone: 'refuted', always: true },
                { label: 'en cours', n: ended('running'), tone: 'partly' },
              ])}
            />
          ) : <p>Aucune réponse encore.</p>}
          {failures.length > 0 && (
            <>
              <h4>Raisons des échecs</h4>
              <ul className="suivi-reasons">
                {failures.map(([code, n]) => <li key={code}><span>{number(n)}</span>{REASONS[code] ?? 'raison non enregistrée'}</li>)}
              </ul>
            </>
          )}
        </div>
      </div>
    </section>
  )
}
