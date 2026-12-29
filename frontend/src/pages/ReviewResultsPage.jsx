import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ChevronLeft, ShieldAlert, ShieldCheck, Download, Cpu, Sparkles, AlertTriangle } from 'lucide-react'
import { reviewApi } from '../api/endpoints'
import { extractErrorMessage } from '../api/client'
import { LoadingState, EmptyState, ErrorBanner } from '../components/StateViews'
import SeverityBadge from '../components/SeverityBadge'
import SourceBadge from '../components/SourceBadge'

const scoreBand = (score) => score >= 90 ? 'Excellent' : score >= 75 ? 'Good' : score >= 60 ? 'Moderate' : score >= 40 ? 'Poor' : 'Very Poor'
const listValue = (value) => Array.isArray(value) ? value : []
const modelSourceLabel = (source, probability) => {
  if (source === 'trained') return probability == null ? 'Trained local model loaded; no prediction for this review' : 'Trained local CodeBERT model'
  if (source === 'huggingface_space') return probability == null ? 'Hugging Face model configured; no prediction was produced' : 'Trained Hugging Face model'
  if (source === 'demo_fallback') return 'Demo heuristic fallback (not a trained model)'
  if (source === 'not_applicable') return 'Not applicable to the submitted language'
  return 'Prediction unavailable; no trained inference was produced'
}

export default function ReviewResultsPage() {
  const { sessionId } = useParams()
  const [review, setReview] = useState(null)
  const [error, setError] = useState(null)
  const [downloadError, setDownloadError] = useState(null)
  const [downloading, setDownloading] = useState(false)
  useEffect(() => {
    reviewApi.getReview(sessionId).then(({ data }) => setReview(data)).catch((err) => setError(extractErrorMessage(err)))
  }, [sessionId])
  if (error) return <div className="p-8 max-w-4xl mx-auto"><ErrorBanner message={error} /></div>
  if (!review) return <LoadingState label="Loading review results…" />

  const handleDownload = async () => {
    setDownloading(true)
    setDownloadError(null)
    try {
      const { data } = await reviewApi.downloadReport(review.id)
      const blobUrl = URL.createObjectURL(data)
      const link = document.createElement('a')
      link.href = blobUrl
      link.download = `review_${review.id}_report.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
    } catch (downloadErr) {
      if (downloadErr.response?.status === 401) {
        setDownloadError('Your session is missing or expired. Sign in again to download this report.')
      } else if (downloadErr.response?.status === 404) {
        setDownloadError('This review was not found or is not available to your account.')
      } else {
        setDownloadError('The report could not be downloaded. Please try again.')
      }
    } finally {
      setDownloading(false)
    }
  }

  const report = review.gemini_report || {}
  const score = review.gemini_overall_score
  const probability = review.codebert.vulnerable_probability
  const vulnerable = review.codebert.predicted_label === 'vulnerable'
  const scoreInfo = report.score_explanation || {}
  const quality = report.quality_breakdown || {}
  const assessment = report.final_assessment || {}
  const securityIssues = review.issues.filter((issue) => issue.category?.toLowerCase() === 'security')
  const insecureJwtDefault = (report.issues || []).some((issue) =>
    /\b(?:JWT_SECRET|SECRET_KEY)\b/i.test(issue.evidence || '') &&
    /(?:CHANGE_ME|INSECURE|development|default|secret)/i.test(issue.evidence || '')
  )

  return <div className="p-5 sm:p-8 max-w-5xl mx-auto space-y-6">
    <Link to="/history" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700"><ChevronLeft className="w-4 h-4" /> Back to history</Link>
    <header className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
      <div><p className="text-xs uppercase tracking-wide text-slate-500">Review overview</p><h1 className="text-2xl font-bold text-slate-800 dark:text-slate-100">{review.repository_full_name} #{review.pr_number}</h1><p className="text-slate-500 dark:text-slate-400 text-sm mt-1">{review.pr_title}</p><p className="text-xs text-slate-400 mt-2">{review.files_analyzed} files analyzed · {review.lines_changed} changed lines</p>{listValue(report.files_analyzed).length > 0 && <p className="text-xs text-slate-500 mt-1">Files: {report.files_analyzed.join(", ")}</p>}</div>
      <button type="button" onClick={handleDownload} disabled={downloading} className="btn-secondary self-start disabled:opacity-60"><Download className="w-4 h-4" /> {downloading ? 'Preparing PDF…' : 'Download Detailed PDF Report'}</button>
    </header>
    {downloadError && <ErrorBanner message={downloadError} />}
    <section className="grid md:grid-cols-2 gap-4">
      <article className="card p-5"><h2 className="font-semibold flex gap-2 items-center mb-3"><Sparkles className="w-4 h-4 text-blue-600" /> Gemini Quality Score</h2><div className="flex items-baseline gap-2"><strong className="text-4xl">{score ?? '—'}</strong><span className="text-slate-500">/100 · {score === null ? 'Unavailable' : scoreBand(score)}</span></div><p className="text-sm text-slate-600 dark:text-slate-300 mt-3">{scoreInfo.why || review.gemini_summary || 'The score summarizes code quality in the submitted changes.'}</p><p className="text-xs text-slate-500 mt-2">This score covers submitted code quality and is separate from CodeBERT vulnerability prediction. A high score does not guarantee secure code. Bands: 90–100 Excellent, 75–89 Good, 60–74 Moderate, 40–59 Poor, 0–39 Very Poor.</p><div className="mt-3 text-sm">{listValue(scoreInfo.strengths).length > 0 && <p><b>Strengths:</b> {scoreInfo.strengths.join(' ')}</p>}{listValue(scoreInfo.weaknesses).length > 0 && <p className="mt-1"><b>Weaknesses:</b> {scoreInfo.weaknesses.join(' ')}</p>}{listValue(scoreInfo.improvements).length > 0 && <p className="mt-1"><b>Improvements:</b> {scoreInfo.improvements.join(' ')}</p>}</div></article>
      <article className="card p-5"><h2 className="font-semibold flex gap-2 items-center mb-3"><Cpu className="w-4 h-4 text-violet-600" /> CodeBERT Vulnerability Analysis</h2><div className="flex gap-3 items-center">{vulnerable ? <ShieldAlert className="w-8 h-8 text-red-500" /> : <ShieldCheck className="w-8 h-8 text-green-500" />}<div><b>{vulnerable ? 'Vulnerable' : review.codebert.predicted_label ? 'Non-vulnerable' : 'Unavailable'}</b><p className="text-sm text-slate-500">Vulnerability-class probability: {probability == null ? 'N/A' : `${(probability * 100).toFixed(1)}%`}</p></div></div><p className="text-sm text-slate-600 dark:text-slate-300 mt-3">This is the model’s estimated probability for the vulnerable class, not the real-world chance of exploitation. It reflects model output, not proof of a vulnerability.</p><p className="text-xs text-slate-500 mt-2">A non-vulnerable prediction does not guarantee secure code. Review evidence and test important paths.</p><p className={`text-xs mt-2 ${review.codebert.model_source === 'demo_fallback' || review.codebert.model_source === 'unavailable' ? 'text-amber-600' : 'text-violet-600'}`}>Model source: {modelSourceLabel(review.codebert.model_source, probability)}</p></article>
    </section>
    <section className="card p-5"><h2 className="font-semibold mb-2">Review summary</h2><p className="text-sm text-slate-600 dark:text-slate-300">{review.gemini_summary || 'No summary available.'}</p></section>
    <section className="card p-5"><h2 className="font-semibold mb-2">Security analysis</h2><p className="text-sm text-slate-600 dark:text-slate-300">{insecureJwtDefault ? 'An insecure JWT signing-secret default is present in the submitted source. Do not deploy until it is replaced with a securely configured secret and production startup rejects the default.' : assessment.security_observations || 'Gemini security findings are based only on the submitted source. No security conclusion is inferred from CodeBERT.'}</p><p className="text-sm text-slate-500 mt-2">Evidence-backed security findings: {securityIssues.length}. {securityIssues.length === 0 ? 'No supported security issue was found in this review scope; this is not proof of security.' : 'Expand the matching issue below for exact source evidence, impact, remediation, and verification.'}</p></section>
    <section className="card p-5"><h2 className="font-semibold mb-3">Quality breakdown</h2><div className="grid sm:grid-cols-2 gap-3">{[['Correctness','correctness'],['Readability','readability'],['Maintainability','maintainability'],['Security','security'],['Performance','performance'],['Coding practices','coding_practices']].map(([label,key])=><div key={key} className="rounded-lg bg-slate-50 dark:bg-slate-900/50 p-3"><b className="text-sm">{label}</b><p className="text-sm text-slate-600 dark:text-slate-300 mt-1">{quality[key] || 'No specific assessment provided.'}</p></div>)}</div></section>
    <section className="card"><div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800"><h2 className="font-semibold">Detected issues ({review.issues.length})</h2><p className="text-xs text-slate-500 mt-1">Expand a finding for evidence, impact, fix guidance, and verification.</p></div>{review.issues.length === 0 ? <EmptyState title="No issues detected" description="No actionable findings were returned for the submitted changes. This does not prove the code is free of defects." icon={ShieldCheck} /> : <div className="divide-y divide-slate-200 dark:divide-slate-800">{review.issues.map((issue) => { const detail = (report.issues || []).find((item) => item.title === issue.title && item.file === issue.file_path) || {}; return <details key={issue.id} className="group px-5 py-4"><summary className="list-none cursor-pointer flex flex-wrap items-start justify-between gap-3"><div className="flex gap-3 min-w-0"><AlertTriangle className="w-4 h-4 text-slate-400 mt-1 shrink-0"/><div><p className="font-medium">{issue.title}</p><p className="text-xs text-slate-500 font-mono">{issue.file_path || 'File not specified'}{issue.line_number ? `:${issue.line_number}` : ''}</p></div></div><div className="flex gap-2"><SourceBadge source={issue.source}/><SeverityBadge severity={issue.severity}/></div></summary><div className="mt-4 ml-7 grid gap-3 text-sm"><p><b>Category:</b> {issue.category} · <b>Priority:</b> {detail.priority || issue.severity}</p><p><b>What was detected:</b> {issue.description}</p><p><b>Exact evidence:</b> {detail.evidence ? <code className="block whitespace-pre-wrap rounded bg-slate-100 dark:bg-slate-900 p-2 mt-1">{detail.evidence}</code> : 'No verified source evidence is available; do not treat this finding as confirmed.'}</p><p><b>Technical explanation:</b> {detail.technical_explanation || issue.description}</p><p><b>In plain language:</b> {detail.beginner_explanation || 'See the technical explanation above.'}</p><p><b>Why it matters / possible impact:</b> {detail.impact || 'The impact depends on whether this code path is reached and its surrounding context.'}</p>{issue.suggestion && <p><b>Recommended solution:</b> {issue.suggestion}</p>}{detail.corrected_code && <pre className="overflow-auto rounded-lg bg-slate-950 text-slate-100 p-3 text-xs"><code>{detail.corrected_code}</code></pre>}<p><b>How to verify:</b> {detail.verification || 'Add or run a focused test covering this behavior.'}</p></div></details> })}</div>}</section>
    <section className="card p-5"><h2 className="font-semibold mb-2">AI recommendations</h2>{listValue(report.recommendations).length ? <ul className="list-disc pl-5 space-y-1 text-sm">{report.recommendations.map((item,i)=><li key={i}>{item}</li>)}</ul> : <p className="text-sm text-slate-500">No additional recommendations were returned.</p>}</section>
    <section className="card p-5"><h2 className="font-semibold mb-2">Final assessment</h2><div className="space-y-2 text-sm text-slate-600 dark:text-slate-300"><p>{assessment.overall_quality || review.gemini_summary || 'Assessment unavailable.'}</p>{assessment.key_issues && <p><b>Most important issues:</b> {listValue(assessment.key_issues).join(' ')}</p>}<p><b>Security observations:</b> {assessment.security_observations || 'See findings above; model results cannot establish that code is secure.'}</p><p><b>Production readiness:</b> {insecureJwtDefault ? 'Not production-ready: the submitted source contains an insecure JWT secret default. Replace it and verify production startup rejects insecure values.' : review.files_analyzed <= 1 ? `${assessment.production_readiness || 'Only the submitted scope was reviewed.'} Production readiness of the entire application cannot be guaranteed from one analyzed file.` : assessment.production_readiness || 'This review covers submitted changes only and does not guarantee production readiness.'}</p><p><b>Before deployment:</b> verify authentication and authorization, secrets and environment configuration, dependency updates, automated tests, and runtime monitoring against the full application.</p><p><b>First action:</b> {assessment.first_action || 'Address the highest severity evidence-backed finding first.'}</p>{listValue(assessment.next_steps).length > 0 && <p><b>Next steps:</b> {assessment.next_steps.join(' ')}</p>}</div></section>
  </div>
}
