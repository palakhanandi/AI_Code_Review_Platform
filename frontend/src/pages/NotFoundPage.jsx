import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center text-center px-6">
      <h1 className="text-6xl font-extrabold text-brand-600 mb-2">404</h1>
      <p className="text-slate-500 dark:text-slate-400 mb-6">Page not found.</p>
      <Link to="/" className="btn-primary">
        Back to home
      </Link>
    </div>
  )
}
