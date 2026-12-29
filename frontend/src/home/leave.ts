import { COLUMNS, LOGO_CROP, MATURE, ROWS, TONES, YOUNG } from './portraits'

/** One course, in milliseconds: the page starts to tear while the quake still grows. */
const TEAR_AT = 1050
const PEAK = 1300
const CHANGED = 1500
const QUAKE_END = 1750
const END = 2500
/** Share of the way from which the portrait is but a logo, about to land */
const LANDING = 0.92
/** Side of the squares along the tear, in pixels */
const NOTCH = 14

const RGB = TONES.map((hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)))

/** Each row may be drawn some squares aside. */
export function paint(canvas: HTMLCanvasElement, tones: Uint8Array, aside?: (row: number) => number) {
  const context = canvas.getContext('2d')
  if (!context) return
  const image = context.createImageData(COLUMNS, ROWS)
  for (let y = 0; y < ROWS; y++) {
    const shift = aside?.(y) ?? 0
    for (let x = 0; x < COLUMNS; x++) {
      const from = Math.min(COLUMNS - 1, Math.max(0, x - shift))
      const tone = tones[y * COLUMNS + from]
      if (tone) image.data.set([...RGB[tone], 255], (y * COLUMNS + x) * 4)
    }
  }
  context.putImageData(image, 0, 0)
}

const mix = (a: number, b: number, t: number) => a + (b - a) * t
const either = (size: number) => (Math.random() * 2 - 1) * size

const STILL = { x: 0, y: 0, angle: 0, force: 0 }
type Jolt = typeof STILL

/** The young man turns into the mature one, square by square, in a quake that grows, then dies away
    once the page tears. Returns the jolt of the moment, with the portrait painted on `canvas`. */
function quake() {
  const turn = Float32Array.from(YOUNG, () => Math.random())
  const bands = new Int8Array(Math.ceil(ROWS / 5))
  let jolt: Jolt = STILL
  let last = -Infinity
  return (ms: number, canvas: HTMLCanvasElement): Jolt => {
    // A jolt every 35 ms, whatever the rate of the screen
    if (last >= QUAKE_END || ms - last < 35) return jolt
    last = ms
    const force = ms < PEAK ? (ms / PEAK) ** 2 : Math.max(0, 1 - (ms - PEAK) / (QUAKE_END - PEAK))
    const gone = Math.min(1, ms / CHANGED) ** 1.4 * 1.05
    bands.forEach((_, i) => (bands[i] = Math.round(either(force * 6))))
    paint(canvas, YOUNG.map((tone, i) => (turn[i] < gone ? MATURE[i] : tone)), (y) => bands[Math.floor(y / 5)])
    // Never up: the bust stands on the edge of the page
    jolt = { x: either(force * 22), y: force * 26 + either(force * 12), angle: either(force * 1.6), force }
    return jolt
  }
}

const shaken = ({ x, y, angle }: Jolt) => `translate(${x}px, ${y}px) rotate(${angle}deg)`
const shakenText = ({ force }: Jolt) => `translate(${either(force * 9)}px, ${either(force * 7)}px)`

/** The part of the page still there: beyond a line square to the way of the portrait, notched. */
function rest(line: number, way: { x: number; y: number }, notches: number[]) {
  const wide = way.x > way.y // a steep line is notched row by row, a flat one column by column
  const [along, across] = wide ? [way.y, way.x] : [way.x, way.y]
  const points = ['0 0']
  const end = (wide ? innerHeight : innerWidth) + NOTCH
  for (let at = 0, i = 0; at < end; at += NOTCH, i++) {
    const edge = Math.round((line - along * at) / across / NOTCH + notches[i % notches.length]) * NOTCH
    for (const p of [at, at + NOTCH]) points.push(wide ? `${edge}px ${p}px` : `${p}px ${edge}px`)
  }
  points.push(wide ? `0 ${end}px` : `${end}px 0`)
  return `polygon(${points.join(',')})`
}

/** The logo in sight: the one of the sidebar, or of the « Menu » bar on a narrow screen. */
const logoInSight = () =>
  [...document.querySelectorAll<SVGElement>('[data-logo]')].find((logo) => {
    const { left, width } = logo.getBoundingClientRect()
    return width > 0 && left >= 0
  })

/** The portrait goes up to the logo, and the page tears along its way, over the next one. To call
    with the page at rest; it is copied, for the next one takes its place. */
function tear(page: HTMLElement, canvas: HTMLCanvasElement) {
  const from = canvas.getBoundingClientRect()
  const over = document.createElement('div')
  over.className = 'home-tear'
  over.setAttribute('aria-hidden', 'true')
  over.inert = true
  const fibre = document.createElement('div')
  const sheet = page.cloneNode(true) as HTMLElement
  sheet.querySelector('canvas')!.style.visibility = 'hidden'
  const piece = document.createElement('canvas')
  piece.width = COLUMNS
  piece.height = ROWS
  piece.style.width = `${from.width}px`
  piece.style.height = `${from.height}px`
  piece.getContext('2d')?.drawImage(canvas, 0, 0)
  const held = document.createElement('div') // cuts the portrait where the page is cut
  held.className = 'home-held'
  held.append(piece)
  over.append(fibre, sheet, held)

  const crop = {
    left: LOGO_CROP.x * from.width,
    top: LOGO_CROP.y * from.height,
    width: LOGO_CROP.width * from.width,
    height: LOGO_CROP.height * from.height,
  }
  const notches = Array.from({ length: 97 }, () => either(1.6))
  const fibres = notches.map((notch) => notch + 0.8 + Math.random() * 1.6)
  let logo: SVGElement | undefined
  const draw = (t: number, jolt: Jolt) => {
    if (!logo && (logo = logoInSight())) logo.style.visibility = 'hidden'
    const to = logo?.getBoundingClientRect() ?? { left: 22, top: 16, width: 32 }
    const e = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2
    const small = to.width / crop.width
    const scale = small ** e
    // The middle of the face goes straight; the piece is placed after it
    const x = mix(from.left + crop.left + crop.width / 2, to.left + to.width / 2, e)
    const y = mix(from.top + crop.top + crop.height / 2, to.top + to.width / 2, e)
    const cx = crop.left + crop.width / 2
    const cy = crop.top + crop.height / 2
    piece.style.transformOrigin = `${cx}px ${cy}px`
    piece.style.transform = `${shaken(jolt)} translate(${x - cx}px, ${y - cy}px) rotate(${-9 * Math.sin(Math.PI * t)}deg) scale(${scale})`
    const inset = [
      crop.top,
      from.width - crop.left - crop.width,
      from.height - crop.top - crop.height,
      crop.left,
    ].map((side) => `${side * e}px`)
    piece.style.clipPath = `inset(${inset.join(' ')} round ${(e * to.width * 0.2) / small}px)`

    const dx = from.left + cx - to.left
    const dy = from.top + cy - to.top
    const length = Math.hypot(dx, dy)
    const way = { x: Math.max(0.15, dx / length), y: Math.max(0.15, dy / length) }
    // From the corner of the page the tear catches up with the face, and follows just behind it: what
    // is beyond goes with the page. Once there, the logo stays and the last corner of page goes.
    const corner = way.x * innerWidth + way.y * innerHeight + 3 * NOTCH
    const reach = ((way.x * crop.width + way.y * crop.height) / 2) * scale + 2.5 * NOTCH
    const landed = Math.max(0, (e - LANDING) / (1 - LANDING))
    const behind = way.x * x + way.y * y + reach
    const line = mix(mix(corner, behind, 1 - (1 - t) ** 4), -5 * NOTCH, landed)
    sheet.style.clipPath = rest(line, way, notches)
    held.style.clipPath = landed ? 'none' : sheet.style.clipPath
    fibre.style.clipPath = rest(line, way, fibres)
  }
  document.body.append(over)
  return {
    piece,
    text: sheet.querySelector<HTMLElement>('.home-text')!,
    draw,
    clear() {
      if (logo) logo.style.visibility = ''
      over.remove()
    },
  }
}

/** Leaves the home page for the one `open` leads to. Returns what cuts the course short, as long as
    the page has not started to tear. */
export function leaveHome(page: HTMLElement, open: () => void): () => void {
  const canvas = page.querySelector('canvas')!
  const text = page.querySelector<HTMLElement>('.home-text')!
  const shake = quake()
  let start: number | undefined // of the first frame: the clock of the frames is the only one read
  let torn: ReturnType<typeof tear> | undefined
  let frame = requestAnimationFrame(function next(now) {
    const ms = now - (start ??= now)
    if (!torn && ms >= TEAR_AT) {
      canvas.style.transform = text.style.transform = ''
      torn = tear(page, canvas)
      open()
    }
    const jolt = shake(ms, torn?.piece ?? canvas)
    if (torn) torn.draw(Math.min(1, (ms - TEAR_AT) / (END - TEAR_AT)), jolt)
    else canvas.style.transform = shaken(jolt)
    ;(torn?.text ?? text).style.transform = shakenText(jolt)
    if (ms < END) frame = requestAnimationFrame(next)
    else torn?.clear()
  })
  return () => {
    if (!torn) cancelAnimationFrame(frame)
  }
}

export const wantsStillness = () =>
  typeof matchMedia !== 'function' || matchMedia('(prefers-reduced-motion: reduce)').matches
