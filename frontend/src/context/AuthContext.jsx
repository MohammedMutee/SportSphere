import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, tokenStore } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())

  useEffect(() => {
    if (!tokenStore.get()) return
    api.me().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const onLogout = () => setUser(null)
    window.addEventListener('ss:logout', onLogout)
    return () => window.removeEventListener('ss:logout', onLogout)
  }, [])

  const handleAuth = useCallback((data) => {
    tokenStore.set(data.token)
    setUser(data.user)
    return data.user
  }, [])

  const value = {
    user,
    loading,
    setUser,
    login: async (email, password) => handleAuth(await api.login({ email, password })),
    register: async (name, email, password) => handleAuth(await api.register({ name, email, password })),
    logout: () => {
      tokenStore.clear()
      setUser(null)
    },
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext)
