
import { useRef, useState } from 'react'
import {
  Upload, FileCode2, X, ScanSearch, Loader2,
  AlertCircle, CheckCircle2
} from 'lucide-react'

// Vercel: VITE_API_BASE_URL=https://aicodereviewplatform-production.up.railway.app/api/v1
const API_URL = import.meta.env.VITE_API_BASE_URL

function CodePanel({ title, code, setCode, file, setFile }) {
  const inputRef = useRef(null)

  const handleFile = async (selectedFile) => {
    if (!selectedFile) return

    if (!selectedFile.name.toLowerCase().endsWith('.py')) {
      alert('Please upload a Python (.py) file.')
      return
    }

    if (selectedFile.size > 1024 * 1024) {
      alert('Maximum file size is 1 MB.')
      return
    }

    setCode(await selectedFile.text())
    setFile(selectedFile)
  }

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden">
      <div className="flex justify-between items-center px-4 py-3 border-b border-slate-200 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <FileCode2 size={17} className="text-brand-600" />
          <span className="text-sm font-semibold text-slate-800 dark:text-white">
            {title}
          </span>
        </div>

        {file && (
          <button
            onClick={() => {
              setFile(null)
              setCode('')
              if (inputRef.current) inputRef.current.value = ''
            }}
            className="text-slate-400 hover:text-red-500"
            type="button"
          >
            <X size={16} />
          </button>
        )}
      </div>

      <div className="p-3">
        <input
          ref={inputRef}
          type="file"
          accept=".py"
          className="hidden"
          onChange={(event) => handleFile(event.target.files?.[0])}
        />

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="w-full flex items-center justify-center gap-2 border border-dashed border-slate-300 dark:border-slate-700 rounded-lg py-3 text-xs text-slate-500 dark:text-slate-400 hover:border-brand-500 hover:text-brand-600 transition"
        >
          <Upload size={15} />
          {file ? file.name : 'Upload Python file'}
        </button>

        <div className="text-center text-[11px] text-slate-400 my-2">
          OR PASTE YOUR CODE
        </div>

        <textarea
          value={code}
          onChange={(event) => {
            setCode(event.target.value)
            setFile(null)
            if (inputRef.current) inputRef.current.value = ''
          }}
          placeholder="Paste Python code here..."
          spellCheck={false}
          className="w-full h-64 resize-none rounded-lg bg-slate-950 text-slate-200 border border-slate-800 p-3 font-mono text-xs leading-5 outline-none focus:border-brand-500"
        />

        <p className="text-right text-[11px] text-slate-400 mt-2">
          {code.length} characters
        </p>
      </div>
    </div>
  )
}

export default function SimilarityDetection() {
  const [codeA, setCodeA] = useState('')
  const [codeB, setCodeB] = useState('')
  const [fileA, setFileA] = useState(null)
  const [fileB, setFileB] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const analyze = async () => {
    if (!codeA.trim() || !codeB.trim()) {
      setError('Please provide both Python code inputs.')
      return
    }

    if (!API_URL) {
      setError('API URL is not configured. Please check VITE_API_BASE_URL.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await fetch(`${API_URL}/similarity/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code_a: codeA, code_b: codeB }),
      })

      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Analysis failed.')

      setResult(data)
    } catch (err) {
      setError(err.message || 'Unable to connect to backend.')
    } finally {
      setLoading(false)
    }
  }

  const clear = () => {
    setCodeA('')
    setCodeB('')
    setFileA(null)
    setFileB(null)
    setResult(null)
    setError('')
  }

  const score = Number(result?.cosine_similarity)
  const percentage = Number.isFinite(score)
    ? Math.max(0, Math.min(100, score <= 1 ? score * 100 : score))
    : null

  const similar = result?.classification?.toLowerCase() === 'similar'

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 p-5 md:p-7">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6">
          <p className="text-xs text-slate-400 mb-2">
            Dashboard / Similarity Detection
          </p>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-brand-100 dark:bg-brand-900/40 flex items-center justify-center">
              <ScanSearch className="text-brand-600 dark:text-brand-400" size={21} />
            </div>

            <div>
              <h1 className="text-xl font-bold text-slate-900 dark:text-white">
                Similarity Detection
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                Compare two Python code files to identify similarities.
              </p>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <CodePanel
            title="Source Code A"
            code={codeA}
            setCode={setCodeA}
            file={fileA}
            setFile={setFileA}
          />

          <CodePanel
            title="Source Code B"
            code={codeB}
            setCode={setCodeB}
            file={fileB}
            setFile={setFileB}
          />
        </div>

        <div className="flex flex-col sm:flex-row justify-between items-center gap-3 mt-5">
          <p className="text-xs text-slate-400">
            Supported format: Python (.py) · Maximum 1 MB per file
          </p>

          <div className="flex gap-2 w-full sm:w-auto">
            <button
              type="button"
              onClick={clear}
              className="flex-1 sm:flex-none px-4 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 text-sm text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Clear
            </button>

            <button
              type="button"
              onClick={analyze}
              disabled={loading || !codeA.trim() || !codeB.trim()}
              className="flex-1 sm:flex-none flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium"
            >
              {loading ? (
                <><Loader2 size={16} className="animate-spin" /> Analyzing...</>
              ) : (
                <><ScanSearch size={16} /> Analyze Similarity</>
              )}
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-4 flex items-center gap-2 text-sm text-red-600 dark:text-red-400">
            <AlertCircle size={17} />
            {error}
          </div>
        )}

        {result && (
          <div className="mt-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-4">
              Analysis Result
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="bg-slate-50 dark:bg-slate-800 rounded-lg p-4">
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Similarity Score
                </p>
                <p className="text-3xl font-bold text-brand-600 mt-2">
                  {percentage === null ? 'N/A' : `${percentage.toFixed(2)}%`}
                </p>
              </div>

              <div className="bg-slate-50 dark:bg-slate-800 rounded-lg p-4">
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Classification
                </p>
                <div className="flex items-center gap-2 mt-3">
                  {similar
                    ? <AlertCircle className="text-amber-500" size={20} />
                    : <CheckCircle2 className="text-emerald-500" size={20} />}
                  <span className="text-lg font-semibold text-slate-900 dark:text-white capitalize">
                    {result.classification || 'Not available'}
                  </span>
                </div>
              </div>
            </div>

            {result.classification_probability != null && (
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-4">
                Classification confidence: {(Number(result.classification_probability) * 100).toFixed(2)}%
              </p>
            )}

            <p className="text-xs text-slate-400 mt-4">
              Similarity is a technical signal, not proof of plagiarism.
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
