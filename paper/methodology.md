# System Architecture & Formal Methodology

## 1. Propositional Logic Fragment & Grammar
ProofMesh operates over classical propositional logic $\mathcal{L}_P$ defined inductively:
$$\phi, \psi ::= P \mid \neg \phi \mid \phi \wedge \psi \mid \phi \vee \psi \mid \phi \to \psi \mid \phi \leftrightarrow \psi \mid \bot \mid \top$$
where $P \in \mathcal{P}$ is an atomic proposition variable.

---

## 2. Symbolic Verification Engine (Z3)
Given a premise set $\Gamma = \{P_1, \dots, P_k\}$ and a conclusion $C$, validity is formally equivalent to:
$$\Gamma \models C \iff \bigwedge_{i=1}^k P_i \to C \text{ is a tautology} \iff \bigwedge_{i=1}^k P_i \wedge \neg C \text{ is UNSAT}$$

The Z3 SMT solver is invoked with assertions $\Gamma \cup \{\neg C\}$:
- **UNSAT**: The argument is logically **VALID**. Minimal unsatisfiable core (Unsat Core) is extracted to identify necessary premises.
- **SAT**: The argument is **INVALID**. Z3 extracts a satisfying valuation $\mathcal{M}: \mathcal{P} \to \{\text{True}, \text{False}\}$ as a formal countermodel.

---

## 3. Selective Counterexample-Guided Correction (CEGIS)

```
Natural Language Argument
        ↓
LLM Formalizer
        ↓
Formal Logic AST
        ↓
Z3 SMT Solver ──[UNSAT]──> VALID (Accepted)
        ↓ [SAT]
Countermodel Valuation M
        ↓
Semantic Faithfulness Analysis
  (Is M a real counterexample to the natural-language argument?)
        ├──[FAITHFUL]─────────> GENUINE INVALID (Accepted)
        └──[NOT_FAITHFUL]─────> Correction LLM (Prompt with M + Critique)
                                      ↓
                                Corrected AST
                                      ↓
                                   Z3 Solver (Max 2 Rounds)
```

### Critical Epistemic Principle
A Z3 SAT result **does NOT imply the formalization is incorrect**. It only implies that the premises do not entail the conclusion. The Semantic Faithfulness module acts as an epistemic arbiter, separating genuinely invalid arguments from translation errors.
