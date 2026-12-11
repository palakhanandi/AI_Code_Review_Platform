import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  ChevronLeft,
  ShieldAlert,
  ShieldCheck,
  Download,
  Cpu,
  Sparkles,
  AlertTriangle,
} from 'lucide-react'
import { reviewApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, EmptyState, ErrorBanner } from '../components/StateViews'
import SeverityBadge from '../components/SeverityBadge'
import SourceBadge from '../components/SourceBadge'

function ScoreRing({ score }) {
  if (score === null || score === undefined) {
    return <div className="text-sm text-slate-400">No score available</div>
  }
  const color = score >= 80 ? 'text-green-500' : score >= 60 ? 'text-amber-500' : 'text-red-500'
  return (
    <div className="flex items-center gap-3">
      <div className={`text-4xl font-extrabold ${color}`}>{score}</div>
      <div className="text-sm text-slate-500 dark:text-slate-400">/ 100<br />overall score</div>
    </div>
  )
}

export default function ReviewResultsPage() {
  const { sessionId } = useParams()
  const [review, setReview] = useState(null)
  const [error, setError] = useState(null)
  const [activeIssue, setActiveIssue] = useState(null)

  useEffect(() => {
    reviewApi
      .getReview(sessionId)
      .then(({ data }) => setReview(data))
      .catch((err) => setError(extractErrorMessage(err)))
  }, [sessionId])

  if (error) {
    return (
      <div className="p-8 max-w-4xl mx-auto">
        <ErrorBanner message={error} />
      </div>
    )
  }

  if (!review) {
    return <LoadingState label="Loading review results…" />
  }

  const isVulnerable = review.codebert.predicted_label === 'vulnerable'
  const isDemoModel = review.codebert.model_source === 'demo_fallback'

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <Link to="/history" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 mb-4">
        <ChevronLeft className="w-4 h-4" /> Back to history
      </Link>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100">
            {review.repository_full_name} #{review.pr_number}
          </h1>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">{review.pr_title}</p>
        </div>
        <a
          href={reviewApi.downloadReportUrl(review.id)}
          className="btn-secondary"
          target="_blank"
          rel="noreferrer"
        >
          <Download className="w-4 h-4" /> Download PDF Report
        </a>
      </div>

      {isDemoModel && (
        <div className="mb-6">
          <ErrorBanner message="Bug-prediction results below come from the DEMO heuristic fallback because no fine-tuned CodeBERT weights were found on the server. See ml/TRAINING_GUIDE.md to train and load the real model." />
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-4 mb-6">
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3 text-slate-700 dark:text-slate-200 font-semibold text-sm">
            <Cpu className="w-4 h-4 text-violet-600" /> CodeBERT Bug Prediction
          </div>
          <div className="flex items-center gap-3">
            {isVulnerable ? (
              <ShieldAlert className="w-8 h-8 text-red-500" />
            ) : (
              <ShieldCheck className="w-8 h-8 text-green-500" />
            )}
            <div>
              <p className="font-bold text-slate-800 dark:text-slate-100">
                {isVulnerable ? 'Vulnerable' : 'Non-vulnerable'}
              </p>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Confidence:{' '}
                {review.codebert.vulnerable_probability !== null
                  ? `${(review.codebert.vulnerable_probability * 100).toFixed(1)}%`
                  : 'N/A'}
              </p>
            </div>
          </div>
        </div>

        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3 text-slate-700 dark:text-slate-200 font-semibold text-sm">
            <Sparkles className="w-4 h-4 text-blue-600" /> Gemini AI Review
          </div>
          <ScoreRing score={review.gemini_overall_score} />
        </div>
      </div>

      <div className="card p-5 mb-6">
        <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200 mb-2">Summary</h2>
        <p className="text-sm text-slate-600 dark:text-slate-300">{review.gemini_summary || 'No summary available.'}</p>
        <div className="flex gap-6 mt-4 text-xs text-slate-400">
          <span>Files analyzed: {review.files_analyzed}</span>
          <span>Lines changed: {review.lines_changed}</span>
        </div>
      </div>

      <div className="card">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h2 className="font-semibold text-slate-800 dark:text-slate-100">
            Detected Issues ({review.issues.length})
          </h2>
        </div>

        {review.issues.length === 0 ? (
          <EmptyState
            title="No issues detected"
            description="Neither CodeBERT nor Gemini flagged any problems in this pull request."
            icon={ShieldCheck}
          />
        ) : (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {review.issues.map((issue) => (
              <div key={issue.id} className="px-5 py-4">
                <button
                  className="w-full flex items-start justify-between gap-4 text-left"
                  onClick={() => setActiveIssue(activeIssue === issue.id ? null : issue.id)}
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <AlertTriangle className="w-4 h-4 text-slate-400 mt-1 flex-shrink-0" />
                    <div className="min-w-0">
                      <p className="font-medium text-slate-800 dark:text-slate-100">{issue.title}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400 font-mono truncate">
                        {issue.file_path || 'general'}
                        {issue.line_number ? `:${issue.line_number}` : ''}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <SourceBadge source={issue.source} />
                    <SeverityBadge severity={issue.severity} />
                  </div>
                </button>

                {activeIssue === issue.id && (
                  <div className="mt-3 ml-7 space-y-2 text-sm">
                    <p className="text-slate-600 dark:text-slate-300">
                      <span className="font-semibold">Why it matters: </span>
                      {issue.description}
                    </p>
                    {issue.suggestion && (
                      <p className="text-slate-600 dark:text-slate-300">
                        <span className="font-semibold">Suggested fix: </span>
                        {issue.suggestion}
                      </p>
                    )}
                    <p className="text-xs text-slate-400">Category: {issue.category}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
