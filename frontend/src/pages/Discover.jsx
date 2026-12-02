import { MapPin, Search, SlidersHorizontal, Sparkles, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../api/client'
import SessionCard from '../components/SessionCard'
import { AiBadge, Empty, ErrorBox, PageLoader, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { cap, getLocation, SKILLS } from '../utils/format'

const EXAMPLES = ['football tomorrow evening', 'beginner badminton this weekend', 'cricket in Hyderabad on saturday']

function dayRange(dateStr) {
  if (!dateStr) return {}
  const start = new Date(dateStr + 'T00:00')
  const end = new Date(start)
  end.setDate(end.getDate() + 1)
  return { from: start.toISOString(), to: end.toISOString() }
}

export default function Discover() {
  const { user } = useAuth()
  const [sports, setSports] = useState([])
  const [filters, setFilters] = useState({ sport_id: '', city: user.city || '', date: '', skill: '', q: '' })
  const [coords, setCoords] = useState(null)
  const [sessions, setSessions] = useState(null)
  const [error, setError] = useState('')
  const [aiQuery, setAiQuery] = useState('')
  const [aiResult, setAiResult] = useState(null)
  const [aiBusy, setAiBusy] = useState(false)

  useEffect(() => {
    api.sports().then(setSports)
  }, [])

  useEffect(() => {
    if (aiResult) return
    const { date, ...rest } = filters
    const t = setTimeout(() => {
      api
        .sessions({ ...rest, ...dayRange(date), ...(coords && { ...coords, sort: 'distance' }) })
        .then(setSessions)
        .catch((e) => setError(e.message))
    }, 250)
    return () => clearTimeout(t)
  }, [filters, coords, aiResult])

  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value })

  async function runAiSearch(query) {
    const text = (query ?? aiQuery).trim()
    if (!text) return
    setAiQuery(text)
    setAiBusy(true)
    setError('')
    try {
      const res = await api.aiSearch({ query: text, tz_offset: new Date().getTimezoneOffset(), ...coords })
      setAiResult(res)
      setSessions(res.sessions)
    } catch (e) {
      setError(e.message)
    } finally {
      setAiBusy(false)
    }
  }

  async function nearMe() {
    try {
      setCoords(await getLocation())
      setFilters({ ...filters, city: '' })
    } catch (e) {
      setError(e.message)
    }
  }

  const filterChips = aiResult
    ? Object.entries(aiResult.filters).filter(([, v]) => v)
    : []

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Discover sessions</h1>
        <p className="text-slate-500">Find a game near you — or just describe what you want.</p>
      </div>

      {/* AI natural language search */}
      <div className="card border-violet-200 bg-gradient-to-r from-violet-50 to-fuchsia-50 p-4">
        <form className="flex flex-col gap-2 sm:flex-row" onSubmit={(e) => { e.preventDefault(); runAiSearch() }}>
          <div className="relative flex-1">
            <Sparkles className="absolute left-3 top-2.5 text-violet-500" size={18} />
            <input className="input pl-10" placeholder='Try: "football tomorrow evening near Gachibowli"' value={aiQuery} onChange={(e) => setAiQuery(e.target.value)} />
          </div>
          <button className="btn-ai" disabled={aiBusy}>{aiBusy ? <Spinner /> : <Search size={16} />} AI Search</button>
        </form>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-violet-700">
          {aiResult ? (
            <>
              <AiBadge source={aiResult.source} /> understood:
              {filterChips.length ? filterChips.map(([k, v]) => <span key={k} className="chip bg-white text-violet-700">{k.replace('_', ' ')}: {String(v)}</span>) : <span>no specific filters</span>}
              <button className="chip bg-white text-slate-500 hover:text-rose-600" onClick={() => { setAiResult(null); setAiQuery('') }}><X size={12} /> clear</button>
            </>
          ) : (
            <>Try: {EXAMPLES.map((ex) => <button key={ex} className="chip bg-white hover:bg-violet-100" onClick={() => runAiSearch(ex)}>{ex}</button>)}</>
          )}
        </div>
      </div>

      {/* classic filters */}
      {!aiResult && (
        <div className="card grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-6">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-600 lg:col-span-6"><SlidersHorizontal size={16} /> Filters</div>
          <select className="input" value={filters.sport_id} onChange={set('sport_id')}>
            <option value="">All sports</option>
            {sports.map((s) => <option key={s.id} value={s.id}>{s.icon} {s.name}</option>)}
          </select>
          <input className="input" placeholder="City" value={filters.city} onChange={set('city')} />
          <input className="input" type="date" value={filters.date} onChange={set('date')} />
          <select className="input" value={filters.skill} onChange={set('skill')}>
            <option value="">Any skill</option>
            {SKILLS.map((s) => <option key={s} value={s}>{cap(s)}</option>)}
          </select>
          <input className="input" placeholder="Venue or keyword" value={filters.q} onChange={set('q')} />
          <button className={coords ? 'btn bg-brand-100 text-brand-700' : 'btn-secondary'} onClick={coords ? () => setCoords(null) : nearMe}>
            <MapPin size={16} /> {coords ? 'Near me ✓' : 'Near me'}
          </button>
        </div>
      )}

      <ErrorBox error={error} />
      {!sessions ? (
        <PageLoader />
      ) : sessions.length === 0 ? (
        <Empty icon="🏟️" title="No sessions found">Try different filters — or be the first to host one!</Empty>
      ) : (
        <>
          <p className="text-sm text-slate-500">{sessions.length} session{sessions.length > 1 ? 's' : ''} found</p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{sessions.map((s) => <SessionCard key={s.id} s={s} />)}</div>
        </>
      )}
    </div>
  )
}
