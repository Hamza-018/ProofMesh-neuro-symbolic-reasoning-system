# Experimental Protocol & Evaluation Design

## 1. Experimental Conditions

| Condition | Architecture | Description |
|---|---|---|
| **A: LLM Only** | Zero-Shot Direct | Natural language argument passed to LLM; returns binary validity verdict. |
| **B: LLM Structured** | Step-by-Step Chain-of-Thought | LLM performs natural-language deduction before stating verdict. |
| **C: ProofMesh** | LLM + Z3 SMT Solver | Natural language parsed to Logic AST and verified via Z3. |
| **D: Enhanced ProofMesh** | LLM + Z3 + CEGIS Correction | Condition C augmented with Semantic Faithfulness and selective counterexample correction. |

---

## 2. Statistical Testing Protocols

### 2.1 Paired McNemar Test
To test whether condition differences are statistically significant without normality assumptions on binary matched outcomes:
$$\chi^2 = \frac{(|b - c| - 1)^2}{b + c} \quad (\text{for } b+c \ge 25)$$
where $b$ is Condition 1 correct / Condition 2 incorrect, and $c$ is Condition 1 incorrect / Condition 2 correct. Exact binomial testing is used for $b+c < 25$.

### 2.2 Non-Parametric Bootstrap Confidence Intervals
Percentile bootstrap with $B = 2,000$ iterations at $\alpha = 0.05$ (95% CI) for Accuracy, F1, and Precision.

### 2.3 Calibration Metrics
- **Expected Calibration Error (ECE)** with $M=10$ equal-width probability bins.
- **Brier Score**: $\frac{1}{N} \sum_{i=1}^N (p_i - y_i)^2$.
