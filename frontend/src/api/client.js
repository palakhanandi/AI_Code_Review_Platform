import axios from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL 

const api = axios.create({ baseURL: API_BASE_URL })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      sessionStorage.setItem(
        'auth_notice',
        'Your session is missing or expired. Sign in with GitHub to continue.',
      )
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export function extractErrorMessage(error) {
  return (
    error?.response?.data?.detail ||
    error?.message ||
    'Something went wrong. Please try again.'
  )
}

export default api
