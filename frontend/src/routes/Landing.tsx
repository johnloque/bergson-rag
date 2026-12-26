import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AbstractGraphic } from '../components/AbstractGraphic'
import { Wordmark } from '../components/Wordmark'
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

  if (!show) return null

  return (
    <div
      className="flex h-screen w-screen flex-col items-center justify-center gap-6"
      style={{ background: 'var(--paper)' }}
    >
      <AbstractGraphic />
      <Wordmark size={34} />
      <p className="max-w-xs text-center text-sm" style={{ color: 'var(--ink-2)' }}>
        Posez une question sur Bergson : un agent cherche dans ses livres et répond en citant les pages.
      </p>
      <button
        type="button"
        onClick={() => navigate('/new')}
        className="rounded-lg px-6 py-2 text-sm font-medium text-white"
        style={{ background: 'var(--accent)' }}
      >
        Commencer
      </button>
      <Link to="/guide" className="text-sm underline underline-offset-4" style={{ color: 'var(--accent)' }}>
        Lire le guide
      </Link>
    </div>
  )
}
