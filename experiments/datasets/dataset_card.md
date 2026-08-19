# Dataset Card: ProofMesh Propositional Deductive Benchmark (PDB-230)

## 1. Dataset Summary
- **Name**: ProofMesh Propositional Deductive Benchmark (`PDB-230`)
- **Version**: 1.0.0
- **Total Examples**: 230
- **Logic Fragment**: Classical Propositional Logic ($\mathcal{L}_P$)
- **Supported Connectives**: $\neg$ (Not), $\wedge$ (And), $\vee$ (Or), $\to$ (Implies), $\leftrightarrow$ (Iff)
- **Primary Task**: Binary logical validity classification ($\text{VALID}$ vs. $\text{INVALID}$) with formal countermodel generation.

---

## 2. Construction Methodology (Formal-First)

To strictly prevent label ambiguity and natural-language hallucinations, this dataset employs a **formal-first programmatic pipeline**:

1. **Formal Logic AST Construction**: Logical structures are instantiated directly as programmatic ASTs (`Atom`, `Not`, `And`, `Or`, `Implies`, `Iff`).
2. **Symbolic SMT Ground-Truth Verification**: Every formal instance is converted to SMT-LIB2 boolean assertions and solved using the Z3 Theorem Prover. The mathematical entailment $\bigwedge \text{Premises} \models \text{Conclusion}$ is checked via the unsatisfiability of $\bigwedge \text{Premises} \wedge \neg\text{Conclusion}$.
3. **Controlled Natural-Language Realization**: Domain-grounded natural-language statements are generated using diversified semantic templates across 20 distinct real-world contexts (meteorology, medical diagnosis, software engineering, economics, physics, security).
4. **Leakage & Contamination Isolation**: Evaluated models are only provided with the natural language text (`argument`, `premises_text`, `conclusion_text`). The formal AST (`formal_gold`) and symbolic solver results (`ground_truth`) are strictly quarantined during evaluation.

---

## 3. Dataset Distribution & Complexity Taxonomy

| Complexity Level | Steps | Atom Count | Logical Patterns | Example Count |
|---|---|---|---|---|
| **L1 (Atomic Inference)** | 1 | 2 | Modus Ponens, Modus Tollens, Affirming Consequent, Denying Antecedent, Circular Reasoning | 90 |
| **L2 (Binary Connectives)** | 2 | 2–3 | Hypothetical Syllogism, Disjunctive Syllogism, Affirming Disjunct, Biconditional MP, Contradictory Premises | 80 |
| **L3 (Multi-Step Chains)** | 3 | 4 | 4-node Deductive Chains, Non-Sequitur Broken Chains | 40 |
| **L4 (Complex & Distractors)** | 3+ | 4 | Nested Disjunctive Implications with Irrelevant Distractor Premises | 20 |
| **Total** | | | | **230** |

---

## 4. Class Balance
- **VALID**: 130 examples (56.5%)
- **INVALID / CONTRADICTORY**: 100 examples (43.5%)

---

## 5. Intended Uses & Limitations
- **Intended Use**: Evaluating LLM formalization fidelity, comparing symbolic verification against direct LLM generation, assessing counterexample-guided self-correction.
- **Limitations**: Restricted to propositional logic. Does not cover First-Order Logic quantifiers ($\forall, \exists$) or modal operators.
