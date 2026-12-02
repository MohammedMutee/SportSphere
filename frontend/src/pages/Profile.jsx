import { MapPin, Save, Wand2, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { AiBadge, Avatar, ErrorBox, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { cap, getLocation, SKILLS } from '../utils/format'

export default function Profile() {
  const { user, setUser } = useAuth()
  const [params] = useSearchParams()
  const [sports, setSports] = useState([])
  const [form, setForm] = useState({
    name: user.name, bio: user.bio, city: user.city, area: user.area, lat: user.lat, lng: user.lng,
    sports: user.sports.map((s) => ({ sport_id: s.sport_id, skill_level: s.skill_level })),
  })
  const [bioNotes, setBioNotes] = useState('')
  const [bioSource, setBioSource] = useState(null)
  const [busy, setBusy] = useState(false)
  const [aiBusy, setAiBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api.sports().then(setSports)
  }, [])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const selected = (id) => form.sports.find((s) => s.sport_id === id)

  function toggleSport(id) {
    setForm({
      ...form,
      sports: selected(id) ? form.sports.filter((s) => s.sport_id !== id) : [...form.sports, { sport_id: id, skill_level: 'beginner' }],
    })
  }
  const setSkill = (id, level) => setForm({ ...form, sports: form.sports.map((s) => (s.sport_id === id ? { ...s, skill_level: level } : s)) })

  async function save(e) {
    e?.preventDefault()
    setBusy(true)
    setError('')
    setMsg('')
    try {
      setUser(await api.updateMe(form))
      setMsg('Profile saved ✓')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function writeBio() {
    setAiBusy(true)
    setError('')
    try {
      // save sports/city first so the AI knows about them
      const saved = await api.updateMe(form)
      setUser(saved)
      const res = await api.aiBio(bioNotes)
      setForm((f) => ({ ...f, bio: res.bio }))
      setBioSource(res.source)
    } catch (err) {
      setError(err.message)
    } finally {
      setAiBusy(false)
    }
  }

  async function locate() {
    try {
      const c = await getLocation()
      setForm({ ...form, ...c })
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      {params.get('welcome') && (
        <div className="mb-6 rounded-2xl bg-brand-600 p-5 text-white">
          <h2 className="text-lg font-bold">Welcome to SportSphere! 🎉</h2>
          <p className="text-sm text-emerald-50">Pick your sports and city so our AI can recommend games and buddies for you.</p>
        </div>
      )}
      <div className="flex items-center gap-4">
        <Avatar user={user} size="h-16 w-16 text-xl" />
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{user.name}</h1>
          <p className="text-sm text-slate-500">{user.email}</p>
        </div>
      </div>

      <form onSubmit={save} className="mt-6 space-y-6">
        <div className="card space-y-4 p-6">
          <h2 className="font-semibold">Basic info</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div><label className="label">Name</label><input className="input" value={form.name} onChange={set('name')} required /></div>
            <div><label className="label">City</label><input className="input" value={form.city} onChange={set('city')} placeholder="Hyderabad" /></div>
            <div><label className="label">Area / locality</label><input className="input" value={form.area} onChange={set('area')} placeholder="Gachibowli" /></div>
            <div>
              <label className="label">Location (for "near me")</label>
              <div className="flex items-center gap-2">
                <button type="button" className="btn-secondary" onClick={locate}><MapPin size={16} /> Detect</button>
                {form.lat != null && form.lat !== '' ? (
                  <span className="chip bg-brand-100 text-brand-700">📍 saved <button type="button" onClick={() => setForm({ ...form, lat: null, lng: null })}><X size={12} /></button></span>
                ) : <span className="text-xs text-slate-400">not set</span>}
              </div>
            </div>
          </div>
        </div>

        <div className="card space-y-4 p-6">
          <h2 className="font-semibold">My sports & skill level</h2>
          <div className="flex flex-wrap gap-2">
            {sports.map((s) => (
              <button type="button" key={s.id} onClick={() => toggleSport(s.id)}
                className={`chip border px-3 py-1.5 text-sm transition ${selected(s.id) ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'}`}>
                {s.icon} {s.name}
              </button>
            ))}
          </div>
          {form.sports.length > 0 && (
            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200">
              {form.sports.map((us) => {
                const sp = sports.find((s) => s.id === us.sport_id)
                return (
                  <div key={us.sport_id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5">
                    <span className="font-medium">{sp?.icon} {sp?.name}</span>
                    <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
                      {SKILLS.map((l) => (
                        <button type="button" key={l} onClick={() => setSkill(us.sport_id, l)}
                          className={`rounded-md px-2.5 py-1 ${us.skill_level === l ? 'bg-white font-semibold shadow-sm' : 'text-slate-500'}`}>{cap(l)}</button>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        <div className="card space-y-3 p-6">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Bio</h2>
            <AiBadge source={bioSource} />
          </div>
          <textarea className="input min-h-24" value={form.bio} onChange={set('bio')} maxLength={500} placeholder="Tell other players about yourself…" />
          <div className="flex flex-col gap-2 rounded-xl bg-violet-50 p-3 sm:flex-row">
            <input className="input" value={bioNotes} onChange={(e) => setBioNotes(e.target.value)} placeholder="Optional: 'weekend player, love morning games'" maxLength={300} />
            <button type="button" className="btn-ai shrink-0" onClick={writeBio} disabled={aiBusy}>{aiBusy ? <Spinner /> : <Wand2 size={16} />} Write my bio with AI</button>
          </div>
        </div>

        <ErrorBox error={error} />
        <div className="flex items-center justify-end gap-3">
          {msg && <span className="text-sm font-medium text-brand-700">{msg}</span>}
          <button className="btn-primary px-6" disabled={busy}>{busy ? <Spinner /> : <Save size={16} />} Save profile</button>
        </div>
      </form>
    </div>
  )
}
