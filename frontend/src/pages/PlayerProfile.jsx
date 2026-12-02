import { ArrowLeft, MapPin } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { Avatar, ErrorBox, PageLoader, SkillChip } from '../components/ui'

export default function PlayerProfile() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [p, setP] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.user(id).then(setP).catch((e) => setError(e.message))
  }, [id])

  if (error) return <div className="mx-auto max-w-2xl px-4 py-10"><ErrorBox error={error} /></div>
  if (!p) return <PageLoader />

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <button onClick={() => navigate(-1)} className="mb-4 flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800"><ArrowLeft size={16} /> Back</button>
      <div className="card p-6">
        <div className="flex items-center gap-4">
          <Avatar user={p} size="h-20 w-20 text-2xl" />
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{p.name}</h1>
            {(p.city || p.area) && <p className="flex items-center gap-1 text-sm text-slate-500"><MapPin size={14} /> {[p.area, p.city].filter(Boolean).join(', ')}</p>}
            <p className="text-xs text-slate-400">Member since {new Date(p.created_at).toLocaleDateString(undefined, { month: 'long', year: 'numeric' })}</p>
          </div>
        </div>
        {p.bio && <p className="mt-5 text-slate-600">{p.bio}</p>}
        <h2 className="mb-2 mt-6 font-semibold">Sports</h2>
        {p.sports.length === 0 ? (
          <p className="text-sm text-slate-400">No sports added yet.</p>
        ) : (
          <div className="grid gap-2 sm:grid-cols-2">
            {p.sports.map((s) => (
              <div key={s.sport_id} className="flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2">
                <span>{s.icon} {s.name}</span>
                <SkillChip level={s.skill_level} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
