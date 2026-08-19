# Research Question & Theoretical Hypotheses

## 1. Primary Research Question
> **"Does coupling LLM-based natural-language reasoning with symbolic formal verification improve the reliability and robustness of logical validity judgments compared with LLM-only reasoning, and can solver-generated counterexamples help detect and correct erroneous LLM formalizations?"**

---

## 2. Core Theoretical Hypotheses

### Hypothesis 1: Symbolic Entailment Authority ($H_1$)
- **Statement**: Offloading validity verification to a sound and complete SMT solver (Z3) eliminates logical hallucinations and achieves $100\%$ precision on valid propositional deductions given accurate formal translation, significantly outperforming unconstrained autoregressive generation ($p < 0.05$ via paired McNemar test).
- **Metric**: Precision and False Positive Rate on invalid arguments.

### Hypothesis 2: Counterexample-Guided Correction Efficacy ($H_2$)
- **Statement**: Solver-generated valuation models (SAT countermodels) provide concrete semantic refutations that can guide an LLM to identify and correct formalization mistranslations without corrupting genuine counterexamples.
- **Metric**: Correction Success Rate, Correction Precision, and reduction in Formalization Error Rate.

### Hypothesis 3: Structural Transformation Invariance ($H_3$)
- **Statement**: Neuro-symbolic verification preserves invariant validity judgments under surface paraphrasing, premise reordering, and lexical perturbations, exhibiting lower performance degradation than purely generative baselines.
- **Metric**: Transformation Consistency Rate across 6 perturbation classes.
