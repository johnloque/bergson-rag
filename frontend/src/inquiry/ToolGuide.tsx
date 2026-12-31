import { Fragment, type ReactNode } from 'react'
import { fr } from './model'
import { Tool } from './bits'
import type { Explanation, Row, ToolText } from './tools'
import './inquiry.css'

const number = (x: number) => x.toFixed(1).replace('.', ',')
const MARKS = /(\{\{.+?\}\}|==.+?==|\*\*.+?\*\*|\*.+?\*)/

/** The markup of `tools.ts`. */
export function Marked({ text }: { text: string }): ReactNode {
  return text.split(MARKS).map((piece, i) => {
    if (i % 2 === 0) return <Fragment key={i}>{fr(piece).replace(/(p\.|§|\d) (?=\d)/g, '$1\u00a0')}</Fragment>
    if (piece.startsWith('{{')) return <span key={i} className="inq-cite"><Marked text={piece.slice(2, -2)} /></span>
    if (piece.startsWith('==')) return <span key={i} className="guide-quote">{fr(piece.slice(2, -2))}</span>
    if (piece.startsWith('**')) return <strong key={i}>{piece.slice(2, -2)}</strong>
    return <em key={i}>{piece.slice(1, -1)}</em>
  })
}

function Bars({ rows, scale }: { rows: Row[]; scale: number }) {
  return rows.map((r) => (
    <div key={r.word} className={`inq-row ${r.few ? 'is-few' : ''}`}>
      <span>{r.word}</span>
      <span className="inq-track">
        <span className="inq-bar" style={{ width: `${(r.value / scale) * 100}%` }} />
        {r.expected !== undefined && (
          <span className="inq-expected" style={{ left: `calc(${(r.expected / scale) * 100}% - 1px)` }} />
        )}
      </span>
      <span className="inq-num">{r.expected === undefined ? (r.shown ?? r.value) : `${r.value} pour ${number(r.expected)}`}</span>
    </div>
  ))
}

/** How to read a tool: its question and one sentence, the rest unfolded. */
export function ToolGuide({ text, open }: { text: ToolText; open?: boolean }) {
  const rows = text.example.flatMap((part) => (typeof part === 'string' ? [] : part))
  const scale = Math.max(...rows.map((r) => (r.shown ? 1 : r.value)))
  return (
    <details className="guide-tool" open={open}>
      <summary>
        <span className={`inq-tool guide-chip is-${text.hue}`}>
          {text.name}
          {text.detail && <small>{text.detail}</small>}
        </span>
        <span>
          <strong className="guide-question">{fr(text.question)}</strong>
          <span className="guide-short">{fr(text.short)}</span>
        </span>
        <span className="guide-sign" aria-hidden />
      </summary>
      <div className="guide-more">
        {text.when && (
          <>
            <h4>Quand s’en servir</h4>
            <p><Marked text={text.when} /></p>
          </>
        )}
        <h4>{text.plain ? 'Ce qu’il fait' : 'Ce qu’il calcule'}</h4>
        <p><Marked text={text.does} /></p>
        <h4>Comment le lire</h4>
        <p><Marked text={text.reading} /></p>
        <h4>Ce qu’il ne prouve pas</h4>
        <p><Marked text={text.limits} /></p>
        <div className="guide-example">
          <h4>Un exemple</h4>
          {text.example.map((part, i) =>
            typeof part === 'string' ? <p key={i}><Marked text={part} /></p> : <Bars key={i} rows={part} scale={scale} />,
          )}
        </div>
        {text.open && <p className="guide-open"><strong>Pas encore établi.</strong> <Marked text={text.open} /></p>}
      </div>
    </details>
  )
}

/** The same beside a result: the question and one sentence always there, the rest on a click. */
export function ToolNote({ text }: { text: Explanation | ToolText }) {
  return (
    <details className="inq-why">
      <summary>
        {'tool' in text && <Tool name={text.tool} detail={text.detail} />}
        <strong>{fr(text.question)}</strong>
        {fr(text.short)} <span className="inq-more" />
      </summary>
      <dl>
        {text.when && (
          <>
            <dt>Quand s’en servir</dt>
            <dd><Marked text={text.when} /></dd>
          </>
        )}
        <dt>{text.plain ? 'Ce qu’il fait' : 'Ce qu’il calcule'}</dt>
        <dd><Marked text={text.does} /></dd>
        <dt>Comment le lire</dt>
        <dd><Marked text={text.reading} /></dd>
        <dt>Ce qu’il ne prouve pas</dt>
        <dd><Marked text={text.limits} /></dd>
        {text.open && (
          <>
            <dt>Pas encore établi</dt>
            <dd><Marked text={text.open} /></dd>
          </>
        )}
      </dl>
    </details>
  )
}
