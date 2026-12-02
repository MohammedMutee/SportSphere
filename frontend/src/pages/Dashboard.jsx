import { Compass, MapPin, PlusCircle, Sparkles } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import SessionCard from '../components/SessionCard'
import { AiBadge, Empty, ErrorBox, PageLoader, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { getLocation } from '../utils/format'

export default function Dashboard() {
  const { user } = useAuth()
  const [recs, setRecs] = useState(null)
  const [mine, setMine] = useState(null)
  const [tab, setTab] = useState('upcoming')
  const [error, setError] = useState('')
  const [locBusy, setLocBusy] = useState(false)

  const loadRecs = useCallback((coords) => api.recommendations(coords).then(setRecs).catch((e) => setError(e.message)), [])

  useEffect(() => {
    loadRecs()
    api.mySessions().then(setMine).catch((e) => setError(e.message))
  }, [loadRecs])

  async function useMyLocation() {
    setLocBusy(true)
    try {
      await loadRecs(await getLocation())
    } catch (e) {
      setError(e.message)
    } finally {
      setLocBusy(false)
    }
  }

  const now = Date.now()
  const all = mine ? [...mine.hosting, ...mine.joined] : []
  const upcoming = all.filter((s) => new Date(s.starts_at) > now && s.status === 'open').sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at))
  const past = all.filter((s) => new Date(s.starts_at) <= now || s.status !== 'open')
  const list = tab === 'upcoming' ? upcoming : tab === 'hosting' ? mine?.hosting || [] : past

  return (
    <div className="mx-auto max-w-6xl space-y-10 px-4 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Hey {user.name.split(' ')[0]} 👋</h1>
          <p className="text-slate-500">Ready to play? Here's what's happening.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/discover" className="btn-secondary"><Compass size={17} /> Discover</Link>
          <Link to="/sessions/new" className="btn-primary"><PlusCircle size={17} /> Create session</Link>
        </div>
      </div>

      {user.sports.length === 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <span>⚡ Add your favourite sports and city to get better AI recommendations.</span>
          <Link to="/profile" className="btn bg-amber-500 text-white hover:bg-amber-600">Complete profile</Link>
        </div>
      )}
      <ErrorBox error={error} />

      <section>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
            <Sparkles className="text-violet-600" size={20} /> Recommended for you <AiBadge source={recs?.source} />
          </h2>
          <button className="btn-secondary text-xs" onClick={useMyLocation} disabled={locBusy}>
            {locBusy ? <Spinner /> : <MapPin size={15} />} Use my location
          </button>
        </div>
        {!recs ? (
          <PageLoader />
        ) : recs.sessions.length === 0 ? (
          <Empty icon="🔍" title="No recommendations yet">
            Add sports to your profile, or <Link className="text-brand-600 underline" to="/sessions/new">host the first session</Link> in your area!
          </Empty>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {recs.sessions.map((s) => <SessionCard key={s.id} s={s} showReason />)}
          </div>
        )}
      </section>

      <section>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold text-slate-900">My sessions</h2>
          <div className="flex rounded-xl bg-slate-100 p-1 text-sm">
            {[['upcoming', `Upcoming (${upcoming.length})`], ['hosting', `Hosting (${mine?.hosting.length ?? 0})`], ['past', `Past & cancelled (${past.length})`]].map(([k, label]) => (
              <button key={k} onClick={() => setTab(k)} className={`rounded-lg px-3 py-1.5 font-medium ${tab === k ? 'bg-white shadow-sm' : 'text-slate-500'}`}>{label}</button>
            ))}
          </div>
        </div>
        {!mine ? (
          <PageLoader />
        ) : list.length === 0 ? (
          <Empty icon="📅" title="Nothing here yet">Join a session from Discover or create your own.</Empty>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{list.map((s) => <SessionCard key={s.id} s={s} />)}</div>
        )}
      </section>
    </div>
  )
}
