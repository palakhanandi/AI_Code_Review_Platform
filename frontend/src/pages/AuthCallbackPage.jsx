import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { LoadingState, ErrorBanner } from '../components/StateViews'
import { useAuth } from '../context/AuthContext'

export default function AuthCallbackPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { setToken } = useAuth()
  const [error, setError] = useState(null)
  const handled = useRef(false)

  useEffect(() => {
    if (handled.current) return
    handled.current = true

    const token = searchParams.get('token')
    if (!token) {
      setError('No authentication token was returned by the server.')
      return
    }
    setToken(token)
      .then(() => navigate('/dashboard', { replace: true }))
      .catch(() => setError('Failed to complete sign-in. Please try again.'))
  }, [searchParams, navigate, setToken])

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center px-6">
        <div className="max-w-md w-full space-y-4">
          <ErrorBanner message={error} />
          <button className="btn-primary w-full justify-center" onClick={() => navigate('/')}>
            Back to home
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex items-center justify-center">
      <LoadingState label="Completing sign-in…" />
    </div>
  )
}
