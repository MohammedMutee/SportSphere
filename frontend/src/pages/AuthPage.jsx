import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ErrorBox, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'

export default function AuthPage({ mode }) {
  const isLogin = mode === 'login'
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/dashboard" replace />

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (isLogin) {
        await login(form.email, form.password)
        navigate(location.state?.from || '/dashboard')
      } else {
        await register(form.name, form.email, form.password)
        navigate('/profile?welcome=1')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <div className="card p-8">
        <h1 className="text-2xl font-bold text-slate-900">{isLogin ? 'Welcome back 👋' : 'Join SportSphere 🏆'}</h1>
        <p className="mt-1 text-sm text-slate-500">{isLogin ? 'Log in to find your next game.' : 'Create a free account in 10 seconds.'}</p>
        <form onSubmit={submit} className="mt-6 space-y-4">
          {!isLogin && (
            <div>
              <label className="label">Full name</label>
              <input className="input" value={form.name} onChange={set('name')} required maxLength={80} placeholder="Arjun Reddy" />
            </div>
          )}
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" value={form.email} onChange={set('email')} required placeholder="you@example.com" />
          </div>
          <div>
            <label className="label">Password</label>
            <input className="input" type="password" value={form.password} onChange={set('password')} required minLength={6} placeholder="At least 6 characters" />
          </div>
          <ErrorBox error={error} />
          <button className="btn-primary w-full py-2.5" disabled={busy}>
            {busy && <Spinner />} {isLogin ? 'Log in' : 'Create account'}
          </button>
        </form>
        <p className="mt-6 text-center text-sm text-slate-500">
          {isLogin ? "Don't have an account? " : 'Already registered? '}
          <Link to={isLogin ? '/register' : '/login'} className="font-semibold text-brand-600 hover:underline">
            {isLogin ? 'Sign up' : 'Log in'}
          </Link>
        </p>
        {isLogin && (
          <p className="mt-4 rounded-xl bg-slate-50 p-3 text-center text-xs text-slate-500">
            Demo account: <b>arjun@demo.com</b> / <b>demo123</b>
          </p>
        )}
      </div>
    </div>
  )
}
