import { Github } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function LoginPage() {
  const { login } = useAuth()
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 px-6">
      <div className="card p-8 max-w-sm w-full text-center">
        <h1 className="text-xl font-bold text-slate-800 dark:text-slate-100 mb-2">Sign in required</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
          Please sign in with GitHub to access your dashboard.
        </p>
        <button onClick={login} className="btn-primary w-full justify-center">
          <Github className="w-4 h-4" /> Sign in with GitHub
        </button>
      </div>
    </div>
  )
}
