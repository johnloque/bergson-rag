import { createContext, useContext, useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'

/** What a mark says when it is pointed at: the figure first, then what it is. */
export type Told = [string, ...string[]]
interface Shown { told: Told; x: number; top: number; bottom: number }

const Tip = createContext<(shown: Shown | null) => void>(() => {})
const MARGIN = 150 // half the widest tip

/** A chart whose marks speak under the pointer and under the keyboard: one stop of the Tab key for
 * the chart, then the arrows from mark to mark. */
export function Marks({ label, className, style, children }: { label: string; className?: string; style?: CSSProperties; children: ReactNode }) {
  const [shown, setShown] = useState<Shown | null>(null)
  const box = useRef<HTMLDivElement>(null)
  const marks = () => [...(box.current?.querySelectorAll<HTMLElement>('[data-mark]') ?? [])]

  useEffect(() => {
    const all = marks()
    if (all.length && !all.some((m) => m.tabIndex === 0)) all[0].tabIndex = 0
  })
  useEffect(() => {
    if (!shown) return
    const hide = () => setShown(null)
    const onKey = (e: globalThis.KeyboardEvent) => e.key === 'Escape' && hide()
    const onDown = (e: PointerEvent) => !box.current?.contains(e.target as Node) && hide()
    window.addEventListener('keydown', onKey)
    window.addEventListener('pointerdown', onDown)
    window.addEventListener('scroll', hide, true)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('pointerdown', onDown)
      window.removeEventListener('scroll', hide, true)
    }
  }, [shown])

  const onKeyDown = (e: KeyboardEvent) => {
    const all = marks()
    const at = all.indexOf(document.activeElement as HTMLElement)
    const to = { ArrowRight: at + 1, ArrowDown: at + 1, ArrowLeft: at - 1, ArrowUp: at - 1, Home: 0, End: all.length - 1 }[e.key]
    if (at < 0 || to === undefined) return
    e.preventDefault()
    const target = all[Math.min(all.length - 1, Math.max(0, to))]
    for (const mark of all) mark.tabIndex = mark === target ? 0 : -1
    target.focus()
  }
  return (
    <div ref={box} role="group" aria-label={label} className={className} style={style} onKeyDown={onKeyDown}>
      <Tip value={setShown}>{children}</Tip>
      {shown && (
        <div
          role="tooltip"
          className={`suivi-tip ${shown.top < 110 ? 'is-under' : ''}`}
          style={{
            left: Math.max(MARGIN, Math.min(window.innerWidth - MARGIN, shown.x)),
            top: shown.top < 110 ? shown.bottom : shown.top,
          }}
        >
          <strong>{shown.told[0]}</strong>
          {shown.told.slice(1).map((line) => <span key={line}>{line}</span>)}
        </div>
      )}
    </div>
  )
}

/** One mark. With `to`, it leads somewhere. */
export function Mark({ told, to, className, style, children }: { told: Told; to?: string; className?: string; style?: CSSProperties; children?: ReactNode }) {
  const show = useContext(Tip)
  const say = (el: Element) => {
    const { left, width, top, bottom } = el.getBoundingClientRect()
    show({ told, x: left + width / 2, top, bottom })
  }
  const props = {
    'data-mark': '',
    'aria-label': told.join(', '),
    className,
    style,
    tabIndex: -1,
    onPointerEnter: (e: { currentTarget: Element }) => say(e.currentTarget),
    // A finger leaves as soon as it is lifted: the words stay until it touches elsewhere
    onPointerLeave: (e: { pointerType: string }) => e.pointerType === 'mouse' && show(null),
    onFocus: (e: { currentTarget: Element }) => say(e.currentTarget),
    onBlur: () => show(null),
  }
  return to ? <Link to={to} {...props}>{children}</Link> : <div role="img" {...props}>{children}</div>
}

/** The same figures as a table: what the pointer shows is never the only way to read them. */
export function Numbers({ heads, rows, name = 'Voir les nombres' }: { heads: string[]; rows: ReactNode[][]; name?: string }) {
  return (
    <details className="suivi-numbers">
      <summary>{name}</summary>
      <div className="suivi-scroll" tabIndex={0} role="group" aria-label={name}>
        <table>
          <thead><tr>{heads.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
          <tbody>
            {rows.map((row, at) => (
              <tr key={at}>
                {row.map((cell, i) => (i ? <td key={heads[i]}>{typeof cell === 'number' ? cell.toLocaleString('fr-FR') : cell}</td> : <th key={heads[0]} scope="row">{cell}</th>))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}
