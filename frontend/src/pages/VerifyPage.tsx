import { useState } from 'react'
import { verifyArgument } from '../services/api'
import type { VerifyResponse } from '../types/api'
import VerdictBanner from '../components/VerdictBanner'
import ArgumentStructure from '../components/ArgumentStructure'
import FormalLogicDisplay from '../components/FormalLogicDisplay'
import ProofSteps from '../components/ProofSteps'
import FallacyReport from '../components/FallacyReport'
import ExplanationBox from '../components/ExplanationBox'
import ProofGraph from '../components/ProofGraph'
import { Loader2, Cpu, Braces } from 'lucide-react'

const EXAMPLES = [
  {
    label: 'Modus Ponens (VALID)',
    text: `If it rains, the ground becomes wet.\nIt is raining.\nTherefore, the ground is wet.`,
  },
  {
    label: 'Affirming Consequent (INVALID)',
    text: `If it rains, the ground becomes wet.\nThe ground is wet.\nTherefore, it is raining.`,
  },
  {
    label: 'Hypothetical Syllogism (VALID)',
    text: `If you study, you learn.\nIf you learn, you pass the exam.\nTherefore, if you study, you pass the exam.`,
  },
  {
    label: 'Denying Antecedent (INVALID)',
    text: `If a machine is plugged in, it works.\nThis machine is not plugged in.\nTherefore, this machine does not work.`,
  },
]

export default function VerifyPage() {
  const [argument, setArgument] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<VerifyResponse | null>(null)

  async function handleVerify() {
    if (!argument.trim()) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const res = await verifyArgument(argument)
      setResult(res)
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Verification failed. Is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* Hero */}
      <div className="text-center pt-4 pb-2">
        <h1 className="text-3xl font-bold text-gray-900 tracking-tight mb-2">
          Argument Verification
        </h1>
        <p className="text-gray-500 max-w-xl mx-auto text-sm leading-relaxed">
          Enter a logical argument in natural language. The system uses an LLM to parse and
          formalize it, then independently verifies validity using the{' '}
          <span className="font-semibold text-gray-700">Z3 symbolic solver</span>.
        </p>
        <div className="flex items-center justify-center gap-4 mt-4 text-xs text-gray-400">
          <span className="flex items-center gap-1.5">
            <Cpu className="w-3.5 h-3.5" />
            LLM interprets language
          </span>
          <span className="text-gray-300">→</span>
          <span className="flex items-center gap-1.5">
            <Braces className="w-3.5 h-3.5" />
            Z3 determines validity
          </span>
        </div>
      </div>

      {/* Input */}
      <div className="card p-6">
        <label className="section-title block">Argument Input</label>
        <textarea
          id="argument-input"
          value={argument}
          onChange={e => setArgument(e.target.value)}
          placeholder="Enter your argument here…

Example:
If it rains, the ground becomes wet.
It is raining.
Therefore, the ground is wet."
          rows={6}
          className="w-full resize-y rounded-lg border border-gray-200 bg-gray-50 px-4 py-3 text-sm
                     font-mono text-gray-800 placeholder-gray-400 focus:outline-none
                     focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
        />

        {/* Quick Examples */}
        <div className="mt-3 flex flex-wrap gap-2">
          {EXAMPLES.map(ex => (
            <button
              key={ex.label}
              onClick={() => setArgument(ex.text)}
              className="text-xs px-3 py-1.5 rounded-full border border-gray-200 text-gray-600
                         hover:border-blue-300 hover:text-blue-700 hover:bg-blue-50 transition"
            >
              {ex.label}
            </button>
          ))}
        </div>

        <button
          id="verify-btn"
          onClick={handleVerify}
          disabled={loading || !argument.trim()}
          className="btn-primary mt-4 flex items-center gap-2"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Verifying…
            </>
          ) : (
            'VERIFY ARGUMENT'
          )}
        </button>

        {error && (
          <div className="mt-4 rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}
      </div>

      {/* Results */}
      {result && (
        <div className="space-y-6 animate-slide-up">
          {/* Verdict */}
          <VerdictBanner result={result} />

          {/* Two-column layout for structure + formal */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ArgumentStructure result={result} />
            <FormalLogicDisplay result={result} />
          </div>

          {/* Proof Graph */}
          {result.graph_nodes.length > 0 && (
            <ProofGraph nodes={result.graph_nodes} edges={result.graph_edges} />
          )}

          {/* Proof Steps */}
          {result.proof_steps.length > 0 && (
            <ProofSteps steps={result.proof_steps} />
          )}

          {/* Fallacies + Explanation */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <FallacyReport fallacies={result.fallacies} />
            {result.explanation && <ExplanationBox explanation={result.explanation} />}
          </div>
        </div>
      )}
    </div>
  )
}
