import { LOGO, LOGO_SIDE, TONES } from '../home/portraits'

/** One path for each tone, a bar for each run of squares */
const paths = TONES.map((_, tone) => {
  let d = ''
  for (let i = 0; tone > 0 && i < LOGO.length; i++) {
    if (LOGO[i] !== tone) continue
    const start = i
    while (LOGO[i + 1] === tone && (i + 1) % LOGO_SIDE) i++
    d += `M${start % LOGO_SIDE} ${Math.floor(start / LOGO_SIDE)}h${i - start + 1}v1h-${i - start + 1}z`
  }
  return d
})

/** The mature portrait, in squares. The one of the home page comes to rest here (home/leave.ts). */
export function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg
      data-logo
      width={size}
      height={size}
      viewBox={`0 0 ${LOGO_SIDE} ${LOGO_SIDE}`}
      shapeRendering="crispEdges"
      aria-hidden="true"
      className="shrink-0"
      style={{ background: 'var(--water)', borderRadius: size * 0.2 }}
    >
      {TONES.map((color, tone) => tone > 0 && <path key={color} d={paths[tone]} fill={color} />)}
    </svg>
  )
}
