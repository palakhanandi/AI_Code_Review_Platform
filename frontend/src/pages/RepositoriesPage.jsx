
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Lock, Star, ArrowRight, Search, FolderGit2 } from 'lucide-react'
import { githubApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, EmptyState, ErrorBanner } from '../components/StateViews'

export default function RepositoriesPage() {
  const [repos, setRepos] = useState(null)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    githubApi
      .listRepos()
      .then(({ data }) => setRepos(data))
      .catch((err) => setError(extractErrorMessage(err)))
  }, [])

  const filtered = repos?.filter((r) =>
    (r.full_name || '').toLowerCase().includes(query.toLowerCase())
  )

  const openRepository = (repository) => {
    if (!repository.full_name || !repository.full_name.includes('/')) {
      setError('Invalid repository information. Please refresh your repositories.')
      return
    }

    const [owner, repoName] = repository.full_name.split('/')

    if (!owner || !repoName) {
      setError('Repository owner or name is missing.')
      return
    }

    navigate(
      `/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repoName)}/pulls`
    )
  }

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100 mb-1">
        Select a Repository
      </h1>

      <p className="text-slate-500 dark:text-slate-400 text-sm mb-6">
        Choose a repository to browse its open pull requests for review.
      </p>

      {error && <ErrorBanner message={error} />}

      {!repos && !error && (
        <LoadingState label="Fetching your repositories from GitHub…" />
      )}

      {repos && (
        <>
          <div className="relative mb-4">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />

            <input
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-sm"
              placeholder="Search repositories…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>

          {filtered.length === 0 ? (
            <EmptyState
              title="No repositories found"
              description="Try a different search, or make sure you've granted access to your repositories during GitHub sign-in."
              icon={FolderGit2}
            />
          ) : (
            <div className="card divide-y divide-slate-200 dark:divide-slate-800">
              {filtered.map((repo) => (
                <button
                  key={repo.id}
                  onClick={() => openRepository(repo)}
                  className="w-full flex items-center justify-between px-5 py-4 text-left hover:bg-slate-50 dark:hover:bg-slate-800/60"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-slate-800 dark:text-slate-100 truncate">
                        {repo.full_name}
                      </p>

                      {repo.private && (
                        <Lock className="w-3.5 h-3.5 text-slate-400" />
                      )}
                    </div>

                    {repo.description && (
                      <p className="text-sm text-slate-500 dark:text-slate-400 truncate mt-0.5">
                        {repo.description}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center gap-4 flex-shrink-0 ml-4 text-slate-400">
                    <span className="flex items-center gap-1 text-sm">
                      <Star className="w-3.5 h-3.5" />
                      {repo.stargazers_count ?? 0}
                    </span>

                    <ArrowRight className="w-4 h-4" />
                  </div>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
