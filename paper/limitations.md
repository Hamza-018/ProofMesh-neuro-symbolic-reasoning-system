# Limitations & Boundary Conditions

## 1. Logic Expressivity Boundaries
- **Propositional Expressivity**: ProofMesh currently addresses zeroth-order propositional logic $\mathcal{L}_P$. Arguments requiring first-order quantification ($\forall x, \exists x$), higher-order relations, arithmetic constraints, or modal/temporal logic are outside the current AST grammar.
- **Enthymematic & Implicit Premises**: Arguments relying on common-sense world knowledge without explicit stated premises cannot be proven valid unless the parser surfaces the tacit assumption.

## 2. Solver Complexity & Decidability
- Propositional SAT is NP-complete. While modern CDCL solvers (such as Z3) easily solve problems with hundreds of boolean variables in milliseconds, worst-case exponential latency is mitigated via a strict configurable timeout (`Z3_TIMEOUT_MS = 5000`).

## 3. Epistemic Independence of LLM
- If the translation from natural language to formal AST is flawed, the SMT solver proves the properties of the formal model, not the original natural-language utterance. The semantic faithfulness checker reduces this gap but cannot guarantee formal isomorphism in pathological linguistic edge cases.
