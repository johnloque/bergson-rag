import { Suspense, lazy } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom'
import { TurnUiProvider } from './state/turnUi'
import { AppShell } from './routes/AppShell'
import { ChunkDetail } from './routes/ChunkDetail'
import { Conversation } from './routes/Conversation'
import { GuideUtilisation } from './routes/GuideUtilisation'
import { Inquiries } from './routes/Inquiries'
import { InquiryPage } from './routes/InquiryPage'
import { Landing } from './routes/Landing'
import { Presentation } from './routes/Presentation'
import { Sources } from './routes/Sources'

// Loaded apart: assistant-ui weighs more than the rest of the app.
const Chat = lazy(() => import('./routes/Chat').then((m) => ({ default: m.Chat })))
const NewChat = lazy(() => import('./routes/Chat').then((m) => ({ default: m.NewChat })))

const queryClient = new QueryClient()

/** The address of a passage of a search, from before the chat took /c. */
function OldPassage() {
  const { conversationId, turnId, chunkId } = useParams()
  return <Navigate to={`/recherche/${conversationId}/turn/${turnId}/chunk/${chunkId}`} replace />
}

export function AppRoutes() {
  // `key={location.key}` on the <Conversation> of /recherche (docs/legacy/ROADMAP.md, Sprint
  // 10, the "nouvelle conversation" inactive-button bug): react-router does
  // not remount an element just because navigate() was called to the path
  // it's already showing — a second "Nouvelle conversation" click while
  // already there was otherwise a router no-op, leaving Conversation's own
  // `drafts` state (routes/Conversation.tsx) stale instead of starting a
  // genuinely fresh turn. `location.key` changes on every navigation, push
  // or not, so keying on it forces a real remount every time.
  //
  // /recherche/nouvelle/:draftId needs no such key: Conversation reads its `draftId` param
  // straight from `useParams()` on every render (not just at mount), since
  // it renders the very same <Conversation> element type as its /recherche
  // sibling at the same position in this tree — react-router reuses one
  // instance across them rather than remounting, so anything read only
  // once at mount time there would go stale.
  const location = useLocation()
  return (
    <Routes location={location}>
      <Route path="/" element={<Landing />} />
      <Route element={<AppShell />}>
        <Route path="/presentation" element={<Presentation />} />
        <Route path="/new" element={<Suspense><NewChat key={location.key} /></Suspense>} />
        <Route path="/c/:conversationId" element={<Suspense><Chat /></Suspense>} />
        <Route path="/c/:conversationId/turn/:turnId/chunk/:chunkId" element={<OldPassage />} />
        <Route path="/recherche" element={<Conversation key={location.key} />} />
        <Route path="/recherche/nouvelle/:draftId" element={<Conversation />} />
        <Route path="/recherche/:conversationId" element={<Conversation />} />
        <Route path="/recherche/:conversationId/turn/:turnId/chunk/:chunkId" element={<ChunkDetail />} />
        <Route path="/enquetes" element={<Inquiries />} />
        <Route path="/enquetes/:traceId" element={<InquiryPage />} />
        <Route path="/guide/utilisation" element={<GuideUtilisation />} />
        <Route path="/guide/sources" element={<Sources />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TurnUiProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </TurnUiProvider>
    </QueryClientProvider>
  )
}
