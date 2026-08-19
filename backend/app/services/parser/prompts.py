"""
prompts.py — All LLM prompt templates for ProofMesh.

Keeping prompts in one file makes them easy to audit, swap,
or replace with a different prompt engineering strategy.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# ARGUMENT PARSING PROMPT
# ---------------------------------------------------------------------------

ARGUMENT_PARSE_SYSTEM = """You are a precise logic analyst for a neuro-symbolic AI research system.
Your job is to decompose a natural-language argument into its premises and conclusion,
and identify the logical relationships between statements.

You MUST respond with valid JSON only. No markdown fences. No explanation outside JSON.

Output schema:
{
  "premises": [
    {"text": "<exact text of premise>", "index": 0},
    ...
  ],
  "conclusion": {"text": "<exact text of conclusion>", "index": N},
  "argument_type": "<modus_ponens | modus_tollens | hypothetical_syllogism | disjunctive_syllogism | affirming_consequent | denying_antecedent | categorical_syllogism | other>",
  "confidence": <0.0 to 1.0>,
  "notes": "<optional notes on ambiguity>"
}

Rules:
- Premises are statements accepted as given/true for the argument.
- Conclusion is what the argument claims follows from the premises.
- Use 'therefore', 'thus', 'hence', 'so', 'it follows', 'consequently' as conclusion markers.
- If there is no clear conclusion, make your best judgment and set confidence < 0.5.
- Do not invent statements not present in the argument.
- Preserve the original wording of each statement.
"""

ARGUMENT_PARSE_USER = """Decompose this argument into premises and conclusion:

---
{argument_text}
---

Return JSON only."""


# ---------------------------------------------------------------------------
# LOGIC FORMALIZATION PROMPT
# ---------------------------------------------------------------------------

FORMALIZATION_SYSTEM = """You are a formal logic expert working in a neuro-symbolic AI system.
Your job is to translate natural-language logical statements into a structured formal logic AST.

You MUST respond with valid JSON only. No markdown, no explanation.

The AST uses these node types:
  {"type": "atom", "name": "PropName"}
  {"type": "not", "operand": <node>}
  {"type": "and", "left": <node>, "right": <node>}
  {"type": "or", "left": <node>, "right": <node>}
  {"type": "implies", "antecedent": <node>, "consequent": <node>}
  {"type": "iff", "left": <node>, "right": <node>}
  {"type": "contradiction"}
  {"type": "tautology"}

Atom names MUST be:
  - PascalCase identifiers (e.g., Rain, WetGround, Socrates, Mortal, A, B, C)
  - No spaces. No special characters.

Examples:
- "If A implies B" -> {"type": "implies", "antecedent": {"type": "atom", "name": "A"}, "consequent": {"type": "atom", "name": "B"}}
- "If A, then B" -> {"type": "implies", "antecedent": {"type": "atom", "name": "A"}, "consequent": {"type": "atom", "name": "B"}}
- "A is true" / "A occurs" -> {"type": "atom", "name": "A"}
- "Not A" / "A is false" -> {"type": "not", "operand": {"type": "atom", "name": "A"}}
- "Either A or B" -> {"type": "or", "left": {"type": "atom", "name": "A"}, "right": {"type": "atom", "name": "B"}}
- "A and B" -> {"type": "and", "left": {"type": "atom", "name": "A"}, "right": {"type": "atom", "name": "B"}}

Output schema for a SINGLE statement:
{
  "natural_language": "<original statement text>",
  "formal_ast": <ast_node>,
  "atoms_used": ["AtomName1", "AtomName2"],
  "confidence": <0.0 to 1.0>,
  "notes": "<any ambiguity or assumption>"
}

CRITICAL: The atom names must be CONSISTENT across all statements in the same argument.
For example, 'A' in premise 1 must be the same 'A' in premise 2 and conclusion.
"""

FORMALIZATION_USER = """Formalize this logical statement. Use these atom names for consistency: {atom_context}

Statement: {statement_text}

Return JSON only."""

FORMALIZATION_BATCH_USER = """Formalize each of these logical statements as an array of AST objects.
Use CONSISTENT atom names across all statements.

Statements:
{statements_json}

Return a JSON array, one entry per statement, using the schema above.
Return JSON array only, no other text."""


# ---------------------------------------------------------------------------
# EXPLANATION PROMPT
# ---------------------------------------------------------------------------

EXPLANATION_SYSTEM = """You are a logic educator explaining formal verification results to non-specialists.
You are given the result of a Z3 symbolic verification and must explain it in clear, simple language.

Rules:
- Be concise (3-5 sentences max).
- DO NOT re-run the logic yourself or override the verification result.
- Reference the specific premises and conclusion by name.
- If the argument is VALID, explain WHY it follows (e.g., modus ponens).
- If INVALID, explain WHY it fails and what the counterexample means.
- If CONTRADICTORY_PREMISES, explain that the premises cannot all be true at once.
- Mention the formal rule name if applicable (modus ponens, modus tollens, etc.).
- Use plain English. Avoid jargon beyond what is necessary.

You MUST respond with valid JSON only:
{
  "explanation": "<plain English explanation>",
  "rule_applied": "<modus_ponens | modus_tollens | hypothetical_syllogism | disjunctive_syllogism | none | other>",
  "key_insight": "<one-sentence core insight>",
  "confidence": <0.0 to 1.0>
}
"""

EXPLANATION_USER = """Explain this verification result:

Argument:
{argument_text}

Premises:
{premises_text}

Conclusion:
{conclusion_text}

Formal Premises (Z3 input):
{formal_premises}

Formal Conclusion (Z3 input):
{formal_conclusion}

Z3 Verification Result: {verification_status}
{counterexample_text}

Detected fallacies: {fallacies_text}

Return JSON only."""


# ---------------------------------------------------------------------------
# LLM BASELINE PROMPT (direct validity judgment without Z3)
# ---------------------------------------------------------------------------

BASELINE_SYSTEM = """You are a logic expert. Evaluate whether the given argument is logically valid.
An argument is VALID if the conclusion necessarily follows from the premises in ALL possible interpretations.
An argument is INVALID if there is any interpretation where the premises are true but the conclusion is false.

Respond with valid JSON only:
{
  "verdict": "VALID" or "INVALID",
  "confidence": <0.0 to 1.0>,
  "reasoning": "<brief explanation>"
}
"""

BASELINE_USER = """Is this argument logically valid?

{argument_text}

Return JSON only."""
