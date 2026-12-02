import { Compass, LayoutDashboard, LogOut, Menu, PlusCircle, UserRound, UsersRound, X } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Avatar } from './ui'

const LINKS = [
  { to: '/dashboard', label: 'Home', icon: LayoutDashboard },
  { to: '/discover', label: 'Discover', icon: Compass },
  { to: '/buddies', label: 'Find Buddies', icon: UsersRound },
  { to: '/sessions/new', label: 'Create', icon: PlusCircle },
]

export function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 text-lg font-extrabold tracking-tight text-slate-900">
      <img src="/favicon.svg" alt="" className="h-8 w-8" /> Sport<span className="-ml-2 text-brand-600">Sphere</span>
    </Link>
  )
}

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  const linkClass = ({ isActive }) =>
    `flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition ${
      isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100'
    }`

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/85 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
        <Logo />
        {user ? (
          <>
            <nav className="hidden items-center gap-1 md:flex">
              {LINKS.map(({ to, label, icon: Icon }) => (
                <NavLink key={to} to={to} end className={linkClass}>
                  <Icon size={17} /> {label}
                </NavLink>
              ))}
            </nav>
            <div className="hidden items-center gap-2 md:flex">
              <Link to="/profile" className="flex items-center gap-2 rounded-xl px-2 py-1 hover:bg-slate-100">
                <Avatar user={user} size="h-8 w-8 text-xs" />
                <span className="text-sm font-medium">{user.name.split(' ')[0]}</span>
              </Link>
              <button
                className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
                title="Log out"
                onClick={() => {
                  logout()
                  navigate('/')
                }}
              >
                <LogOut size={18} />
              </button>
            </div>
            <button className="rounded-xl p-2 md:hidden" onClick={() => setOpen(!open)} aria-label="Menu">
              {open ? <X /> : <Menu />}
            </button>
          </>
        ) : (
          <div className="flex gap-2">
            <Link to="/login" className="btn-secondary">Log in</Link>
            <Link to="/register" className="btn-primary">Sign up</Link>
          </div>
        )}
      </div>
      {user && open && (
        <nav className="space-y-1 border-t border-slate-100 px-4 py-3 md:hidden" onClick={() => setOpen(false)}>
          {[...LINKS, { to: '/profile', label: 'Profile', icon: UserRound }].map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end className={linkClass}>
              <Icon size={17} /> {label}
            </NavLink>
          ))}
          <button className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm text-rose-600" onClick={() => { logout(); navigate('/') }}>
            <LogOut size={17} /> Log out
          </button>
        </nav>
      )}
    </header>
  )
}
