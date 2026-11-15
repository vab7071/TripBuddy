import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api, { tokenStore } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(tokenStore.access || tokenStore.refresh))

  // On page load: if we have a token, fetch the profile to restore the session.
  useEffect(() => {
    let cancelled = false
    async function restore() {
      if (!tokenStore.access && !tokenStore.refresh) return
      try {
        const { data } = await api.get('/users/me/')
        if (!cancelled) setUser(data)
      } catch {
        tokenStore.clear()
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    restore()
    return () => { cancelled = true }
  }, [])

  // The API client fires this event when a refresh fails (session truly expired).
  useEffect(() => {
    const onLogout = () => setUser(null)
    window.addEventListener('tripbuddy:logout', onLogout)
    return () => window.removeEventListener('tripbuddy:logout', onLogout)
  }, [])

  const login = useCallback(async (email, password) => {
    const { data } = await api.post('/auth/login/', { email, password })
    tokenStore.set(data.access, data.refresh)
    setUser(data.user)
    return data.user
  }, [])

  const register = useCallback(async (form) => {
    const { data } = await api.post('/auth/register/', form)
    tokenStore.set(data.access, data.refresh)
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(async () => {
    try {
      if (tokenStore.refresh) await api.post('/auth/logout/', { refresh: tokenStore.refresh })
    } catch {
      // Even if the server call fails, the user must still be logged out locally.
    }
    tokenStore.clear()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, setUser, loading, login, register, logout }),
    [user, loading, login, register, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
