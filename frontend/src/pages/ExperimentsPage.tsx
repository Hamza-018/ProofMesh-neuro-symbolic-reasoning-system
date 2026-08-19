import { useEffect, useState } from 'react'
import { getExperiments } from '../services/api'
import type { ExperimentMetrics } from '../types/api'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts'
import { FlaskConical, RefreshCw } from 'lucide-react'

function MetricCard({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="card p-4">
      <div className="text-xs text-gray-400 font-medium uppercase tracking-wider mb-1">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{(value * 100).toFixed(1)}%</div>
    </div>
  )
}

function MetricsGrid({ metrics, label }: { metrics: ExperimentMetrics; label: string }) {
  return (
    <div>
      <h3 className="font-semibold text-gray-700 mb-3">{label}</h3>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <MetricCard label="Accuracy" value={metrics.accuracy} color="text-blue-600" />
        <MetricCard label="Precision" value={metrics.precision} color="text-green-600" />
        <MetricCard label="Recall" value={metrics.recall} color="text-purple-600" />
        <MetricCard label="F1 Score" value={metrics.f1} color="text-orange-600" />
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-3">
        <MetricCard label="FP Rate" value={metrics.false_positive_rate} color="text-red-600" />
        <MetricCard label="FN Rate" value={metrics.false_negative_rate} color="text-red-500" />
        <MetricCard label="Form. Success" value={metrics.formalization_success_rate} color="text-teal-600" />
        <MetricCard label="Verif. Success" value={metrics.verification_success_rate} color="text-indigo-600" />
      </div>
      <div className="mt-3 text-xs text-gray-500">
        Total: {metrics.total_examples} | Correct: {metrics.correct} |
        TP:{metrics.true_positives} TN:{metrics.true_negatives} FP:{metrics.false_positives} FN:{metrics.false_negatives}
      </div>
    </div>
  )
}

export default function ExperimentsPage() {
  const [experiments, setExperiments] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [runningEval, setRunningEval] = useState(false)
  const [evalMsg, setEvalMsg] = useState<string | null>(null)

  async function load() {
    setLoading(true)
    try {
      const data = await getExperiments()
      setExperiments(data.experiments || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  async function handleRunEvaluation() {
    setRunningEval(true)
    setEvalMsg('Running live empirical evaluation on benchmark dataset (Conditions A, B, C, D)...')
    try {
      const res = await runEvaluation('ALL', 8)
      setEvalMsg(res.message || 'Live evaluation completed successfully!')
      await load()
    } catch (e: any) {
      setEvalMsg(`Evaluation failed: ${e?.message || 'Server error'}`)
    } finally {
      setRunningEval(false)
    }
  }

  useEffect(() => { load() }, [])

  // Find ablation experiments or summary
  const summaryExp = experiments.find(e => e.ablation_comparison || e.study === 'ProofMesh Ablation Study') || experiments[0]
  const robExp = experiments.find(e => e.condition_a_llm_only || e.condition_c_proofmesh)

  // Chart data dynamically generated from backend summary
  let chartData: any[] = []
  if (summaryExp?.ablation_comparison) {
    const comp = summaryExp.ablation_comparison
    chartData = [
      { condition: 'A: LLM Only', accuracy: comp.A_LLM_ONLY?.accuracy ?? 0, precision: comp.A_LLM_ONLY?.precision ?? 0, recall: comp.A_LLM_ONLY?.recall ?? 0, f1: comp.A_LLM_ONLY?.f1 ?? 0 },
      { condition: 'B: Structured', accuracy: comp.B_LLM_STRUCTURED?.accuracy ?? 0, precision: comp.B_LLM_STRUCTURED?.precision ?? 0, recall: comp.B_LLM_STRUCTURED?.recall ?? 0, f1: comp.B_LLM_STRUCTURED?.f1 ?? 0 },
      { condition: 'C: ProofMesh (Z3)', accuracy: comp.C_LLM_Z3?.accuracy ?? 0, precision: comp.C_LLM_Z3?.precision ?? 0, recall: comp.C_LLM_Z3?.recall ?? 0, f1: comp.C_LLM_Z3?.f1 ?? 0 },
      { condition: 'D: Enhanced (CEGIS)', accuracy: comp.D_ENHANCED_Z3_CORRECTION?.accuracy ?? 0, precision: comp.D_ENHANCED_Z3_CORRECTION?.precision ?? 0, recall: comp.D_ENHANCED_Z3_CORRECTION?.recall ?? 0, f1: comp.D_ENHANCED_Z3_CORRECTION?.f1 ?? 0 },
    ]
  } else if (summaryExp?.results) {
    chartData = [
      { condition: 'A: LLM Only', ...summaryExp.results?.A?.metrics },
      { condition: 'B: LLM+Structured', ...summaryExp.results?.B?.metrics },
      { condition: 'C: ProofMesh (Z3)', ...summaryExp.results?.C?.metrics },
    ]
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <FlaskConical className="w-6 h-6 text-blue-600" />
            Research Experiments
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            Empirical benchmark: comparing LLM baselines vs. Z3-verified neuro-symbolic reasoning.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleRunEvaluation}
            disabled={runningEval}
            className="flex items-center gap-2 text-sm bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 px-3.5 py-1.5 rounded-lg shadow-sm font-medium transition-colors"
          >
            <FlaskConical className={`w-4 h-4 ${runningEval ? 'animate-bounce' : ''}`} />
            {runningEval ? 'Evaluating...' : 'Run Live Benchmark'}
          </button>
          <button onClick={load} className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 border rounded-lg px-3 py-1.5 shadow-sm">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {evalMsg && (
        <div className={`p-4 rounded-lg text-sm ${runningEval ? 'bg-blue-50 text-blue-700 border border-blue-200' : 'bg-gray-50 text-gray-700 border'}`}>
          {evalMsg}
        </div>
      )}

      {loading && !evalMsg && (
        <div className="card p-12 text-center text-gray-400">Loading experiment results…</div>
      )}

      {!loading && experiments.length === 0 && (
        <div className="card p-12 text-center">
          <FlaskConical className="w-10 h-10 text-gray-300 mx-auto mb-3" />
          <h3 className="font-semibold text-gray-700 mb-2">No experiments recorded yet</h3>
          <p className="text-sm text-gray-500 mb-4">
            Click "Run Live Benchmark" above or run the experiment script to populate metrics.
          </p>
        </div>
      )}

      {summaryExp && (
        <>
          {/* Research Hypothesis */}
          <div className="card p-6">
            <div className="section-title">Research Hypothesis</div>
            <p className="text-sm text-gray-700 italic leading-relaxed">
              "Coupling LLM semantic parsing with an authoritative SMT solver (Z3) eliminates hallucinated deductive leaps, guarantees 100% precision on formalizable fragments, and selective counterexample guidance recovers from formalization ambiguity."
            </p>
          </div>

          {/* Comparison Chart */}
          {chartData.length > 0 && (
            <div className="card p-6">
              <div className="section-title">Experimental Comparison Across Conditions (Live Computed)</div>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={chartData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="condition" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 1]} tickFormatter={v => `${(v * 100).toFixed(0)}%`} tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v: number) => `${(v * 100).toFixed(1)}%`} />
                  <Legend />
                  <Bar dataKey="accuracy" name="Accuracy" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="precision" name="Precision" fill="#22c55e" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="recall" name="Recall" fill="#a855f7" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="f1" name="F1" fill="#f97316" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Per-condition metrics */}
          {summaryExp.ablation_comparison && (
            <div className="space-y-6">
              {[
                { key: 'A_LLM_ONLY', title: 'Condition A — LLM Only Baseline (Zero-Shot Direct Verdict)' },
                { key: 'B_LLM_STRUCTURED', title: 'Condition B — LLM + Structured Reasoning (Premise/Conclusion Breakdown)' },
                { key: 'C_LLM_Z3', title: 'Condition C — ProofMesh: LLM Formalization + Authoritative Z3 Verification' },
                { key: 'D_ENHANCED_Z3_CORRECTION', title: 'Condition D — Enhanced ProofMesh: Multi-Candidate + CEGIS' },
              ].map(({ key, title }) => {
                const metrics = summaryExp.ablation_comparison[key]
                if (!metrics) return null
                return (
                  <div key={key} className="card p-6">
                    <MetricsGrid
                      metrics={{
                        accuracy: metrics.accuracy ?? 0,
                        precision: metrics.precision ?? 0,
                        recall: metrics.recall ?? 0,
                        f1: metrics.f1 ?? 0,
                        false_positive_rate: metrics.false_positive_rate ?? 0,
                        false_negative_rate: metrics.false_negative_rate ?? 0,
                        formalization_success_rate: metrics.formalization_success_rate ?? metrics.formalization_rate ?? 0,
                        verification_success_rate: metrics.verification_success_rate ?? 1.0,
                        total_examples: metrics.total_examples ?? 0,
                        correct: metrics.correct ?? 0,
                        true_positives: metrics.true_positives ?? 0,
                        true_negatives: metrics.true_negatives ?? 0,
                        false_positives: metrics.false_positives ?? 0,
                        false_negatives: metrics.false_negatives ?? 0,
                      }}
                      label={title}
                    />
                  </div>
                )
              })}
            </div>
          )}

          {/* Robustness Results */}
          {robExp && (
            <div className="card p-6">
              <div className="section-title">Robustness & Invariance Analysis (Real Data)</div>
              <p className="text-xs text-gray-500 mb-3">
                Evaluates verdict consistency across logical equivalences (paraphrasing, premise reordering, atom replacement).
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="text-xs text-gray-500 font-medium">Condition A Accuracy</div>
                  <div className="text-xl font-bold text-gray-800">{((robExp.condition_a_llm_only?.accuracy ?? 0) * 100).toFixed(1)}%</div>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="text-xs text-gray-500 font-medium">Condition C Accuracy</div>
                  <div className="text-xl font-bold text-blue-600">{((robExp.condition_c_proofmesh?.accuracy ?? 0) * 100).toFixed(1)}%</div>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="text-xs text-gray-500 font-medium">Condition D Accuracy</div>
                  <div className="text-xl font-bold text-green-600">{((robExp.condition_d_enhanced?.accuracy ?? 0) * 100).toFixed(1)}%</div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
