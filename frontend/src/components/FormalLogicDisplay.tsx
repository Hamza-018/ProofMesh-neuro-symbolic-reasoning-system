import type { VerifyResponse } from '../types/api'
import { Braces } from 'lucide-react'

function FormalRow({ label, value, error }: { label: string; value: string | null; error?: string | null }) {
  return (
    <div className="py-2 border-b border-gray-100 last:border-0">
      <div className="text-xs text-gray-400 mb-1">{label}</div>
      {value ? (
        <code className="font-mono text-sm text-gray-800 break-all">{value}</code>
      ) : (
        <span className="text-xs text-red-500 italic">{error || 'formalization failed'}</span>
      )}
    </div>
  )
}

export default function FormalLogicDisplay({ result }: { result: VerifyResponse }) {
  return (
    <div className="card p-6">
      <div className="section-title flex items-center gap-1.5">
        <Braces className="w-3.5 h-3.5" />
        Formal Logic Representation
      </div>
      <div className="formal-code">
        {result.premises.map((p, i) => (
          <FormalRow
            key={i}
            label={`Premise ${i + 1}`}
            value={p.formal_repr}
            error={p.parse_error}
          />
        ))}
        <FormalRow
          label="Conclusion"
          value={result.conclusion.formal_repr}
          error={result.conclusion.parse_error}
        />
      </div>

      <div className="mt-4 pt-4 border-t border-gray-100">
        <div className="text-xs text-gray-400 mb-2">Verification Formula</div>
        <div className="font-mono text-sm bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-slate-700">
          P₁ ∧ P₂ ∧ … ∧ Pₙ ∧ ¬C{' '}
          <span className="text-slate-400">→</span>{' '}
          {result.verification.z3_result_raw === 'unsat'
            ? <span className="text-green-600 font-semibold">UNSAT ∴ VALID</span>
            : result.verification.z3_result_raw === 'sat'
            ? <span className="text-red-600 font-semibold">SAT ∴ INVALID</span>
            : <span className="text-gray-400">{result.verification.z3_result_raw || 'n/a'}</span>
          }
        </div>
      </div>

      {!result.formalization_success && result.formalization_failed_count > 0 && (
        <div className="mt-3 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
          ⚠ {result.formalization_failed_count} statement(s) could not be formalized.
          Verification may be incomplete.
        </div>
      )}
    </div>
  )
}
