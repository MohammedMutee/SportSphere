import { Bot, Send, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import { Spinner } from './ui'

const SUGGESTIONS = ['Any games this weekend?', 'How do I host a session?', 'Warm-up tips for football', 'Find me a badminton partner']

// Turns **bold** into <strong> and keeps line breaks. Tiny, safe (no HTML injection).
function RichText({ text }) {
  return text.split('\n').map((line, i) => (
    <p key={i} className="min-h-[0.5rem]">
      {line.split(/(\*\*[^*]+\*\*)/g).map((part, j) =>
        part.startsWith('**') && part.endsWith('**') ? <strong key={j}>{part.slice(2, -2)}</strong> : part,
      )}
    </p>
  ))
}

export default function SportBot() {
  const [open, setOpen] = useState(false)
  const [messages, setMessages] = useState([
    { role: 'assistant', content: "Hi! I'm **SportBot** 🤖 — ask me about games near you, hosting a session, or sports tips." },
  ])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [source, setSource] = useState(null)
  const endRef = useRef(null)

  useEffect(() => endRef.current?.scrollIntoView({ behavior: 'smooth' }), [messages, open])

  async function send(text) {
    const content = (text ?? input).trim()
    if (!content || busy) return
    const next = [...messages, { role: 'user', content }]
    setMessages(next)
    setInput('')
    setBusy(true)
    try {
      // the greeting is UI-only; the API expects the conversation to start with the user
      const res = await api.sportbot(next.slice(1))
      setSource(res.source)
      setMessages([...next, { role: 'assistant', content: res.reply }])
    } catch (e) {
      setMessages([...next, { role: 'assistant', content: `⚠️ ${e.message}` }])
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      {open && (
        <div className="fixed bottom-24 right-4 z-40 flex h-[32rem] max-h-[75vh] w-[22rem] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
          <div className="flex items-center justify-between bg-gradient-to-r from-violet-600 to-fuchsia-600 px-4 py-3 text-white">
            <div className="flex items-center gap-2 font-semibold">
              <Bot size={20} /> SportBot
              {source && <span className="rounded-full bg-white/20 px-2 text-[10px] font-medium">{source === 'rules' ? 'offline mode' : 'AI'}</span>}
            </div>
            <button onClick={() => setOpen(false)} aria-label="Close"><X size={18} /></button>
          </div>
          <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-3 text-sm">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] space-y-1 rounded-2xl px-3 py-2 ${m.role === 'user' ? 'bg-violet-600 text-white' : 'border border-slate-200 bg-white'}`}>
                  <RichText text={m.content} />
                </div>
              </div>
            ))}
            {busy && <div className="flex items-center gap-2 text-slate-400"><Spinner /> thinking…</div>}
            {messages.length === 1 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {SUGGESTIONS.map((s) => (
                  <button key={s} className="chip border border-violet-200 bg-white py-1 text-violet-700 hover:bg-violet-50" onClick={() => send(s)}>{s}</button>
                ))}
              </div>
            )}
            <div ref={endRef} />
          </div>
          <form className="flex gap-2 border-t border-slate-200 p-2" onSubmit={(e) => { e.preventDefault(); send() }}>
            <input className="input" placeholder="Ask SportBot…" value={input} onChange={(e) => setInput(e.target.value)} maxLength={500} />
            <button className="btn-ai px-3" disabled={busy || !input.trim()} aria-label="Send"><Send size={16} /></button>
          </form>
        </div>
      )}
      <button
        onClick={() => setOpen(!open)}
        className="fixed bottom-5 right-4 z-40 flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-violet-600 to-fuchsia-600 text-white shadow-lg transition hover:scale-105"
        aria-label="Open SportBot"
        title="SportBot AI assistant"
      >
        {open ? <X /> : <Bot size={26} />}
      </button>
    </>
  )
}
