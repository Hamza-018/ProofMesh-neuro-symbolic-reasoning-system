# ProofMesh Research Paper Documentation & Methodology

This directory contains the formal research documentation, methodology, experimental protocol, and reproducibility materials for the paper:

> **"Coupling LLM-Based Reasoning with SMT Solvers: Empirical Validation and Counterexample-Guided Formalization Correction"**

## Directory Structure
- [`research_question.md`](research_question.md): Formal research hypotheses and core problem statement.
- [`methodology.md`](methodology.md): System architecture, logic AST semantics, semantic faithfulness check, and selective CEGIS correction loop.
- [`experiment_protocol.md`](experiment_protocol.md): 4-condition experimental design (A, B, C, D), ablation controls, and statistical testing framework.
- [`results_template.md`](results_template.md): Structured tables for empirical metrics, McNemar tests, bootstrap CIs, and error taxonomy breakdowns.
- [`limitations.md`](limitations.md): Soundness boundaries, fragment constraints (propositional logic), and solver time complexity.
- [`reproducibility.md`](reproducibility.md): Deterministic reproduction instructions, environment specifications, seed controls, and prompt versions.
