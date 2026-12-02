import { Copy, MapPin, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { AiBadge, Avatar, Empty, ErrorBox, PageLoader } from '../components/ui'

export default function Buddies() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(null)

  useEffect(() => {
    api.buddies().then(setData).catch((e) => setError(e.message))
  }, [])

  function copy(id, text) {
    navigator.clipboard?.writeText(text)
    setCopied(id)
    setTimeout(() => setCopied(null), 1500)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div>
        <h1 className="flex items-center gap-2 text-3xl font-bold text-slate-900">Find buddies <AiBadge source={data?.source} /></h1>
        <p className="text-slate-500">AI matches you with players who share your sports, have a similar skill level and live nearby.</p>
      </div>
      <ErrorBox error={error} />
      {!data ? (
        <PageLoader />
      ) : data.buddies.length === 0 ? (
        <Empty icon="🤝" title="No matches yet">
          Add sports to your <Link to="/profile" className="text-brand-600 underline">profile</Link> — we match players by common sports.
        </Empty>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.buddies.map((b) => (
            <div key={b.user.id} className="card flex flex-col p-5">
              <div className="flex items-start justify-between gap-3">
                <Link to={`/players/${b.user.id}`} className="flex items-center gap-3">
                  <Avatar user={b.user} size="h-12 w-12" />
                  <div>
                    <p className="font-semibold text-slate-900 hover:text-brand-700">{b.user.name}</p>
                    <p className="flex items-center gap-1 text-xs text-slate-500">
                      <MapPin size={12} /> {b.user.area ? `${b.user.area}, ` : ''}{b.user.city || 'Unknown'}
                      {b.distance_km != null && ` · ${b.distance_km} km`}
                    </p>
                  </div>
                </Link>
                <span className="chip bg-violet-100 text-violet-700">{b.match_score}%</span>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {b.user.sports.map((s) => (
                  <span key={s.sport_id} className={`chip ${b.common_sports.includes(s.name) ? 'bg-brand-100 text-brand-700' : 'bg-slate-100 text-slate-500'}`}>
                    {s.icon} {s.name} · {s.skill_level}
                  </span>
                ))}
              </div>
              <p className="mt-3 text-sm text-slate-600">{b.reason}</p>
              <div className="mt-auto pt-4">
                <div className="rounded-xl bg-violet-50 p-3 text-sm text-violet-900">
                  <p className="mb-1 flex items-center gap-1 text-xs font-semibold text-violet-600"><Sparkles size={12} /> Ice-breaker</p>
                  "{b.icebreaker}"
                  <button className="mt-2 flex items-center gap-1 text-xs font-medium text-violet-600 hover:underline" onClick={() => copy(b.user.id, b.icebreaker)}>
                    <Copy size={12} /> {copied === b.user.id ? 'Copied!' : 'Copy'}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
