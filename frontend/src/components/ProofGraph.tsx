import { useCallback } from 'react'
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  type NodeProps,
} from 'reactflow'
import 'reactflow/dist/style.css'
import type { GraphNode, GraphEdge } from '../types/api'

// Custom node components
function PremiseNode({ data }: NodeProps) {
  return (
    <div
      style={{ borderColor: data.color }}
      className="rounded-lg border-2 bg-white shadow-sm px-4 py-3 min-w-[160px] max-w-[220px] text-center"
    >
      <div className="text-xs font-semibold uppercase tracking-wider mb-1" style={{ color: data.color }}>
        Premise {data.index}
      </div>
      <div className="text-xs text-gray-700 leading-snug">{data.label}</div>
      {data.formalRepr && (
        <div className="font-mono text-xs text-gray-500 mt-1.5 bg-gray-50 rounded px-1.5 py-0.5 truncate">
          {data.formalRepr}
        </div>
      )}
    </div>
  )
}

function InferenceNode({ data }: NodeProps) {
  return (
    <div
      style={{ borderColor: data.color, backgroundColor: data.color + '18' }}
      className="rounded-xl border-2 shadow px-5 py-3 min-w-[140px] text-center"
    >
      <div className="text-xs font-bold uppercase tracking-widest mb-0.5" style={{ color: data.color }}>
        {data.label}
      </div>
      <div className="text-xs font-semibold" style={{ color: data.color }}>
        {data.status}
      </div>
    </div>
  )
}

function ConclusionNode({ data }: NodeProps) {
  return (
    <div
      style={{ borderColor: data.color }}
      className="rounded-lg border-2 bg-white shadow-sm px-4 py-3 min-w-[160px] max-w-[220px] text-center"
    >
      <div className="text-xs font-semibold uppercase tracking-wider mb-1" style={{ color: data.color }}>
        Conclusion
      </div>
      <div className="text-xs text-gray-700 leading-snug">{data.label}</div>
      {data.formalRepr && (
        <div className="font-mono text-xs text-gray-500 mt-1.5 bg-gray-50 rounded px-1.5 py-0.5 truncate">
          {data.formalRepr}
        </div>
      )}
    </div>
  )
}

const nodeTypes = {
  premiseNode: PremiseNode,
  inferenceNode: InferenceNode,
  conclusionNode: ConclusionNode,
}

interface ProofGraphProps {
  nodes: GraphNode[]
  edges: GraphEdge[]
}

export default function ProofGraph({ nodes: initialNodes, edges: initialEdges }: ProofGraphProps) {
  const [nodes, , onNodesChange] = useNodesState(initialNodes as any)
  const [edges, , onEdgesChange] = useEdgesState(initialEdges as any)

  return (
    <div className="card p-0 overflow-hidden">
      <div className="px-6 pt-5 pb-3 border-b border-gray-100">
        <div className="section-title mb-0">Proof Graph</div>
        <p className="text-xs text-gray-400">
          Visual representation of the logical reasoning structure
        </p>
      </div>
      <div style={{ height: 320 }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.3 }}
          attributionPosition="bottom-right"
        >
          <Background color="#e5e7eb" gap={20} />
          <Controls />
          <MiniMap nodeStrokeWidth={3} />
        </ReactFlow>
      </div>
    </div>
  )
}
