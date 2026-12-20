import axios from 'axios'

// All calls go through the backend; no third-party credentials exist in the browser.
export const api = axios.create({ baseURL: '/api/v1', timeout: 15000 })

// Token lives in sessionStorage (cleared when the tab closes). Trade-off: readable by injected scripts (XSS);
// a hardened deployment can move to an httpOnly cookie. Revisit before production.
const KEY = 'opsrecall.token'
export const tokenStore = {
  get: () => sessionStorage.getItem(KEY),
  set: (t) => sessionStorage.setItem(KEY, t),
  clear: () => sessionStorage.removeItem(KEY),
}

api.interceptors.request.use((config) => {
  const t = tokenStore.get()
  if (t) config.headers.Authorization = `Bearer ${t}`
  return config
})

api.interceptors.response.use(
  (r) => r,
  (error) => {
    const isAuthCall = error.config?.url?.startsWith('/auth/login') || error.config?.url?.startsWith('/auth/register')
    if (error.response?.status === 401 && !isAuthCall) {
      tokenStore.clear()
      window.dispatchEvent(new Event('opsrecall:unauthorized'))
    }
    return Promise.reject(error)
  },
)

// Turns FastAPI error bodies ({detail: string | [{loc,msg}]}) into one readable line.
export function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
  const d = error?.response?.data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d) && d.length) return d.map((e) => e.msg?.replace(/^Value error, /, '')).join('; ')
  if (error?.response?.status === 429) return 'Too many attempts. Please wait a minute and try again.'
  if (!error?.response) return 'Cannot reach the OpsRecall API.'
  return fallback
}

export const login = (email, password) => api.post('/auth/login', { email, password }).then((r) => r.data)
export const register = (payload) => api.post('/auth/register', payload).then((r) => r.data)
export const getMe = () => api.get('/auth/me').then((r) => r.data)
export const getLiveness = () => api.get('/health').then((r) => r.data)
export const getIntegrations = () => api.get('/health/integrations').then((r) => r.data)
