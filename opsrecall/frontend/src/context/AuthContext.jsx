import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import * as api from '../services/api'

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!api.tokenStore.get())

  useEffect(() => {
    if (!api.tokenStore.get()) return
    api.getMe().then(setUser).catch(() => api.tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const onUnauth = () => setUser(null)
    window.addEventListener('opsrecall:unauthorized', onUnauth)
    return () => window.removeEventListener('opsrecall:unauthorized', onUnauth)
  }, [])

  const accept = useCallback(async (tokenResponse) => {
    api.tokenStore.set(tokenResponse.access_token)
    setUser(await api.getMe())
  }, [])

  const value = useMemo(() => ({
    user, loading,
    login: async (email, password) => accept(await api.login(email, password)),
    register: async (payload) => accept(await api.register(payload)),
    logout: () => { api.tokenStore.clear(); setUser(null) },
  }), [user, loading, accept])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
