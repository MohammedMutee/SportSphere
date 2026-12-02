import { Bot, Compass, MessagesSquare, Search, ShieldCheck, Sparkles, UsersRound, Wand2 } from 'lucide-react'
import { Link } from 'react-router-dom'

const FEATURES = [
  { icon: Compass, title: 'Discover nearby games', text: 'See sessions around you, sorted by distance, sport and time.' },
  { icon: Sparkles, title: 'AI "For You" picks', text: 'Recommendations based on your sports, skill level and location.' },
  { icon: Search, title: 'Search in plain English', text: '"Football tomorrow evening in Hyderabad" — AI understands it.' },
  { icon: UsersRound, title: 'AI Buddy Finder', text: 'Meet players who share your sports and skill level nearby.' },
  { icon: Wand2, title: 'One-click session listing', text: 'AI writes a catchy title and description for your game.' },
  { icon: MessagesSquare, title: 'Team chat + AI summary', text: 'Coordinate with players. Missed messages? Get a quick catch-up.' },
  { icon: ShieldCheck, title: 'AI-moderated chat', text: 'Abusive messages are blocked so the community stays friendly.' },
  { icon: Bot, title: 'SportBot assistant', text: 'Ask anything: open games, rules, warm-ups, how to host.' },
]

const SPORTS = ['⚽', '🏏', '🏸', '🏀', '🎾', '🏐', '🏓', '🏃', '🚴', '🏊']

export default function Landing() {
  return (
    <div>
      <section className="relative overflow-hidden bg-gradient-to-br from-brand-900 via-brand-700 to-teal-600 text-white">
        <div className="absolute inset-0 opacity-10 [background-image:radial-gradient(circle_at_1px_1px,white_1px,transparent_0)] [background-size:24px_24px]" />
        <div className="relative mx-auto max-w-6xl px-4 py-20 md:py-28">
          <span className="chip mb-5 bg-white/15 text-white"><Sparkles size={13} /> AI-powered community sports</span>
          <h1 className="max-w-3xl text-4xl font-extrabold leading-tight tracking-tight md:text-6xl">
            Find your game.<br />Find your team.<br /><span className="text-lime-300">Play locally.</span>
          </h1>
          <p className="mt-5 max-w-xl text-lg text-emerald-50/90">
            SportSphere connects sports lovers in your area. Discover sessions nearby, join in one tap, and organise matches with people who play like you.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/register" className="btn bg-white px-6 py-3 text-base text-brand-700 hover:bg-emerald-50">Get started — it's free</Link>
            <Link to="/login" className="btn border border-white/40 px-6 py-3 text-base text-white hover:bg-white/10">I have an account</Link>
          </div>
          <div className="mt-12 flex flex-wrap gap-3 text-3xl">
            {SPORTS.map((s) => <span key={s} className="rounded-2xl bg-white/10 p-2">{s}</span>)}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16">
        <h2 className="text-center text-3xl font-bold text-slate-900">Everything you need to get playing</h2>
        <p className="mx-auto mt-2 max-w-xl text-center text-slate-500">No more chasing WhatsApp groups and Excel sheets. One place for every local game.</p>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="card p-5">
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600"><Icon size={20} /></div>
              <h3 className="font-semibold text-slate-900">{title}</h3>
              <p className="mt-1 text-sm text-slate-500">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-20">
        <div className="card grid gap-6 p-8 md:grid-cols-3">
          {[
            ['1', 'Create your profile', 'Pick your sports, skill level and city.'],
            ['2', 'Discover or host', 'Join a nearby session or create your own in seconds.'],
            ['3', 'Play & connect', 'Chat with your team and meet new players.'],
          ].map(([n, t, d]) => (
            <div key={n} className="flex gap-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-600 font-bold text-white">{n}</div>
              <div><h3 className="font-semibold">{t}</h3><p className="text-sm text-slate-500">{d}</p></div>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
