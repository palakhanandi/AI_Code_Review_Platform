/**
 * Lightweight unified-diff renderer (no external diff-computation needed —
 * GitHub already gives us a unified diff "patch" string per file). Lines
 * that correspond to an AI finding's line number are highlighted.
 */
export default function DiffViewer({ filename, patch, findingLines = [] }) {
  if (!patch) {
    return (
      <div className="p-4 text-sm text-slate-500 dark:text-slate-400 font-mono">
        No textual diff available for {filename} (binary file or diff too large).
      </div>
    )
  }

  const lines = patch.split('\n')
  let newLineCounter = null

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
      <div className="bg-slate-100 dark:bg-slate-800 px-3 py-2 text-xs font-mono font-semibold text-slate-600 dark:text-slate-300 border-b border-slate-200 dark:border-slate-800">
        {filename}
      </div>
      <pre className="text-xs font-mono leading-5">
        {lines.map((line, idx) => {
          let bg = 'bg-transparent'
          let prefixColor = 'text-slate-400'

          if (line.startsWith('@@')) {
            const match = line.match(/\+(\d+)/)
            newLineCounter = match ? parseInt(match[1], 10) : null
            bg = 'bg-slate-100 dark:bg-slate-800/60'
            prefixColor = 'text-brand-600 dark:text-brand-400'
          } else if (line.startsWith('+') && !line.startsWith('+++')) {
            bg = 'bg-green-50 dark:bg-green-950/40'
            prefixColor = 'text-green-600 dark:text-green-400'
          } else if (line.startsWith('-') && !line.startsWith('---')) {
            bg = 'bg-red-50 dark:bg-red-950/40'
            prefixColor = 'text-red-600 dark:text-red-400'
          }

          const isFinding = newLineCounter !== null && findingLines.includes(newLineCounter)
          if (line.startsWith('+') && !line.startsWith('+++') && newLineCounter !== null) {
            newLineCounter += 1
          } else if (!line.startsWith('-') && !line.startsWith('@@') && newLineCounter !== null) {
            newLineCounter += 1
          }

          return (
            <div
              key={idx}
              className={`px-3 py-0.5 ${bg} ${isFinding ? 'ring-1 ring-inset ring-amber-400' : ''} whitespace-pre-wrap`}
            >
              <span className={prefixColor}>{line || ' '}</span>
            </div>
          )
        })}
      </pre>
    </div>
  )
}
