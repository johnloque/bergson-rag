import { useEffect, useRef, useState } from 'react'
import { IconMenu2 } from '@tabler/icons-react'
import { Outlet, useLocation } from 'react-router-dom'
import { Sidebar } from '../components/Sidebar'

/** The sidebar stands beside the page, or, on a narrow screen, comes over it as a drawer. */
export function AppShell() {
  const { key } = useLocation()
  const [open, setOpen] = useState(false)
  const [at, setAt] = useState(key)
  const drawer = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  if (at !== key) {
    setAt(key)
    setOpen(false) // the page asked for is under the drawer
  }
  useEffect(() => {
    if (!open) return
    drawer.current?.querySelector('button')?.focus()
    const opener = button.current
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      opener?.focus()
    }
  }, [open])
  return (
    <div className="flex h-dvh w-screen flex-col lg:flex-row" style={{ background: 'var(--paper)' }}>
      <div className="on-dark flex shrink-0 items-center px-2 py-1.5 lg:hidden" style={{ background: 'var(--paper-2)' }}>
        <button
          ref={button}
          type="button"
          aria-expanded={open}
          onClick={() => setOpen(true)}
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm font-medium"
        >
          <IconMenu2 size={18} aria-hidden /> Menu
        </button>
      </div>
      {open && <div className="panel-scrim fixed inset-0 z-20 lg:hidden" onClick={() => setOpen(false)} data-testid="drawer-scrim" />}
      <div
        ref={drawer}
        className={`fixed inset-y-0 left-0 z-30 transition-transform motion-reduce:transition-none lg:visible lg:static lg:z-auto lg:translate-none lg:transition-none ${open ? '' : 'invisible -translate-x-full'}`}
      >
        <Sidebar />
      </div>
      <main className="min-h-0 min-w-0 flex-1 overflow-y-auto" inert={open}>
        <Outlet />
      </main>
    </div>
  )
}
