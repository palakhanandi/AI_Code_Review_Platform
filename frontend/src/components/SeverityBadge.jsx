const STYLES = {
  Critical: 'bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300',
  High: 'bg-orange-100 text-orange-700 dark:bg-orange-950 dark:text-orange-300',
  Medium: 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  Low: 'bg-lime-100 text-lime-700 dark:bg-lime-950 dark:text-lime-300',
  Info: 'bg-cyan-100 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300',
}

export default function SeverityBadge({ severity }) {
  const cls = STYLES[severity] || STYLES.Info
  return <span className={`badge ${cls}`}>{severity}</span>
}
