import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { GitPullRequest, ShieldAlert, TrendingUp, ArrowRight } from 'lucide-react'
import { reviewApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, EmptyState, ErrorBanner } from '../components/StateViews'
import { useAuth } from '../context/AuthContext'

function StatCard({ icon: Icon, label, value, hint }) {
  return (
    <div className="card p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-slate-500 dark:text-slate-400">{label}</span>
        <Icon className="w-5 h-5 text-brand-600" />
      </div>
      <p className="text-2xl font-bold text-slate-800 dark:text-slate-100">{value}</p>
      {hint && <p className="text-xs text-slate-400 mt-1">{hint}</p>}
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [history, setHistory] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    reviewApi
      .getHistory()
      .then(({ data }) => setHistory(data))
      .catch((err) => setError(extractErrorMessage(err)))
  }, [])

  const completed = history?.filter((h) => h.status === 'completed') ?? []
  const avgScore = completed.length
    ? Math.round(completed.reduce((s, h) => s + (h.overall_score ?? 0), 0) / completed.length)
    : null
  const highRiskCount = completed.filter((h) => (h.vulnerable_probability ?? 0) >= 0.65).length

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100">
            Welcome back, {user?.username}
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
            Here's an overview of your recent AI code reviews.
          </p>
        </div>
        <Link to="/start-review" className="btn-primary">
  Start New Review <ArrowRight className="w-4 h-4" />
</Link>
      </div>

      {error && <ErrorBanner message={error} />}

      {!history && !error && <LoadingState label="Loading your review history…" />}

      {history && (
        <>
          <div className="grid sm:grid-cols-3 gap-4 mb-8">
            <StatCard icon={GitPullRequest} label="Total Reviews" value={history.length} />
            <StatCard
              icon={TrendingUp}
              label="Avg. AI Quality Score"
              value={avgScore !== null ? `${avgScore}/100` : '—'}
              hint="Based on Gemini's overall_score"
            />
            <StatCard
              icon={ShieldAlert}
              label="High-Risk PRs Flagged"
              value={highRiskCount}
              hint="CodeBERT probability ≥ 0.65"
            />
          </div>

          <div className="card">
            <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
              <h2 className="font-semibold text-slate-800 dark:text-slate-100">Recent Reviews</h2>
            </div>
            {history.length === 0 ? (
              <EmptyState
                title="No reviews yet"
                description="Pick a repository and pull request to run your first AI code review."
                icon={GitPullRequest}
              />
            ) : (
              <div className="divide-y divide-slate-200 dark:divide-slate-800">
                {history.slice(0, 8).map((h) => (
                  <Link
                    key={h.id}
                    to={`/review/${h.id}`}
                    className="flex items-center justify-between px-5 py-4 hover:bg-slate-50 dark:hover:bg-slate-800/60"
                  >
                    <div className="min-w-0">
                      <p className="font-medium text-slate-800 dark:text-slate-100 truncate">
                        {h.repository_full_name} #{h.pr_number}
                      </p>
                      <p className="text-sm text-slate-500 dark:text-slate-400 truncate">{h.pr_title}</p>
                    </div>
                    <span className="text-sm text-slate-400 flex-shrink-0 ml-4">
                      {h.overall_score !== null ? `${h.overall_score}/100` : h.status}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
