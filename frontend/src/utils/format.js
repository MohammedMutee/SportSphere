// Dates come from the API in UTC ("...Z"); the browser shows them in local time.
export const fmtDate = (iso) =>
  new Date(iso).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })

export const fmtTime = (iso) => new Date(iso).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })

export const fmtDateTime = (iso) => `${fmtDate(iso)} · ${fmtTime(iso)}`

export function relativeDay(iso) {
  const d = new Date(iso)
  const today = new Date()
  const diff = Math.round((new Date(d.toDateString()) - new Date(today.toDateString())) / 86400000)
  if (diff === 0) return 'Today'
  if (diff === 1) return 'Tomorrow'
  if (diff > 1 && diff < 7) return d.toLocaleDateString(undefined, { weekday: 'long' })
  return fmtDate(iso)
}

// <input type="datetime-local"> value <-> UTC ISO
export const localInputToISO = (v) => (v ? new Date(v).toISOString() : '')
export function isoToLocalInput(iso) {
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function getLocation() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error('Location is not supported by this browser'))
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ lat: +p.coords.latitude.toFixed(5), lng: +p.coords.longitude.toFixed(5) }),
      () => reject(new Error('Location permission denied')),
      { timeout: 10000 },
    )
  })
}

export const initials = (name = '?') =>
  name.split(' ').filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join('')

const AVATAR_COLORS = ['bg-emerald-500', 'bg-sky-500', 'bg-violet-500', 'bg-amber-500', 'bg-rose-500', 'bg-teal-500', 'bg-indigo-500']
export const avatarColor = (id = 0) => AVATAR_COLORS[id % AVATAR_COLORS.length]

export const SKILLS = ['beginner', 'intermediate', 'advanced']
export const cap = (s = '') => s.charAt(0).toUpperCase() + s.slice(1)
