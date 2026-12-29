import { Suspense, lazy } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { AppShell } from './routes/AppShell'
import { Guide } from './routes/Guide'
import { InquiryPage } from './routes/InquiryPage'
import { Landing } from './routes/Landing'
import { Sources } from './routes/Sources'

// Loaded apart: assistant-ui weighs more than the rest of the app.
const Chat = lazy(() => import('./routes/Chat').then((m) => ({ default: m.Chat })))
const NewChat = lazy(() => import('./routes/Chat').then((m) => ({ default: m.NewChat })))
const Monitoring = lazy(() => import('./routes/Monitoring').then((m) => ({ default: m.Monitoring })))

const queryClient = new QueryClient()

export function AppRoutes() {
  const location = useLocation()
  return (
    <Routes location={location}>
      <Route path="/" element={<Landing />} />
      <Route element={<AppShell />}>
        {/* The key makes a new thread of a click on « Nouvelle conversation » from /new itself */}
        <Route path="/new" element={<Suspense><NewChat key={location.key} /></Suspense>} />
        <Route path="/c/:conversationId" element={<Suspense><Chat /></Suspense>} />
        {/* No page links here: an inquiry without a conversation is opened by its address */}
        <Route path="/enquetes/:traceId" element={<InquiryPage />} />
        <Route path="/guide" element={<Guide />} />
        <Route path="/guide/sources" element={<Sources />} />
        <Route path="/suivi" element={<Suspense><Monitoring /></Suspense>} />
        <Route path="/guide/utilisation" element={<Navigate to="/guide" replace />} />
        <Route path="/presentation" element={<Navigate to="/guide" replace />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  )
}
