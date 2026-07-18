import axios from 'axios'

const BASE = import.meta.env.VITE_API_BASE_URL || '/api'

export const PIN_TOKEN_KEY = 'fh_pin_token'
export const USER_KEY = 'fh_user_key'
export const USER_NAME_KEY = 'fh_user_name'

const api = axios.create({ baseURL: BASE })

// Interceptor: agrega headers de autenticación en cada request.
api.interceptors.request.use((config) => {
  const pinToken = localStorage.getItem(PIN_TOKEN_KEY)
  const userKey = localStorage.getItem(USER_KEY)
  if (pinToken) config.headers['X-Site-Pin-Token'] = pinToken
  if (userKey) config.headers['X-User-Key'] = userKey
  return config
})

// Interceptor de respuesta: si el PIN o el usuario dejan de ser válidos, limpiar.
api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (error.response && error.response.status === 401) {
      // No borramos automáticamente para no crear loops; App maneja el redireccionamiento.
    }
    return Promise.reject(error)
  },
)

export default api
