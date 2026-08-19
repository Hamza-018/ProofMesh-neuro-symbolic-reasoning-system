import type { FallacyResponse } from '../types/api'
import { AlertOctagon } from 'lucide-react'

const FALLACY_COLORS: Record<string, string> = {
  AFFIRMING_THE_CONSEQUENT: 'border-red-200 bg-red-50',
  DENYING_THE_ANTECEDENT:   'border-red-200 bg-red-50',
  CIRCULAR_REASONING:        'border-amber-200 bg-amber-50',
  CONTRADICTORY_PREMISES:    'border-orange-200 bg-orange-50',
  NON_SEQUITUR:              'border-purple-200 bg-purple-50',
}

const FALLACY_LABELS: Record<string, string> = {
  AFFIRMING_THE_CONSEQUENT: 'Affirming the Consequent',
  DENYING_THE_ANTECEDENT:   'Denying the Antecedent',
  CIRCULAR_REASONING:        'Circular Reasoning',
  CONTRADICTORY_PREMISES:    'Contradictory Premises',
  NON_SEQUITUR:              'Non Sequitur',
}

export default function FallacyReport({ fallacies }: { fallacies: FallacyResponse[] }) {
  return (
    <div className="card p-6">
      <div className="section-title flex items-center gap-1.5">
        <AlertOctagon className="w-3.5 h-3.5" />
        Fallacy Detection
      </div>
      {fallacies.length === 0 ? (
        <div className="text-sm text-gray-400 italic">
          No logical fallacies detected by rule-based analysis.
        </div>
      ) : (
        <div className="space-y-3">
          {fallacies.map((f, i) => (
            <div key={i} className={`rounded-lg border p-4 ${FALLACY_COLORS[f.fallacy_type] || 'border-gray-200 bg-gray-50'}`}>
              <div className="flex items-start gap-2">
                <AlertOctagon className="w-4 h-4 text-red-500 flex-shrink-0 mt-0.5" />
                <div>
                  <div className="text-sm font-semibold text-gray-800 mb-1">
                    {FALLACY_LABELS[f.fallacy_type] || f.fallacy_type}
                    <span className="ml-2 text-xs font-normal text-gray-500">
                      ({f.confidence} confidence)
                    </span>
                  </div>
                  <p className="text-xs text-gray-600 mb-2">{f.description}</p>
                  <div className="text-xs font-mono text-gray-500 bg-white bg-opacity-60 rounded px-2 py-1 border border-white">
                    {f.evidence}
                  </div>
                </div>
              </div>
            </div>
          ))}
          <p className="text-xs text-gray-400 mt-2">
            * Fallacy detection uses deterministic pattern matching on the formal AST.
            Only reported when rules definitively match.
          </p>
        </div>
      )}
    </div>
  )
}
