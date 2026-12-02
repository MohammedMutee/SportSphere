import { MapPin, Wand2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { AiBadge, ErrorBox, PageLoader, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { cap, getLocation, isoToLocalInput, localInputToISO, SKILLS } from '../utils/format'

function defaultStart() {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  d.setHours(18, 0, 0, 0)
  return isoToLocalInput(d.toISOString())
}

export default function SessionForm() {
  const { id } = useParams()
  const editing = Boolean(id)
  const { user } = useAuth()
  const navigate = useNavigate()
  const [sports, setSports] = useState([])
  const [form, setForm] = useState({
    sport_id: '', title: '', description: '', starts_at: defaultStart(), duration_minutes: 60,
    location: '', city: user.city || '', lat: '', lng: '', max_players: 10, skill_level: 'any', notes: '',
  })
  const [loading, setLoading] = useState(editing)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [aiBusy, setAiBusy] = useState(false)
  const [aiSource, setAiSource] = useState(null)

  useEffect(() => {
    api.sports().then((list) => {
      setSports(list)
      if (!editing) setForm((f) => ({ ...f, sport_id: f.sport_id || user.sports[0]?.sport_id || list[0]?.id || '' }))
    })
    if (editing) {
      api.session(id).then((s) => {
        if (!s.is_host) return navigate(`/sessions/${id}`)
        setForm((f) => ({
          ...f, sport_id: s.sport.id, title: s.title, description: s.description, starts_at: isoToLocalInput(s.starts_at),
          duration_minutes: s.duration_minutes, location: s.location, city: s.city, lat: s.lat ?? '', lng: s.lng ?? '',
          max_players: s.max_players, skill_level: s.skill_level,
        }))
        setLoading(false)
      }).catch((e) => { setError(e.message); setLoading(false) })
    }
  }, [id, editing, navigate, user.sports])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function generate() {
    setAiBusy(true)
    setError('')
    try {
      const res = await api.generateSession({ ...form, starts_at: localInputToISO(form.starts_at) })
      setForm({ ...form, title: res.title, description: res.description })
      setAiSource(res.source)
    } catch (e) {
      setError(e.message)
    } finally {
      setAiBusy(false)
    }
  }

  async function useVenueLocation() {
    try {
      const c = await getLocation()
      setForm({ ...form, lat: c.lat, lng: c.lng })
    } catch (e) {
      setError(e.message)
    }
  }

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    // eslint-disable-next-line no-unused-vars
    const { notes, ...rest } = form
    const payload = { ...rest, starts_at: localInputToISO(form.starts_at) }
    try {
      const s = editing ? await api.updateSession(id, payload) : await api.createSession(payload)
      navigate(`/sessions/${s.id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  if (loading) return <PageLoader />

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-3xl font-bold text-slate-900">{editing ? 'Edit session' : 'Host a session'}</h1>
      <p className="text-slate-500">{editing ? 'Update the details for your players.' : 'Fill the basics — let AI write the rest.'}</p>

      <form onSubmit={submit} className="card mt-6 space-y-5 p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Sport *</label>
            <select className="input" value={form.sport_id} onChange={set('sport_id')} required>
              {sports.map((s) => <option key={s.id} value={s.id}>{s.icon} {s.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Date & time *</label>
            <input className="input" type="datetime-local" value={form.starts_at} onChange={set('starts_at')} required />
          </div>
          <div>
            <label className="label">Venue *</label>
            <input className="input" value={form.location} onChange={set('location')} required placeholder="e.g. Gachibowli Stadium Turf" />
          </div>
          <div>
            <label className="label">City</label>
            <input className="input" value={form.city} onChange={set('city')} placeholder="e.g. Hyderabad" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Players *</label>
              <input className="input" type="number" min={2} max={100} value={form.max_players} onChange={set('max_players')} required />
            </div>
            <div>
              <label className="label">Minutes</label>
              <input className="input" type="number" min={15} max={600} step={15} value={form.duration_minutes} onChange={set('duration_minutes')} />
            </div>
          </div>
          <div>
            <label className="label">Skill level</label>
            <select className="input" value={form.skill_level} onChange={set('skill_level')}>
              <option value="any">All levels</option>
              {SKILLS.map((s) => <option key={s} value={s}>{cap(s)}</option>)}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-sm">
          <button type="button" className="btn-secondary" onClick={useVenueLocation}><MapPin size={16} /> I'm at the venue — use my location</button>
          {form.lat !== '' && <span className="chip bg-brand-100 text-brand-700">📍 {form.lat}, {form.lng}</span>}
          <span className="text-xs text-slate-400">Lets players see the distance.</span>
        </div>

        <div className="rounded-2xl border border-violet-200 bg-violet-50/60 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-semibold text-violet-800"><Wand2 size={16} /> AI Session Writer <AiBadge source={aiSource} /></p>
            <button type="button" className="btn-ai" onClick={generate} disabled={aiBusy || !form.sport_id}>
              {aiBusy ? <Spinner /> : <Wand2 size={16} />} Generate title & description
            </button>
          </div>
          <input className="input mt-3" value={form.notes} onChange={set('notes')} placeholder="Optional notes for AI: e.g. 'turf booked, ₹100 each, bring bibs'" maxLength={300} />
        </div>

        <div>
          <label className="label">Title</label>
          <input className="input" value={form.title} onChange={set('title')} maxLength={120} placeholder="Leave empty to auto-name" />
        </div>
        <div>
          <label className="label">Description</label>
          <textarea className="input min-h-28" value={form.description} onChange={set('description')} maxLength={2000} placeholder="What, who it's for, what to bring…" />
        </div>

        <ErrorBox error={error} />
        <div className="flex justify-end gap-2">
          <button type="button" className="btn-secondary" onClick={() => navigate(-1)}>Cancel</button>
          <button className="btn-primary" disabled={busy}>{busy && <Spinner />} {editing ? 'Save changes' : 'Create session'}</button>
        </div>
      </form>
    </div>
  )
}
