
import { useEffect, useState } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { ChevronLeft, Sparkles, Loader2 } from 'lucide-react'
import { githubApi, reviewApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, ErrorBanner } from '../components/StateViews'

export default function CodeReviewPage() {
  const { owner, repo, number } = useParams()
  const [pr, setPr] = useState(null)
  const [error, setError] = useState(null)
  const [running, setRunning] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    let cancelled = false

    setPr(null)
    setError(null)

    if (!owner || !repo || !number) {
      setError('Missing repository or pull request information.')
      return
    }

    githubApi
      .getPullRequest(owner, repo, number)
      .then(({ data }) => {
        if (!cancelled) setPr(data)
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err))
      })

    return () => {
      cancelled = true
    }
  }, [owner, repo, number])

  const startReview = async () => {
    setRunning(true)
    setError(null)

    try {
      const { data } = await reviewApi.runReview(
        owner,
        repo,
        Number(number)
      )

      toast.success('Review complete')

      navigate(`/review/${data.id}`)
    } catch (err) {
      setError(extractErrorMessage(err))
      toast.error('Review failed')
    } finally {
      setRunning(false)
    }
  }

  const files = Array.isArray(pr?.files) ? pr.files : []
  const fileCount = pr?.changed_files ?? files.length

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <Link
        to={`/repositories/${owner}/${repo}/pulls`}
        className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 mb-4"
      >
        <ChevronLeft className="w-4 h-4" />
        Back to pull requests
      </Link>

      {error && <ErrorBanner message={error} />}

      {!pr && !error && (
        <LoadingState label="Loading pull request details…" />
      )}

      {pr && (
        <div className="card p-6">
          <h1 className="text-xl font-bold text-slate-800 dark:text-slate-100 mb-1">
            #{pr.number} {pr.title}
          </h1>

          <p className="text-sm text-slate-500 dark:text-slate-400 mb-4">
            by {pr.author} &middot; {pr.head_branch} → {pr.base_branch}
            {' '}&middot; {fileCount} file(s) changed
          </p>

          {pr.description && (
            <div className="mb-5 p-4 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-sm text-slate-600 dark:text-slate-300 whitespace-pre-wrap">
              {pr.description}
            </div>
          )}

          <div className="mb-6">
            <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200 mb-2">
              Changed files
            </h2>

            {files.length > 0 ? (
              <ul className="text-sm text-slate-500 dark:text-slate-400 space-y-1 max-h-48 overflow-y-auto">
                {files.map((f) => (
                  <li
                    key={f.filename}
                    className="flex justify-between font-mono text-xs"
                  >
                    <span className="truncate">{f.filename}</span>

                    <span className="flex-shrink-0 ml-3">
                      <span className="text-green-600">
                        +{f.additions ?? 0}
                      </span>{' '}
                      <span className="text-red-500">
                        -{f.deletions ?? 0}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-400">
                Changed-file details are not available yet.
              </p>
            )}
          </div>

          <button
            onClick={startReview}
            disabled={running}
            className="btn-primary w-full justify-center py-3"
          >
            {running ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}

            {running
              ? 'Running hybrid AI analysis…'
              : 'Run AI Code Review'}
          </button>

          <p className="text-xs text-slate-400 mt-2 text-center">
            This runs both the CodeBERT bug-prediction model and Gemini's contextual review.
          </p>
        </div>
      )}
    </div>
  )
}
