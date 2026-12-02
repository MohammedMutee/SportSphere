import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Navbar from './components/Navbar'
import SportBot from './components/SportBot'
import { PageLoader } from './components/ui'
import { useAuth } from './context/AuthContext'
import AuthPage from './pages/AuthPage'
import Buddies from './pages/Buddies'
import Dashboard from './pages/Dashboard'
import Discover from './pages/Discover'
import Landing from './pages/Landing'
import PlayerProfile from './pages/PlayerProfile'
import Profile from './pages/Profile'
import SessionDetail from './pages/SessionDetail'
import SessionForm from './pages/SessionForm'

function Protected({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <PageLoader />
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />
  return children
}

export default function App() {
  const { user, loading } = useAuth()
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={loading ? <PageLoader /> : user ? <Navigate to="/dashboard" replace /> : <Landing />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
          <Route path="/discover" element={<Protected><Discover /></Protected>} />
          <Route path="/buddies" element={<Protected><Buddies /></Protected>} />
          <Route path="/profile" element={<Protected><Profile /></Protected>} />
          <Route path="/players/:id" element={<Protected><PlayerProfile /></Protected>} />
          <Route path="/sessions/new" element={<Protected><SessionForm /></Protected>} />
          <Route path="/sessions/:id/edit" element={<Protected><SessionForm /></Protected>} />
          <Route path="/sessions/:id" element={<Protected><SessionDetail /></Protected>} />
          <Route path="*" element={<div className="py-24 text-center text-slate-500">Page not found.</div>} />
        </Routes>
      </main>
      {user && <SportBot />}
      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-400">
        SportSphere · React ⇄ Flask ⇄ Supabase · AI-powered community sports
      </footer>
    </div>
  )
}
