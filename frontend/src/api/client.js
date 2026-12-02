// Tier 1 -> Tier 2: every call from the browser goes to the Flask API. Never to the database.
const BASE = import.meta.env.VITE_API_URL || '/api'

export const tokenStore = {
  get: () => localStorage.getItem('ss_token'),
  set: (t) => localStorage.setItem('ss_token', t),
  clear: () => localStorage.removeItem('ss_token'),
}

async function request(path, { method = 'GET', body, params } = {}) {
  let url = BASE + path
  if (params) {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))
    if ([...qs].length) url += '?' + qs
  }
  const headers = { 'Content-Type': 'application/json' }
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`

  let res
  try {
    res = await fetch(url, { method, headers, body: body ? JSON.stringify(body) : undefined })
  } catch {
    throw new Error('Cannot reach the server. If it was asleep (free hosting), wait a few seconds and retry.')
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401 && token) {
      tokenStore.clear()
      window.dispatchEvent(new Event('ss:logout'))
    }
    throw new Error(data.error || `Request failed (${res.status})`)
  }
  return data
}

export const api = {
  // auth
  register: (b) => request('/auth/register', { method: 'POST', body: b }),
  login: (b) => request('/auth/login', { method: 'POST', body: b }),
  me: () => request('/auth/me'),
  // users
  updateMe: (b) => request('/users/me', { method: 'PUT', body: b }),
  mySessions: () => request('/users/me/sessions'),
  user: (id) => request(`/users/${id}`),
  // sports
  sports: () => request('/sports'),
  // sessions
  sessions: (params) => request('/sessions', { params }),
  session: (id) => request(`/sessions/${id}`),
  createSession: (b) => request('/sessions', { method: 'POST', body: b }),
  updateSession: (id, b) => request(`/sessions/${id}`, { method: 'PUT', body: b }),
  cancelSession: (id) => request(`/sessions/${id}/cancel`, { method: 'POST' }),
  join: (id) => request(`/sessions/${id}/join`, { method: 'POST' }),
  leave: (id) => request(`/sessions/${id}/leave`, { method: 'POST' }),
  // chat
  messages: (id, afterId) => request(`/sessions/${id}/messages`, { params: { after_id: afterId } }),
  sendMessage: (id, content) => request(`/sessions/${id}/messages`, { method: 'POST', body: { content } }),
  // AI
  recommendations: (params) => request('/ai/recommendations', { params }),
  buddies: () => request('/ai/buddies'),
  aiSearch: (b) => request('/ai/search', { method: 'POST', body: b }),
  generateSession: (b) => request('/ai/generate-session', { method: 'POST', body: b }),
  aiBio: (notes) => request('/ai/bio', { method: 'POST', body: { notes } }),
  sportbot: (messages) => request('/ai/chat', { method: 'POST', body: { messages } }),
  chatSummary: (id) => request(`/ai/sessions/${id}/summary`),
  tips: (id) => request(`/ai/sessions/${id}/tips`),
}
