import type { ProofStepResponse } from '../types/api'
import { CheckCircle2, XCircle, Minus, AlertTriangle } from 'lucide-react'

const STATUS_ICON: Record<string, { icon: any; color: string; label: string }> = {
  VALID_PREMISE:  { icon: Minus,         color: 'text-blue-500',  label: 'Premise'      },
  ENTAILED:       { icon: CheckCircle2,  color: 'text-green-600', label: 'Entailed'     },
  NOT_ENTAILED:   { icon: XCircle,       color: 'text-red-600',   label: 'Not Entailed' },
  CONTRADICTORY:  { icon: AlertTriangle, color: 'text-amber-600', label: 'Contradictory'},
  UNVERIFIED:     { icon: AlertTriangle, color: 'text-gray-400',  label: 'Unverified'   },
  CONCLUSION:     { icon: Minus,         color: 'text-purple-500',label: 'Conclusion'   },
}

export default function ProofSteps({ steps }: { steps: ProofStepResponse[] }) {
  return (
    <div className="card p-6">
      <div className="section-title">Step-by-Step Proof Analysis</div>
      <div className="space-y-3">
        {steps.map((step) => {
          const cfg = STATUS_ICON[step.status] || STATUS_ICON.UNVERIFIED
          const Icon = cfg.icon
          return (
            <div
              key={step.step_number}
              className={`rounded-lg border p-4 ${
                step.is_conclusion
                  ? step.status === 'ENTAILED'
                    ? 'border-green-200 bg-green-50'
                    : step.status === 'NOT_ENTAILED'
                    ? 'border-red-200 bg-red-50'
                    : 'border-gray-200 bg-gray-50'
                  : 'border-gray-200 bg-white'
              }`}
            >
              <div className="flex items-start gap-3">
                <div className={`flex-shrink-0 mt-0.5 ${cfg.color}`}>
                  <Icon className="w-4.5 h-4.5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap mb-1">
                    <span className="text-xs font-bold text-gray-500">Step {step.step_number}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      step.status === 'VALID_PREMISE'  ? 'bg-blue-100 text-blue-700'    :
                      step.status === 'ENTAILED'       ? 'bg-green-100 text-green-700'  :
                      step.status === 'NOT_ENTAILED'   ? 'bg-red-100 text-red-700'      :
                      step.status === 'CONTRADICTORY'  ? 'bg-amber-100 text-amber-700'  :
                      'bg-gray-100 text-gray-600'
                    }`}>
                      {cfg.label}
                    </span>
                    {step.is_conclusion && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-purple-100 text-purple-700">
                        Conclusion
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-800 mb-1">{step.statement_text}</p>
                  {step.formal_repr && (
                    <code className="font-mono text-xs text-gray-600 bg-gray-100 px-2 py-0.5 rounded">
                      {step.formal_repr}
                    </code>
                  )}
                  <p className="text-xs text-gray-500 mt-2">{step.explanation}</p>
                  {step.counterexample && (
                    <div className="mt-2 text-xs font-mono bg-red-50 border border-red-200 rounded px-2 py-1 text-red-700">
                      CE: {Object.entries(step.counterexample).map(([k, v]) => `${k}=${v}`).join(', ')}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
