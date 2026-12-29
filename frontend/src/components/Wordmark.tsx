import { Logo } from './Logo'

/** The logo and the name of the app. The size is that of the text, in pixels. */
export function Wordmark({ size = 21, logo = 32 }: { size?: number; logo?: number }) {
  return (
    <span className="flex items-center gap-2.5 leading-[1.15] font-[680] tracking-[-0.02em]" style={{ fontSize: size }}>
      <Logo size={logo} />
      Bergson RAG
    </span>
  )
}
