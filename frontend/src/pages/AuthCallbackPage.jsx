
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function AuthCallback() {
  const { setToken } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')

  useEffect(() => {
    const handleCallback = async () => {
      const params = new URLSearchParams(window.location.search)
      const token = params.get('token')

      if (!token) {
        setError('GitHub authentication token is missing.')
        return
      }

      try {
        await setToken(token)
        window.history.replaceState({}, document.title, '/auth/callback')
        navigate('/dashboard', { replace: true })
      } catch {
        setError('Authentication failed. Please try again.')
      }
    }

    handleCallback()
  }, [setToken, navigate])

  if (error) return <p>{error}</p>

  return <p>Completing GitHub sign-in...</p>
}

}
