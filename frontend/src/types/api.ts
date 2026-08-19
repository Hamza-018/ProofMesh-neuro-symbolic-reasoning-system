// src/types/api.ts — All TypeScript interfaces mirroring the backend Pydantic models

export type VerificationStatus =
  | 'VALID'
  | 'INVALID'
  | 'CONTRADICTORY_PREMISES'
  | 'PARSING_ERROR'
  | 'UNSUPPORTED'
  | 'TIMEOUT'
  | 'UNKNOWN'

export interface PremiseResponse {
  text: string
  index: number
  formal_repr: string | null
  atoms_used: string[]
  confidence: number
  parse_error: string | null
}

export interface ConclusionResponse {
  text: string
  formal_repr: string | null
  atoms_used: string[]
  confidence: number
  parse_error: string | null
}

export interface CounterExampleResponse {
  assignments: Record<string, boolean>
  readable: string
}

export interface VerificationDetailResponse {
  status: VerificationStatus
  is_valid: boolean
  premises_satisfiable: boolean
  counterexample: CounterExampleResponse | null
  elapsed_ms: number
  z3_result_raw: string | null
  error_message: string | null
}

export interface ProofStepResponse {
  step_number: number
  statement_text: string
  formal_repr: string
  is_premise: boolean
  is_conclusion: boolean
  status: string
  explanation: string
  counterexample: Record<string, boolean> | null
  elapsed_ms: number
}

export interface FallacyResponse {
  fallacy_type: string
  confidence: string
  description: string
  evidence: string
}

export interface ExplanationResponse {
  explanation: string
  rule_applied: string
  key_insight: string
  confidence: number
}

export interface GraphNode {
  id: string
  type: string
  position: { x: number; y: number }
  data: {
    label: string
    formalRepr?: string
    status: string
    color: string
    nodeKind: 'premise' | 'inference' | 'conclusion'
    index?: number
  }
}

export interface GraphEdge {
  id: string
  source: string
  target: string
  animated: boolean
  style: Record<string, string | number>
  label: string
}

export interface VerifyResponse {
  argument: string
  parse_confidence: number
  argument_type: string
  parse_notes: string
  premises: PremiseResponse[]
  conclusion: ConclusionResponse
  verification: VerificationDetailResponse
  proof_steps: ProofStepResponse[]
  fallacies: FallacyResponse[]
  explanation: ExplanationResponse | null
  formalization_success: boolean
  formalization_failed_count: number
  all_atoms: string[]
  graph_nodes: GraphNode[]
  graph_edges: GraphEdge[]
}

export interface ExperimentMetrics {
  accuracy: number
  precision: number
  recall: number
  f1: number
  false_positive_rate: number
  false_negative_rate: number
  formalization_success_rate: number
  verification_success_rate: number
  total_examples: number
  correct: number
  true_positives: number
  true_negatives: number
  false_positives: number
  false_negatives: number
  formalization_failures: number
  errors: number
}
