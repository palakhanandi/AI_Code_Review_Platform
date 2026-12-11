
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  History,
  ShieldAlert,
  Search,
  Trash2,
  X,
  RefreshCw,
  FileSearch,
} from 'lucide-react'

import { reviewApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import {
  LoadingState,
  EmptyState,
  ErrorBanner,
} from '../components/StateViews'

const STATUS_STYLES = {
  completed:
    'bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300',
  running:
    'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
  failed:
    'bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300',
  pending:
    'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
}

export default function ReviewHistoryPage() {
  const [history, setHistory] = useState(null)
  const [search, setSearch] = useState('')
  const [error, setError] = useState(null)
  const [deleteError, setDeleteError] = useState(null)
  const [deletingId, setDeletingId] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  const loadHistory = async () => {
    try {
      setError(null)
      const { data } = await reviewApi.getHistory()
      setHistory(data)
    } catch (err) {
      setError(extractErrorMessage(err))
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  const filteredHistory = useMemo(() => {
    if (!history) return []

    const query = search.trim().toLowerCase()

    if (!query) return history

    return history.filter((review) => {
      const searchableText = [
        review.repository_full_name,
        review.pr_number,
        review.pr_title,
        review.status,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()

      return searchableText.includes(query)
    })
  }, [history, search])

  const handleDelete = async (event, review) => {
    event.preventDefault()
    event.stopPropagation()

    const confirmed = window.confirm(
      `Delete this review?\n\n${review.repository_full_name} #${review.pr_number}\n\nThis action cannot be undone.`
    )

    if (!confirmed) return

    try {
      setDeletingId(review.id)
      setDeleteError(null)

      await reviewApi.deleteHistory(review.id)

      setHistory((previous) =>
        previous.filter((item) => item.id !== review.id)
      )
    } catch (err) {
      setDeleteError(extractErrorMessage(err))
    } finally {
      setDeletingId(null)
    }
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    await loadHistory()
    setRefreshing(false)
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 p-5 md:p-8">
      <div className="max-w-6xl mx-auto">

        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
          <div>
            <div className="flex items-center gap-2 text-xs text-slate-400 mb-2">
              <span>Dashboard</span>
              <span>/</span>
              <span className="text-brand-500">Review History</span>
            </div>

            <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
              Review History
            </h1>

            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              View, search and manage your previous code reviews.
            </p>
          </div>

          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-sm font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50 transition"
          >
            <RefreshCw
              size={15}
              className={refreshing ? 'animate-spin' : ''}
            />
            Refresh
          </button>
        </div>

        {/* Search and count */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 mb-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">

            <div className="relative flex-1 max-w-xl">
              <Search
                size={17}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              />

              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search repository, PR title or status..."
                className="w-full pl-10 pr-10 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-sm text-slate-800 dark:text-slate-200 placeholder:text-slate-400 outline-none focus:ring-2 focus:ring-brand-500/30 focus:border-brand-500"
              />

              {search && (
                <button
                  onClick={() => setSearch('')}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-white"
                  title="Clear search"
                >
                  <X size={16} />
                </button>
              )}
            </div>

            {history && (
              <p className="text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap">
                Showing {filteredHistory.length} of {history.length} reviews
              </p>
            )}
          </div>
        </div>

        {/* Errors */}
        {error && <ErrorBanner message={error} />}

        {deleteError && (
          <div className="flex items-center justify-between gap-3 p-3 mb-4 rounded-lg border border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-950/30 text-sm text-red-700 dark:text-red-300">
            <span>{deleteError}</span>
            <button onClick={() => setDeleteError(null)}>
              <X size={16} />
            </button>
          </div>
        )}

        {/* Loading */}
        {!history && !error && (
          <LoadingState label="Loading review history..." />
        )}

        {/* Empty history */}
        {history && history.length === 0 && (
          <EmptyState
            title="No reviews yet"
            description="Run your first review from the Repositories page."
            icon={History}
          />
        )}

        {/* No search results */}
        {history && history.length > 0 && filteredHistory.length === 0 && (
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl py-14 text-center">
            <FileSearch
              size={32}
              className="mx-auto text-slate-400 mb-3"
            />
            <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              No matching reviews found
            </h3>
            <p className="text-xs text-slate-500 mt-1">
              Try another repository name or PR title.
            </p>
            <button
              onClick={() => setSearch('')}
              className="mt-4 text-sm text-brand-600 dark:text-brand-400 font-medium hover:underline"
            >
              Clear search
            </button>
          </div>
        )}

        {/* Review list */}
        {filteredHistory.length > 0 && (
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">

            <div className="hidden sm:grid grid-cols-[1fr_100px_110px_60px] gap-4 px-5 py-3 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-xs font-semibold text-slate-500 dark:text-slate-400">
              <span>REPOSITORY / PULL REQUEST</span>
              <span className="text-center">SCORE</span>
              <span className="text-center">STATUS</span>
              <span className="text-center">ACTION</span>
            </div>

            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {filteredHistory.map((h) => (
                <div
                  key={h.id}
                  className="grid grid-cols-1 sm:grid-cols-[1fr_100px_110px_60px] gap-3 sm:gap-4 items-center px-5 py-4 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition"
                >
                  <Link
                    to={`/review/${h.id}`}
                    className="min-w-0 group"
                  >
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-sm text-slate-800 dark:text-slate-100 truncate group-hover:text-brand-600 dark:group-hover:text-brand-400">
                        {h.repository_full_name} #{h.pr_number}
                      </p>

                      {h.vulnerable_probability >= 0.65 && (
                        <ShieldAlert
                          size={15}
                          className="text-red-500 shrink-0"
                          title="High risk"
                        />
                      )}
                    </div>

                    <p className="text-xs text-slate-500 dark:text-slate-400 truncate mt-1">
                      {h.pr_title || 'No pull request title'}
                    </p>
                  </Link>

                  <div className="flex sm:justify-center items-center gap-2">
                    <span className="sm:hidden text-xs text-slate-400">
                      Score:
                    </span>
                    <span className="text-sm font-medium text-slate-600 dark:text-slate-300">
                      {h.overall_score !== null && h.overall_score !== undefined
                        ? `${h.overall_score}/100`
                        : '—'}
                    </span>
                  </div>

                  <div className="sm:text-center">
                    <span className="sm:hidden text-xs text-slate-400 mr-2">
                      Status:
                    </span>
                    <span
                      className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold capitalize ${
                        STATUS_STYLES[h.status] || STATUS_STYLES.pending
                      }`}
                    >
                      {h.status || 'pending'}
                    </span>
                  </div>

                  <div className="flex sm:justify-center">
                    <button
                      onClick={(event) => handleDelete(event, h)}
                      disabled={deletingId === h.id}
                      title="Delete review"
                      aria-label={`Delete review ${h.id}`}
                      className="p-2 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/30 disabled:opacity-40 transition"
                    >
                      {deletingId === h.id ? (
                        <RefreshCw size={16} className="animate-spin" />
                      ) : (
                        <Trash2 size={16} />
                      )}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </div>
  )
}
