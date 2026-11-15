import axios from 'axios'

const ACCESS_KEY = 'tripbuddy_access'
const REFRESH_KEY = 'tripbuddy_refresh'

export const tokenStore = {
  get access() { return localStorage.getItem(ACCESS_KEY) },
  get refresh() { return localStorage.getItem(REFRESH_KEY) },
  set(access, refresh) {
    if (access) localStorage.setItem(ACCESS_KEY, access)
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

const api = axios.create({ baseURL: '/api' })

// 1) Attach the access token to every outgoing request.
api.interceptors.request.use((config) => {
  const token = tokenStore.access
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 2) If the server says 401, try ONE silent token refresh, then repeat the request.
let refreshing = null

async function refreshAccessToken() {
  const refresh = tokenStore.refresh
  if (!refresh) throw new Error('No refresh token')
  // Plain axios (not `api`) so this call does not trigger the interceptor again.
  const { data } = await axios.post('/api/auth/refresh/', { refresh })
  tokenStore.set(data.access, data.refresh)
  return data.access
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const isAuthCall = original?.url?.includes('/auth/')
    if (error.response?.status === 401 && !original._retried && !isAuthCall && tokenStore.refresh) {
      original._retried = true
      try {
        // Several requests may fail together; they all share one refresh call.
        refreshing = refreshing || refreshAccessToken().finally(() => { refreshing = null })
        const newAccess = await refreshing
        original.headers.Authorization = `Bearer ${newAccess}`
        return api(original)
      } catch {
        tokenStore.clear()
        window.dispatchEvent(new Event('tripbuddy:logout'))
      }
    }
    return Promise.reject(error)
  },
)

// Turns any API error into one readable message for the UI.
export function errorMessage(error) {
  const data = error.response?.data
  if (!data) return 'Cannot reach the server. Please check your connection.'
  if (typeof data === 'string') return 'Something went wrong. Please try again.'
  if (data.detail) return data.detail
  const first = Object.entries(data)[0]
  if (first) {
    const [field, msg] = first
    const text = Array.isArray(msg) ? msg[0] : String(msg)
    return field === 'non_field_errors' ? text : `${field.replace(/_/g, ' ')}: ${text}`
  }
  return 'Something went wrong. Please try again.'
}

export default api
