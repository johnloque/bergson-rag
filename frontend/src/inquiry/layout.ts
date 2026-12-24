// Places the flow of a term: one column per kind of thing, a query beside what follows it.
import type { Flow, FlowNode } from './model'

export const WIDTHS = [150, 104, 108, 150, 172, 78, 127, 193]
export const GAP = 15
export const LEFT = WIDTHS.map((_, i) => WIDTHS.slice(0, i).reduce((a, w) => a + w + GAP, 0))
export const TOTAL = LEFT[7] + WIDTHS[7]
const HEAD = 28
const ROW = 16
const STACK = 10

export interface Layout {
  top: Record<string, number>
  bandTop: number | null
  height: number
  /** Middle of each node, where the lines meet it. */
  middle: Record<string, number>
}

export function layout(flow: Flow, heightOf: (id: string) => number, bandHeight: number): Layout {
  const top: Record<string, number> = {}
  const middle = (n: FlowNode) => top[n.id] + heightOf(n.id) / 2
  const byId = new Map(flow.nodes.map((n) => [n.id, n]))
  const after = (id: string) => flow.edges.filter((e) => e.from === id).map((e) => byId.get(e.to)!)
  const before = (id: string) => flow.edges.filter((e) => e.to === id).map((e) => byId.get(e.from)!)
  const stacked = (ns: FlowNode[]) => ns.reduce((a, n) => a + heightOf(n.id) + STACK, -STACK)

  function section(aside: boolean, start: number): number {
    const here = flow.nodes.filter((n) => n.aside === aside)
    const col = (c: number) => here.filter((n) => n.col === c)
    let y = start
    const taken = new Set<string>()
    // One row per later call, held by the bubble of its question: as tall as what surrounds it. A
    // word several calls say again stands in the row of the first
    for (const why of here.filter((n) => n.id.startsWith('for:'))) {
      const reach = (c: number) => {
        let at = [why]
        const found: FlowNode[] = []
        while (at.length) {
          at = [...new Set(at.flatMap((n) => after(n.id)))]
          found.push(...at.filter((n) => n.col === c && !taken.has(n.id) && !found.includes(n)))
        }
        found.forEach((n) => taken.add(n.id))
        return found
      }
      const queries = reach(4)
      const sources = before(why.id).filter((n) => !taken.has(n.id))
      sources.forEach((n) => taken.add(n.id))
      const high = Math.max(
        heightOf(why.id), stacked(reach(6)), stacked(reach(7)), stacked(sources),
        ...queries.map((n) => heightOf(n.id)),
      )
      for (const n of [why, ...queries]) top[n.id] = y + (high - heightOf(n.id)) / 2
      let at = y + (high - stacked(sources)) / 2
      for (const n of sources) {
        top[n.id] = at
        at += heightOf(n.id) + STACK
      }
      y += high + ROW
    }
    // Then each column round what it is tied to: boxes that would overlap are stacked and the stack is
    // centred, then kept within the section
    const pack = (nodes: FlowNode[], tied: (id: string) => FlowNode[]) => {
      const wished = nodes.map((n) => {
        const placed = tied(n.id).filter((t) => t.id in top)
        const centre = placed.length ? placed.reduce((a, t) => a + middle(t), 0) / placed.length : start
        return { n, centre, at: centre - heightOf(n.id) / 2 }
      }).sort((a, b) => a.centre - b.centre)
      const stacks: { nodes: FlowNode[]; high: number; sum: number }[] = []
      const at = (s: (typeof stacks)[number]) => s.sum / s.nodes.length
      for (const w of wished) {
        stacks.push({ nodes: [w.n], high: heightOf(w.n.id), sum: w.at })
        for (let last = stacks.length - 1; last > 0; last--) {
          const [a, b] = [stacks[last - 1], stacks[last]]
          if (at(a) + a.high + STACK <= at(b)) break
          const shift = a.high + STACK
          stacks.splice(last - 1, 2, {
            nodes: [...a.nodes, ...b.nodes], high: shift + b.high, sum: a.sum + b.sum - shift * b.nodes.length,
          })
        }
      }
      const tops = stacks.map(at)
      let limit = y - ROW
      for (let i = stacks.length - 1; i >= 0; i--) {
        tops[i] = Math.min(tops[i], limit - stacks[i].high)
        limit = tops[i] - STACK
      }
      let free = start
      stacks.forEach((stack, i) => {
        free = Math.max(tops[i], free)
        for (const n of stack.nodes) {
          top[n.id] = free
          free += heightOf(n.id) + STACK
        }
      })
    }
    pack(col(5), (id) => before(id))
    pack(col(6), (id) => before(id))
    pack(col(7), (id) => before(id))
    pack(col(1), (id) => after(id))
    pack(col(0), (id) => after(id))
    return Math.max(y, ...here.map((n) => top[n.id] + heightOf(n.id) + ROW))
  }
  let height = section(false, HEAD)
  let bandTop: number | null = null
  if (flow.nodes.some((n) => n.aside)) {
    bandTop = height + 14
    height = section(true, bandTop + bandHeight + ROW)
  }
  return {
    top,
    bandTop,
    height,
    middle: Object.fromEntries(flow.nodes.map((n) => [n.id, middle(n)])),
  }
}
