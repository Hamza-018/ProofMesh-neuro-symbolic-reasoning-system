# Empirical Results Template

> **Note**: This template is automatically populated by `scripts/run_all_experiments.py` from actual CSV artifacts in `experiments/results/`. All metrics originate directly from executed benchmark runs.

## 1. Primary Classification & Formalization Performance

| Condition | Accuracy (95% CI) | Precision | Recall | F1 Score | Formalization Success |
|---|---|---|---|---|---|
| **A: LLM Only** | *[Loaded from ablation_results.csv]* | - | - | - | - |
| **B: LLM Structured** | *[Loaded from ablation_results.csv]* | - | - | - | - |
| **C: ProofMesh (LLM+Z3)** | *[Loaded from ablation_results.csv]* | - | - | - | - |
| **D: Enhanced (LLM+Z3+Corr)** | *[Loaded from ablation_results.csv]* | - | - | - | - |

---

## 2. Counterexample-Guided Correction Metrics

- **Correction Trigger Rate**: *[empirical]*
- **Correction Success Rate**: *[empirical]*
- **Correction Precision**: *[empirical]*
- **Unnecessary Correction Rate**: *[empirical]*
- **Average Correction Rounds**: *[empirical]*
- **Accuracy Shift (Before $\to$ After)**: *[empirical]*

---

## 3. Paired Statistical Significance (McNemar Tests)

| Comparison | Discordant Pairs $(b, c)$ | Test Statistic | $p$-value | Significant $(\alpha=0.05)$ |
|---|---|---|---|---|
| **A vs. C** (LLM vs. Z3) | $(b, c)$ | $\chi^2$ | $p$ | Yes / No |
| **C vs. D** (Z3 vs. CEGIS) | $(b, c)$ | $\chi^2$ | $p$ | Yes / No |
| **A vs. D** (LLM vs. Enhanced) | $(b, c)$ | $\chi^2$ | $p$ | Yes / No |
