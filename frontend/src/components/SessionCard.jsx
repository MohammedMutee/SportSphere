import { CalendarDays, MapPin, Sparkles, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { fmtTime, relativeDay } from '../utils/format'
import { SkillChip } from './ui'

export default function SessionCard({ s, showReason = false }) {
  const pct = Math.min(100, Math.round((s.joined_count / s.max_players) * 100))
  return (
    <Link to={`/sessions/${s.id}`} className="card group flex flex-col p-5 transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-2xl">{s.sport?.icon}</div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">{s.sport?.name}</p>
            <h3 className="font-semibold leading-snug text-slate-900 group-hover:text-brand-700">{s.title}</h3>
          </div>
        </div>
        {s.match_score != null && (
          <span className="chip shrink-0 bg-violet-100 text-violet-700">{s.match_score}% match</span>
        )}
      </div>

      <div className="space-y-1.5 text-sm text-slate-600">
        <p className="flex items-center gap-2">
          <CalendarDays size={15} className="text-slate-400" /> {relativeDay(s.starts_at)} · {fmtTime(s.starts_at)}
        </p>
        <p className="flex items-center gap-2">
          <MapPin size={15} className="text-slate-400" />
          <span className="truncate">{s.location}{s.city ? `, ${s.city}` : ''}</span>
          {s.distance_km != null && <span className="chip bg-slate-100 text-slate-600">{s.distance_km} km</span>}
        </p>
      </div>

      {showReason && s.reason && (
        <p className="mt-3 flex gap-2 rounded-xl bg-violet-50 px-3 py-2 text-xs text-violet-800">
          <Sparkles size={14} className="mt-0.5 shrink-0" /> {s.reason}
        </p>
      )}

      <div className="mt-auto pt-4">
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="flex items-center gap-1 text-slate-500">
            <Users size={13} /> {s.joined_count}/{s.max_players} players
          </span>
          <div className="flex gap-1.5">
            {s.is_joined && <span className="chip bg-brand-100 text-brand-700">{s.is_host ? 'Hosting' : 'Joined'}</span>}
            {s.status === 'cancelled' ? (
              <span className="chip bg-rose-100 text-rose-700">Cancelled</span>
            ) : s.is_full ? (
              <span className="chip bg-slate-200 text-slate-600">Full</span>
            ) : (
              <SkillChip level={s.skill_level} />
            )}
          </div>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
          <div className={`h-full rounded-full ${s.is_full ? 'bg-slate-400' : 'bg-brand-500'}`} style={{ width: `${pct}%` }} />
        </div>
      </div>
    </Link>
  )
}
