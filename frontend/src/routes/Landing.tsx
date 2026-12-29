import { useEffect, useRef, useState, type MouseEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { leaveHome, paint, wantsStillness } from '../home/leave'
import { COLUMNS, ROWS, YOUNG } from '../home/portraits'
import '../home/home.css'
import { lastConversationPath } from '../lib/entry'
import { hasSeenLanding, markLandingSeen } from '../lib/session'

export function Landing() {
  const navigate = useNavigate()
  const [show, setShow] = useState(false)
  // Guards against React StrictMode's dev-only double effect invocation:
  // without it, the second invocation would see the flag the first one just
  // set and redirect away from a landing page the user never got to see.
  const decided = useRef(false)

  useEffect(() => {
    if (decided.current) return
    decided.current = true
    if (hasSeenLanding()) {
      void lastConversationPath().then((path) => navigate(path, { replace: true }))
      return
    }
    markLandingSeen()
    setShow(true)
  }, [navigate])

  return show ? <Home /> : null
}

function Home() {
  const navigate = useNavigate()
  const page = useRef<HTMLDivElement>(null)
  const portrait = useRef<HTMLCanvasElement>(null)
  const cut = useRef<(() => void) | null>(null)

  useEffect(() => {
    if (portrait.current) paint(portrait.current, YOUNG)
    return () => cut.current?.()
  }, [])

  function leave(path: string) {
    // A second click does not wait for the end
    if (cut.current || wantsStillness() || !page.current) {
      cut.current?.()
      navigate(path)
      return
    }
    cut.current = leaveHome(page.current, () => navigate(path))
  }

  function onGuide(e: MouseEvent) {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return // a new tab
    e.preventDefault()
    leave('/guide')
  }

  return (
    <main ref={page} className="home">
      <canvas
        ref={portrait}
        width={COLUMNS}
        height={ROWS}
        role="img"
        aria-label="Portrait d’Henri Bergson en 1878, dessiné en carrés"
      />
      <div className="home-text">
        <h1>Bergson RAG</h1>
        <p>Posez une question sur Bergson. Un agent cherche dans ses livres et répond en citant les pages.</p>
        <div className="home-ways">
          <button type="button" onClick={() => leave('/new')} className="home-start">
            Commencer
          </button>
          <Link to="/guide" onClick={onGuide} className="home-guide">
            Lire le guide
          </Link>
        </div>
      </div>
    </main>
  )
}
