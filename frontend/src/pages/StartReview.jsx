import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload,
  Github,
  FileCode2,
  X,
  Loader2,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  ArrowRight,
  FileText,
  Sparkles,
  RefreshCw,
} from 'lucide-react'

const API_URL = import.meta.env.VITE_API_BASE_URL

const ALLOWED_EXTENSIONS = [
  '.py', '.java', '.cpp', '.c', '.js', '.jsx',
  '.ts', '.tsx', '.html', '.css', '.php', '.sql',
]

const MAX_FILE_SIZE = 1024 * 1024

export default function StartReview() {
  const navigate = useNavigate()
  const fileInput = useRef(null)

  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [dragging, setDragging] = useState(false)

  // Add and validate selected files
  function addFiles(selectedFiles) {
    const incoming = Array.from(selectedFiles)
    const validFiles = []
    const errors = []

    incoming.forEach((file) => {
      const extension = '.' + file.name.split('.').pop().toLowerCase()

      if (!ALLOWED_EXTENSIONS.includes(extension)) {
        errors.push(`${file.name}: Unsupported file type`)
        return
      }

      if (file.size > MAX_FILE_SIZE) {
        errors.push(`${file.name}: File size exceeds 1 MB`)
        return
      }

      if (file.size === 0) {
        errors.push(`${file.name}: File is empty`)
        return
      }

      validFiles.push(file)
    })

    setFiles((previous) => {
      const combined = [...previous, ...validFiles]

      return combined.filter(
        (file, index, self) =>
          index === self.findIndex(
            (item) =>
              item.name === file.name &&
              item.size === file.size &&
              item.lastModified === file.lastModified
          )
      )
    })

    setError(errors.join('\n'))
    setResult(null)
  }

  // Remove selected file
  function removeFile(fileToRemove) {
    setFiles((previous) =>
      previous.filter((file) => file !== fileToRemove)
    )
    setResult(null)
  }

  // Upload files and run AI review
  async function analyzeCode() {
    if (files.length === 0) {
      setError('Please select at least one source-code file.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const formData = new FormData()

      files.forEach((file) => {
        formData.append('files', file)
      })

      // This key must match the access-token key used by your AuthContext.
      const token = localStorage.getItem('access_token')

      if (!token) {
        throw new Error(
          'Authentication token not found. Please sign in again.'
        )
      }

      const response = await fetch(
        `${API_URL}/review/upload`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
          body: formData,
        }
      )

      const data = await response.json().catch(() => ({}))

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || `Review failed (${response.status})`
        )
      }

      if (data.status !== 'completed') {
        throw new Error('The review did not complete successfully.')
      }

      setResult(data)

    } catch (err) {
      setError(err.message || 'Unable to analyze your code.')
    } finally {
      setLoading(false)
    }
  }

  function resetReview() {
    setFiles([])
    setResult(null)
    setError('')

    if (fileInput.current) {
      fileInput.current.value = ''
    }
  }

  const codebert = result?.codebert
  const issues = result?.issues || []
  const recommendations = result?.recommendations || []

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-800 dark:text-slate-100 p-5 md:p-8">

      <div className="max-w-6xl mx-auto">

        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-2 text-violet-600 dark:text-violet-400 font-semibold text-sm mb-3">
            <Sparkles className="w-4 h-4" />
            REVIEWFORGE AI
          </div>

          <h1 className="text-3xl md:text-4xl font-bold">
            Start a Code Review
          </h1>

          <p className="text-slate-500 dark:text-slate-400 mt-3 max-w-2xl">
            Upload your source code or connect a GitHub repository.
            Analyze code quality, identify potential bugs and detect
            security vulnerabilities with AI.
          </p>
        </div>

        {/* Upload and GitHub cards */}
        <div className="grid md:grid-cols-2 gap-6">

          {/* Upload Code */}
          <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-sm">

            <div className="w-12 h-12 flex items-center justify-center rounded-xl bg-violet-100 dark:bg-violet-900/30 text-violet-600 dark:text-violet-400 mb-5">
              <Upload className="w-6 h-6" />
            </div>

            <h2 className="text-xl font-bold">
              Upload Code
            </h2>

            <p className="text-sm text-slate-500 dark:text-slate-400 mt-2 mb-6">
              Upload source-code files directly from your computer
              to start an AI-powered code review.
            </p>

            {/* Drag and Drop */}
            <div
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  fileInput.current?.click()
                }
              }}
              onDragEnter={(event) => {
                event.preventDefault()
                setDragging(true)
              }}
              onDragOver={(event) => {
                event.preventDefault()
                setDragging(true)
              }}
              onDragLeave={(event) => {
                event.preventDefault()
                setDragging(false)
              }}
              onDrop={(event) => {
                event.preventDefault()
                setDragging(false)
                addFiles(event.dataTransfer.files)
              }}
              onClick={() => fileInput.current?.click()}
              className={`border-2 border-dashed rounded-xl p-8 md:p-10 text-center cursor-pointer transition-all ${
                dragging
                  ? 'border-violet-500 bg-violet-50 dark:bg-violet-900/20'
                  : 'border-slate-300 dark:border-slate-700 hover:border-violet-500 hover:bg-violet-50/50 dark:hover:bg-violet-900/10'
              }`}
            >
              <div className="w-14 h-14 rounded-full bg-violet-100 dark:bg-violet-900/30 flex items-center justify-center mx-auto mb-4">
                <Upload className="w-7 h-7 text-violet-600 dark:text-violet-400" />
              </div>

              <p className="font-semibold">
                {dragging
                  ? 'Drop your files here'
                  : 'Drag and drop your files here'}
              </p>

              <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">
                Or click to browse your computer
              </p>

              <p className="text-xs text-slate-400 mt-4">
                Python, Java, C++, JavaScript, TypeScript, PHP, SQL
              </p>

              <p className="text-xs text-slate-400 mt-1">
                Maximum file size: 1 MB per file
              </p>
            </div>

            <input
              ref={fileInput}
              type="file"
              multiple
              accept={ALLOWED_EXTENSIONS.join(',')}
              hidden
              onChange={(event) => {
                addFiles(event.target.files)
                event.target.value = ''
              }}
            />

            {/* Selected Files */}
            {files.length > 0 && (
              <div className="mt-6">

                <div className="flex items-center justify-between mb-3">
                  <p className="text-sm font-semibold">
                    Selected Files ({files.length})
                  </p>

                  <button
                    type="button"
                    onClick={resetReview}
                    className="text-xs text-red-500 hover:text-red-600"
                  >
                    Clear all
                  </button>
                </div>

                <div className="space-y-2 max-h-52 overflow-y-auto">

                  {files.map((file, index) => (
                    <div
                      key={`${file.name}-${file.lastModified}-${index}`}
                      className="flex items-center justify-between gap-3 p-3 rounded-lg bg-slate-100 dark:bg-slate-800"
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <FileCode2 className="w-5 h-5 text-violet-500 flex-shrink-0" />

                        <div className="min-w-0">
                          <p className="text-sm font-medium truncate">
                            {file.name}
                          </p>

                          <p className="text-xs text-slate-500">
                            {(file.size / 1024).toFixed(1)} KB
                          </p>
                        </div>
                      </div>

                      <button
                        type="button"
                        disabled={loading}
                        onClick={() => removeFile(file)}
                        className="text-slate-400 hover:text-red-500 disabled:opacity-50"
                        title="Remove file"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ))}

                </div>
              </div>
            )}

            {/* Analyze Button */}
            <button
              type="button"
              onClick={analyzeCode}
              disabled={loading || files.length === 0}
              className="w-full mt-6 flex items-center justify-center gap-2 bg-violet-600 hover:bg-violet-700 disabled:bg-violet-400 disabled:cursor-not-allowed text-white rounded-lg py-3 font-semibold transition-colors"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Analyzing Code...
                </>
              ) : (
                <>
                  <Sparkles className="w-5 h-5" />
                  Analyze Code
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>

          </section>

          {/* GitHub Repository */}
          <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-sm flex flex-col">

            <div className="w-12 h-12 flex items-center justify-center rounded-xl bg-slate-100 dark:bg-slate-800 mb-5">
              <Github className="w-6 h-6" />
            </div>

            <h2 className="text-xl font-bold">
              GitHub Repository
            </h2>

            <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">
              Connect to your GitHub account, browse your repositories
              and select a pull request for AI-powered code review.
            </p>

            <div className="bg-slate-50 dark:bg-slate-800 rounded-xl p-5 mt-8 flex-1">

              <div className="flex items-center gap-2 mb-4">
                <Github className="w-5 h-5 text-slate-500" />
                <p className="font-semibold">
                  GitHub Integration
                </p>
              </div>

              <ul className="text-sm text-slate-500 dark:text-slate-400 space-y-4">
                <li className="flex items-center gap-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  Browse connected repositories
                </li>

                <li className="flex items-center gap-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  Search repositories
                </li>

                <li className="flex items-center gap-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  View open pull requests
                </li>

                <li className="flex items-center gap-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  Analyze changed code
                </li>

                <li className="flex items-center gap-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                  Generate AI review reports
                </li>
              </ul>

            </div>

            <button
              type="button"
              onClick={() => navigate('/repositories')}
              className="w-full mt-6 flex items-center justify-center gap-2 bg-slate-800 hover:bg-slate-700 dark:bg-slate-700 dark:hover:bg-slate-600 text-white rounded-lg py-3 font-semibold transition-colors"
            >
              Browse GitHub Repositories
              <ArrowRight className="w-4 h-4" />
            </button>

          </section>

        </div>

        {/* Error Message */}
        {error && (
          <div className="mt-6 flex items-start gap-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 p-4 rounded-xl">
            <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />

            <div className="text-sm whitespace-pre-line">
              {error}
            </div>
          </div>
        )}

        {/* Loading Status */}
        {loading && (
          <div className="mt-6 bg-violet-50 dark:bg-violet-950/30 border border-violet-200 dark:border-violet-900 rounded-xl p-5">
            <div className="flex items-center gap-3">
              <Loader2 className="w-5 h-5 animate-spin text-violet-600" />

              <div>
                <p className="font-semibold text-violet-700 dark:text-violet-300">
                  AI analysis in progress
                </p>

                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                  CodeBERT and Gemini are processing your uploaded files.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Review Results */}
        {result && (
          <section className="mt-8 space-y-6">

            {/* Result Heading */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 text-sm font-semibold mb-2">
                  <CheckCircle2 className="w-4 h-4" />
                  Review Completed
                </div>

                <h2 className="text-2xl font-bold">
                  AI Review Results
                </h2>

                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                  Analysis of {result.files_analyzed} uploaded file(s)
                </p>
              </div>

              <button
                type="button"
                onClick={resetReview}
                className="flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-sm font-medium"
              >
                <RefreshCw className="w-4 h-4" />
                New Review
              </button>
              {result.review_session_id && (
                <button
                  type="button"
                  onClick={() => navigate(`/review/${result.review_session_id}`)}
                  className="btn-secondary"
                >
                  Open detailed report
                </button>
              )}
            </div>

            {/* Statistics */}
            <div className="grid sm:grid-cols-3 gap-4">

              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Files Analyzed
                  </p>

                  <FileText className="w-5 h-5 text-violet-500" />
                </div>

                <p className="text-3xl font-bold mt-3">
                  {result.files_analyzed}
                </p>
              </div>

              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Gemini Quality Score
                  </p>

                  <Sparkles className="w-5 h-5 text-amber-500" />
                </div>

                <p className="text-3xl font-bold mt-3">
                  {result.gemini_overall_score ?? 'N/A'}
                  {result.gemini_overall_score != null && (
                    <span className="text-base text-slate-400">/100</span>
                  )}
                </p>
              </div>

              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    CodeBERT Analysis
                  </p>

                  <ShieldCheck className="w-5 h-5 text-emerald-500" />
                </div>

                <p className="text-lg font-bold mt-3">
                  {codebert?.analyzed
                    ? 'Completed'
                    : 'Not applicable'}
                </p>

                <p className="text-xs text-slate-500 mt-1">
                  {codebert?.analyzed
                    ? `${codebert.files_analyzed} Python file(s)`
                    : 'No Python files uploaded'}
                </p>
              </div>

            </div>

            {/* CodeBERT Details */}
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6">

              <h3 className="font-bold text-lg flex items-center gap-2 mb-4">
                <ShieldCheck className="w-5 h-5 text-emerald-500" />
                CodeBERT Vulnerability Analysis
              </h3>

              {!codebert?.analyzed ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  CodeBERT analysis was not performed because this trained
                  model supports Python files only. Gemini reviewed the
                  uploaded files.
                </p>
              ) : (
                <>
                  <div className="grid sm:grid-cols-2 gap-4 mb-5">

                    <div className="bg-slate-50 dark:bg-slate-800 rounded-lg p-4">
                      <p className="text-sm text-slate-500 dark:text-slate-400">
                        Prediction
                      </p>

                      <p className="text-xl font-bold mt-2">
                        {codebert.predicted_label ?? 'Unavailable'}
                      </p>
                    </div>

                    <div className="bg-slate-50 dark:bg-slate-800 rounded-lg p-4">
                      <p className="text-sm text-slate-500 dark:text-slate-400">
                        Vulnerability Probability
                      </p>

                      <p className="text-xl font-bold mt-2">
                        {codebert.vulnerable_probability != null
                          ? `${(codebert.vulnerable_probability * 100).toFixed(2)}%`
                          : 'Unavailable'}
                      </p>
                    </div>

                  </div>

                  <p className="text-xs text-slate-500 mb-4">
                    Model source: {codebert.model_source === 'trained'
                      ? 'trained local CodeBERT'
                      : codebert.model_source === 'huggingface_space'
                        ? 'trained Hugging Face model'
                        : codebert.model_source === 'demo_fallback'
                          ? 'demo fallback (not trained)'
                          : codebert.model_source === 'unavailable'
                            ? 'unavailable; no trained prediction was produced'
                            : codebert.model_source}
                  </p>

                  <div className="space-y-3">
                    {codebert.per_file?.map((item, index) => (
                      <div
                        key={`${item.filename}-${index}`}
                        className="bg-slate-50 dark:bg-slate-800 rounded-lg p-4"
                      >
                        <div className="flex flex-wrap justify-between gap-2">
                          <p className="font-medium text-sm">
                            {item.filename}
                          </p>

                          <span className="text-sm font-semibold">
                            {item.label}
                          </span>
                        </div>

                        <p className="text-xs text-slate-500 mt-2">
                          Vulnerability probability:{' '}
                          {(item.probability * 100).toFixed(2)}%
                        </p>
                      </div>
                    ))}
                  </div>
                </>
              )}

            </div>

            {/* Gemini Summary */}
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6">

              <h3 className="font-bold text-lg flex items-center gap-2 mb-4">
                <Sparkles className="w-5 h-5 text-violet-500" />
                Gemini AI Review Summary
              </h3>

              <p className="text-sm leading-7 text-slate-600 dark:text-slate-300 whitespace-pre-line">
                {result.gemini_summary || 'No summary was returned.'}
              </p>

            </div>

            {/* Detected Issues */}
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6">

              <div className="flex items-center justify-between mb-5">
                <h3 className="font-bold text-lg">
                  Detected Issues
                </h3>

                <span className="text-sm bg-violet-100 dark:bg-violet-900/30 text-violet-700 dark:text-violet-300 px-3 py-1 rounded-full">
                  {issues.length} issue(s)
                </span>
              </div>

              {issues.length === 0 ? (
                <div className="text-center py-8">
                  <CheckCircle2 className="w-10 h-10 text-emerald-500 mx-auto mb-3" />

                  <p className="font-semibold">
                    No issues reported
                  </p>

                  <p className="text-sm text-slate-500 mt-1">
                    The review did not return any detected issues.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">

                  {issues.map((issue, index) => (
                    <div
                      key={`${issue.file_path}-${issue.line_number}-${index}`}
                      className="border border-slate-200 dark:border-slate-800 rounded-xl p-4"
                    >

                      <div className="flex flex-wrap justify-between items-start gap-3">

                        <div>
                          <p className="font-semibold">
                            {issue.title}
                          </p>

                          <p className="text-xs text-slate-500 mt-1">
                            {issue.category} · {issue.source}
                          </p>
                        </div>

                        <span className="text-xs font-semibold px-3 py-1 rounded-full bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300">
                          {issue.severity}
                        </span>

                      </div>

                      <p className="text-sm text-slate-500 dark:text-slate-400 mt-3">
                        {issue.file_path || 'Unknown file'}
                        {issue.line_number
                          ? ` · Line ${issue.line_number}`
                          : ''}
                      </p>

                      <p className="text-sm text-slate-600 dark:text-slate-300 mt-3 leading-6">
                        {issue.description}
                      </p>

                      {issue.suggestion && (
                        <div className="mt-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/30">
                          <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-400 mb-1">
                            Suggested Improvement
                          </p>

                          <p className="text-sm text-emerald-800 dark:text-emerald-300">
                            {issue.suggestion}
                          </p>
                        </div>
                      )}

                    </div>
                  ))}

                </div>
              )}

            </div>

            {/* Recommendations */}
            {recommendations.length > 0 && (
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6">

                <h3 className="font-bold text-lg mb-4">
                  AI Recommendations
                </h3>

                <ul className="space-y-3">
                  {recommendations.map((recommendation, index) => (
                    <li
                      key={index}
                      className="flex gap-3 text-sm text-slate-600 dark:text-slate-300"
                    >
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />

                      {typeof recommendation === 'string'
                        ? recommendation
                        : recommendation.description || recommendation.title || JSON.stringify(recommendation)}
                    </li>
                  ))}
                </ul>

              </div>
            )}

          </section>
        )}

      </div>
    </div>
  )
}
