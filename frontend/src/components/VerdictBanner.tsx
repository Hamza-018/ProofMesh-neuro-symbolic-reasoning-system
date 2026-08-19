import type { VerifyResponse } from '../types/api'
import { CheckCircle2, XCircle, AlertTriangle, Clock, Zap } from 'lucide-react'

const STATUS_CONFIG = {
  VALID: {
    icon: CheckCircle2,
    label: 'VALID — Logically Entailed',
    bg: 'bg-green-50',
    border: 'border-green-200',
    text: 'text-green-800',
    icon_color: 'text-green-600',
    badge: 'bg-green-100 text-green-800',
  },
  INVALID: {
    icon: XCircle,
    label: 'INVALID — Not Entailed',
    bg: 'bg-red-50',
    border: 'border-red-200',
    text: 'text-red-800',
    icon_color: 'text-red-600',
    badge: 'bg-red-100 text-red-800',
  },
  CONTRADICTORY_PREMISES: {
    icon: AlertTriangle,
    label: 'CONTRADICTORY PREMISES',
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    text: 'text-amber-800',
    icon_color: 'text-amber-600',
    badge: 'bg-amber-100 text-amber-800',
  },
  PARSING_ERROR: {
    icon: AlertTriangle,
    label: 'PARSING ERROR',
    bg: 'bg-gray-50',
    border: 'border-gray-200',
    text: 'text-gray-700',
    icon_color: 'text-gray-500',
    badge: 'bg-gray-100 text-gray-700',
  },
  UNSUPPORTED: {
    icon: AlertTriangle,
    label: 'UNSUPPORTED LOGIC',
    bg: 'bg-gray-50',
    border: 'border-gray-200',
    text: 'text-gray-700',
    icon_color: 'text-gray-500',
    badge: 'bg-gray-100 text-gray-700',
  },
  TIMEOUT: {
    icon: Clock,
    label: 'TIMEOUT',
    bg: 'bg-gray-50',
    border: 'border-gray-200',
    text: 'text-gray-700',
    icon_color: 'text-gray-500',
    badge: 'bg-gray-100 text-gray-700',
  },
  UNKNOWN: {
    icon: AlertTriangle,
    label: 'UNKNOWN',
    bg: 'bg-gray-50',
    border: 'border-gray-200',
    text: 'text-gray-700',
    icon_color: 'text-gray-500',
    badge: 'bg-gray-100 text-gray-700',
  },
}

export default function VerdictBanner({ result }: { result: VerifyResponse }) {
  const status = result.verification.status
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.UNKNOWN
  const Icon = cfg.icon

  return (
    <div className={`card p-6 border-2 ${cfg.bg} ${cfg.border}`}>
      <div className="flex items-start gap-4">
        <Icon className={`w-8 h-8 flex-shrink-0 mt-0.5 ${cfg.icon_color}`} />
        <div className="flex-1 min-w-0">
          <div className={`text-xl font-bold tracking-tight ${cfg.text}`}>
            {cfg.label}
          </div>

          {result.verification.error_message && (
            <p className="text-sm mt-1 text-gray-600">
              {result.verification.error_message}
            </p>
          )}

          {/* Counterexample */}
          {result.verification.counterexample && (
            <div className="mt-3 rounded-lg bg-white border border-red-200 px-4 py-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-red-500 mb-1.5">
                Counterexample (Z3 Model)
              </div>
              <code className="text-sm text-gray-800 font-mono">
                {result.verification.counterexample.readable}
              </code>
              <p className="text-xs text-gray-500 mt-1">
                This is an interpretation where all premises are true but the conclusion is false.
              </p>
            </div>
          )}
        </div>

        {/* Meta badges */}
        <div className="flex flex-col items-end gap-2 flex-shrink-0">
          <span className={`text-xs px-2.5 py-1 rounded-full font-medium ${cfg.badge}`}>
            Z3: {result.verification.z3_result_raw || 'n/a'}
          </span>
          <span className="text-xs text-gray-400 flex items-center gap-1">
            <Zap className="w-3 h-3" />
            {result.verification.elapsed_ms.toFixed(1)} ms
          </span>
          <span className="text-xs text-gray-400">
            {result.argument_type.replace('_', ' ')}
          </span>
          <span className="text-xs text-gray-400">
            Parse conf: {(result.parse_confidence * 100).toFixed(0)}%
          </span>
        </div>
      </div>
    </div>
  )
}
