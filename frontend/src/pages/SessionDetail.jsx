import { ArrowLeft, CalendarDays, Clock, Lightbulb, MapPin, Pencil, Send, Sparkles, Users } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { AiBadge, Avatar, ErrorBox, PageLoader, SkillChip, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { fmtDateTime, fmtTime } from '../utils/format'

const POLL_MS = 4000 // "real-time" chat via polling — simple and works on free hosting

function Chat({ sessionId, canChat }) {
  const { user } = useAuth()
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [summary, setSummary] = useState(null)
  const [sumBusy, setSumBusy] = useState(false)
  const lastId = useRef(0)
  const boxRef = useRef(null)

  const poll = useCallback(async () => {
    try {
      const fresh = await api.messages(sessionId, lastId.current || undefined)
      if (fresh.length) {
        lastId.current = fresh[fresh.length - 1].id
        setMessages((m) => [...m, ...fresh.filter((f) => !m.some((x) => x.id === f.id))])
      }
    } catch {
      /* ignore polling errors */
    }
  }, [sessionId])

  useEffect(() => {
    if (!canChat) return
    lastId.current = 0
    setMessages([])
    poll()
    const t = setInterval(poll, POLL_MS)
    return () => clearInterval(t)
  }, [canChat, poll])

  useEffect(() => {
    if (boxRef.current) boxRef.current.scrollTop = boxRef.current.scrollHeight
  }, [messages])

  async function send(e) {
    e.preventDefault()
    if (!text.trim()) return
    setSending(true)
    setError('')
    try {
      await api.sendMessage(sessionId, text)
      setText('')
      await poll()
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  async function catchUp() {
    setSumBusy(true)
    try {
      setSummary(await api.chatSummary(sessionId))
    } catch (e) {
      setError(e.message)
    } finally {
      setSumBusy(false)
    }
  }

  if (!canChat) {
    return (
      <div className="card flex h-full flex-col items-center justify-center p-8 text-center text-slate-500">
        <div className="mb-2 text-4xl">💬</div>
        Join this session to chat with the other players.
      </div>
    )
  }

  return (
    <div className="card flex h-[34rem] flex-col">
      <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
        <h3 className="font-semibold">Team chat</h3>
        <button className="btn-ai px-3 py-1.5 text-xs" onClick={catchUp} disabled={sumBusy || messages.length === 0}>
          {sumBusy ? <Spinner /> : <Sparkles size={14} />} Catch me up
        </button>
      </div>
      {summary && (
        <div className="m-3 mb-0 rounded-xl bg-violet-50 p-3 text-sm text-violet-900">
          <div className="mb-1 flex items-center justify-between">
            <span className="flex items-center gap-2 font-semibold"><Sparkles size={14} /> Chat summary <AiBadge source={summary.source} /></span>
            <button className="text-xs text-violet-500" onClick={() => setSummary(null)}>hide</button>
          </div>
          <div className="whitespace-pre-line">{summary.summary}</div>
        </div>
      )}
      <div ref={boxRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && <p className="py-10 text-center text-sm text-slate-400">No messages yet. Say hi 👋</p>}
        {messages.map((m) => {
          const mine = m.sender?.id === user.id
          return (
            <div key={m.id} className={`flex gap-2 ${mine ? 'flex-row-reverse' : ''}`}>
              {!mine && <Avatar user={m.sender} size="h-8 w-8 text-xs" />}
              <div className={`max-w-[75%] rounded-2xl px-3 py-2 text-sm ${mine ? 'bg-brand-600 text-white' : 'bg-slate-100'}`}>
                {!mine && <p className="text-xs font-semibold text-brand-700">{m.sender?.name}</p>}
                <p className="whitespace-pre-wrap break-words">{m.content}</p>
                <p className={`mt-0.5 text-[10px] ${mine ? 'text-emerald-100' : 'text-slate-400'}`}>{fmtTime(m.created_at)}</p>
              </div>
            </div>
          )
        })}
      </div>
      {error && <div className="px-3"><ErrorBox error={error} /></div>}
      <form onSubmit={send} className="flex gap-2 border-t border-slate-100 p-3">
        <input className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder="Message your team… (AI-moderated)" maxLength={1000} />
        <button className="btn-primary px-3" disabled={sending || !text.trim()} aria-label="Send">{sending ? <Spinner /> : <Send size={16} />}</button>
      </form>
    </div>
  )
}

export default function SessionDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [s, setS] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [tips, setTips] = useState(null)

  const load = useCallback(() => api.session(id).then(setS).catch((e) => setError(e.message)), [id])
  useEffect(() => {
    load()
    api.tips(id).then(setTips).catch(() => {})
  }, [id, load])

  async function act(fn, confirmText) {
    if (confirmText && !window.confirm(confirmText)) return
    setBusy(true)
    setError('')
    try {
      await fn(id)
      await load()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (!s) return error ? <div className="mx-auto max-w-3xl px-4 py-10"><ErrorBox error={error} /></div> : <PageLoader />

  const started = new Date(s.starts_at) < new Date()
  const mapUrl = s.lat != null
    ? `https://www.google.com/maps/search/?api=1&query=${s.lat},${s.lng}`
    : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${s.location} ${s.city}`)}`

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <button onClick={() => navigate(-1)} className="mb-4 flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800"><ArrowLeft size={16} /> Back</button>
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-3">
          <div className="card overflow-hidden">
            <div className="bg-gradient-to-r from-brand-700 to-teal-600 p-6 text-white">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold uppercase tracking-wide text-emerald-100">{s.sport.icon} {s.sport.name}</p>
                  <h1 className="mt-1 text-2xl font-bold md:text-3xl">{s.title}</h1>
                  <p className="mt-1 text-sm text-emerald-100">Hosted by <Link className="underline" to={`/players/${s.host.id}`}>{s.host.name}</Link></p>
                </div>
                {s.status === 'cancelled' && <span className="chip bg-rose-500 text-white">Cancelled</span>}
              </div>
            </div>
            <div className="space-y-5 p-6">
              <div className="grid gap-3 text-sm sm:grid-cols-2">
                <p className="flex items-center gap-2"><CalendarDays size={17} className="text-brand-600" /> {fmtDateTime(s.starts_at)}</p>
                <p className="flex items-center gap-2"><Clock size={17} className="text-brand-600" /> {s.duration_minutes} minutes</p>
                <a href={mapUrl} target="_blank" rel="noreferrer" className="flex items-center gap-2 hover:text-brand-700 hover:underline">
                  <MapPin size={17} className="text-brand-600" /> {s.location}{s.city ? `, ${s.city}` : ''}
                </a>
                <p className="flex items-center gap-2"><Users size={17} className="text-brand-600" /> {s.joined_count}/{s.max_players} players · <SkillChip level={s.skill_level} /></p>
              </div>
              {s.description && <p className="whitespace-pre-line text-slate-600">{s.description}</p>}

              <ErrorBox error={error} />
              <div className="flex flex-wrap gap-2">
                {s.is_host ? (
                  s.status === 'open' && (
                    <>
                      <Link to={`/sessions/${s.id}/edit`} className="btn-secondary"><Pencil size={16} /> Edit</Link>
                      <button className="btn-danger" disabled={busy} onClick={() => act(api.cancelSession, 'Cancel this session for everyone?')}>Cancel session</button>
                    </>
                  )
                ) : s.is_joined ? (
                  <button className="btn-danger" disabled={busy || started} onClick={() => act(api.leave, 'Leave this session?')}>Leave session</button>
                ) : (
                  <button className="btn-primary px-6" disabled={busy || s.is_full || s.status !== 'open' || started} onClick={() => act(api.join)}>
                    {busy && <Spinner />} {s.status !== 'open' ? 'Cancelled' : started ? 'Already started' : s.is_full ? 'Session full' : `Join — ${s.spots_left} spot${s.spots_left > 1 ? 's' : ''} left`}
                  </button>
                )}
              </div>
            </div>
          </div>

          {tips && (
            <div className="card p-5">
              <h3 className="mb-3 flex items-center gap-2 font-semibold"><Lightbulb size={18} className="text-amber-500" /> AI pre-game tips <AiBadge source={tips.source} /></h3>
              <ul className="space-y-2 text-sm text-slate-600">
                {tips.tips.map((t, i) => <li key={i} className="flex gap-2"><span className="text-brand-600">✓</span>{t}</li>)}
              </ul>
            </div>
          )}

          <div className="card p-5">
            <h3 className="mb-3 font-semibold">Players ({s.participants.length})</h3>
            <div className="flex flex-wrap gap-3">
              {s.participants.map((p) => (
                <Link key={p.id} to={`/players/${p.id}`} className="flex items-center gap-2 rounded-xl border border-slate-200 py-1.5 pl-1.5 pr-3 text-sm hover:bg-slate-50">
                  <Avatar user={p} size="h-7 w-7 text-[10px]" /> {p.name}{p.id === s.host.id && <span className="chip bg-amber-100 text-amber-700">host</span>}
                </Link>
              ))}
            </div>
          </div>
        </div>

        <div className="lg:col-span-2">
          <Chat sessionId={s.id} canChat={s.is_joined || s.is_host} />
        </div>
      </div>
    </div>
  )
}
