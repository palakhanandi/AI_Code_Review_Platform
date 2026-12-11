const STYLES = {
  codebert: 'bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-300',
  gemini: 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
  combined: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
}

const LABELS = {
  codebert: 'CodeBERT',
  gemini: 'Gemini',
  combined: 'Combined',
}

export default function SourceBadge({ source }) {
  const cls = STYLES[source] || STYLES.gemini
  return <span className={`badge ${cls}`}>{LABELS[source] || source}</span>
}
