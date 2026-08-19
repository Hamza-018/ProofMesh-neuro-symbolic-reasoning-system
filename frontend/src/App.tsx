import { Routes, Route, NavLink } from 'react-router-dom'
import VerifyPage from './pages/VerifyPage'
import ExperimentsPage from './pages/ExperimentsPage'
import { Brain, FlaskConical, Github } from 'lucide-react'

function NavItem({ to, label }: { to: string; label: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
          isActive
            ? 'bg-blue-50 text-blue-700'
            : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
        }`
      }
    >
      {label}
    </NavLink>
  )
}

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 bg-blue-600 rounded-lg flex items-center justify-center">
              <Brain className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold text-gray-900 tracking-tight">ProofMesh</span>
            <span className="text-xs text-gray-400 font-medium hidden sm:block">
              Neuro-Symbolic Reasoning Verification
            </span>
          </div>
          <nav className="flex items-center gap-1">
            <NavItem to="/" label="Verify" />
            <NavItem to="/experiments" label="Experiments" />
          </nav>
        </div>
      </header>

      {/* Main */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        <Routes>
          <Route path="/" element={<VerifyPage />} />
          <Route path="/experiments" element={<ExperimentsPage />} />
        </Routes>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 mt-16 py-6">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 text-center text-xs text-gray-400">
          ProofMesh — Research prototype. LLM interprets language. Z3 determines validity.
        </div>
      </footer>
    </div>
  )
}
