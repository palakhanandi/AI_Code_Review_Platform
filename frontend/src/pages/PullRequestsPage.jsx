
import { useEffect, useState } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import { ChevronLeft, GitPullRequest, Plus, Minus, Files } from 'lucide-react'
import { githubApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, EmptyState, ErrorBanner } from '../components/StateViews'

export default function PullRequestsPage() {
  const { owner, repo } = useParams()
  const [prs, setPrs] = useState(null)
  const [error, setError] = useState(null)
  const navigate = useNavigate()

  useEffect(() => {
    let cancelled = false

    if (!owner || !repo || owner === 'undefined' || repo === 'undefined') {
      setError('Repository owner or name is missing. Please go back and select a repository again.')
      setPrs(null)
      return
    }

    setPrs(null)
    setError(null)

    githubApi
      .listPullRequests(owner, repo)
      .then(({ data }) => {
        if (!cancelled) setPrs(data)
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err))
      })

    return () => {
      cancelled = true
    }
  }, [owner, repo])

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <Link
        to="/repositories"
        className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 mb-4"
      >
        <ChevronLeft className="w-4 h-4" /> Back to repositories
      </Link>

      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">
        {owner}/{repo}
      </h1>

      <p className="text-slate-500 dark:text-slate-400 text-sm mb-6">
        Select an open pull request to review.
      </p>

      {error && <ErrorBanner message={error} />}

      {!prs && !error && <LoadingState label="Fetching pull requests…" />}

      {prs && prs.length === 0 && (
        <EmptyState
          title="No open pull requests"
          description="This repository has no open PRs right now. Open one on GitHub, then come back here."
          icon={GitPullRequest}
        />
      )}

      {prs && prs.length > 0 && (
        <div className="card divide-y divide-slate-200 dark:divide-slate-800">
          {prs.map((pr) => (
            <button
              key={pr.number}
              onClick={() =>
                navigate(`/repositories/${owner}/${repo}/pulls/${pr.number}`)
              }
              className="w-full flex items-center justify-between px-5 py-4 text-left hover:bg-slate-50 dark:hover:bg-slate-800/60"
            >
              <div className="min-w-0 flex items-start gap-3">
                <GitPullRequest className="w-4 h-4 text-brand-600 mt-1 flex-shrink-0" />

                <div className="min-w-0">
                  <p className="font-medium text-slate-800 dark:text-slate-100 truncate">
                    #{pr.number} {pr.title}
                  </p>

                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    by {pr.author} &middot; {pr.head_branch} → {pr.base_branch}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 flex-shrink-0 ml-4 text-sm text-slate-400">
                <span className="flex items-center gap-1">
                  <Files className="w-3.5 h-3.5" /> {pr.changed_files}
                </span>

                <span className="flex items-center gap-1 text-green-600">
                  <Plus className="w-3.5 h-3.5" /> {pr.additions}
                </span>

                <span className="flex items-center gap-1 text-red-500">
                  <Minus className="w-3.5 h-3.5" /> {pr.deletions}
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
