import type { VerifyResponse } from '../types/api'
import { ArrowDown } from 'lucide-react'

function StatementPill({ text, kind }: { text: string; kind: 'premise' | 'conclusion' }) {
  return (
    <div className={`rounded-lg px-4 py-3 text-sm border ${
      kind === 'premise'
        ? 'bg-blue-50 border-blue-200 text-blue-900'
        : 'bg-purple-50 border-purple-200 text-purple-900'
    }`}>
      <span className={`text-xs font-semibold uppercase tracking-wider mr-2 ${
        kind === 'premise' ? 'text-blue-500' : 'text-purple-500'
      }`}>
        {kind}
      </span>
      {text}
    </div>
  )
}

export default function ArgumentStructure({ result }: { result: VerifyResponse }) {
  return (
    <div className="card p-6">
      <div className="section-title">Argument Structure</div>
      <div className="space-y-2">
        {result.premises.map((p, i) => (
          <StatementPill key={i} text={p.text} kind="premise" />
        ))}

        <div className="flex items-center justify-center py-1">
          <div className="flex items-center gap-2 text-gray-400 text-xs">
            <div className="w-16 border-t border-dashed border-gray-300" />
            <ArrowDown className="w-3.5 h-3.5" />
            <span>therefore</span>
            <div className="w-16 border-t border-dashed border-gray-300" />
          </div>
        </div>

        <StatementPill text={result.conclusion.text} kind="conclusion" />
      </div>

      {result.all_atoms.length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-100">
          <div className="text-xs text-gray-400 mb-2">Propositional Atoms</div>
          <div className="flex flex-wrap gap-1.5">
            {result.all_atoms.map(atom => (
              <span key={atom} className="font-mono text-xs bg-slate-100 text-slate-700
                                         border border-slate-200 px-2 py-0.5 rounded">
                {atom}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
