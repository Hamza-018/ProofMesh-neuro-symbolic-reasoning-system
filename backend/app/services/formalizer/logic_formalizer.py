"""
logic_formalizer.py — LLM-based NL → Formal Logic AST translator.

Responsibilities:
    1. Takes parsed premises + conclusion (natural language strings).
    2. Calls LLM to translate each into a structured Logic AST JSON.
    3. Parses the JSON back into LogicNode objects using logic_ast.node_from_dict.
    4. Returns FormalizationResult with all nodes + metadata.

The LLM only produces the JSON structure.
All parsing and validation is done in pure Python.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.services.formalizer.logic_ast import LogicNode, Atom, node_from_dict, logic_node_to_str
from app.services.parser.llm_client import LLMClient, LLMClientError
from app.services.parser.prompts import (
    FORMALIZATION_SYSTEM,
    FORMALIZATION_BATCH_USER,
)

logger = logging.getLogger(__name__)


@dataclass
class FormalizedStatement:
    natural_language: str
    formal_node: Optional[LogicNode]
    formal_str: str                      # Human-readable formal string, e.g. "Rain → WetGround"
    atoms_used: List[str]
    confidence: float
    notes: str = ""
    parse_error: Optional[str] = None
    raw_ast_dict: Optional[Dict[str, Any]] = None

    def is_valid(self) -> bool:
        return self.formal_node is not None and self.parse_error is None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "natural_language": self.natural_language,
            "formal_str": self.formal_str,
            "atoms_used": self.atoms_used,
            "confidence": self.confidence,
            "notes": self.notes,
            "parse_error": self.parse_error,
            "raw_ast_dict": self.raw_ast_dict,
        }


@dataclass
class FormalizationResult:
    formalized_premises: List[FormalizedStatement]
    formalized_conclusion: FormalizedStatement
    all_atoms: List[str]
    success: bool
    failed_count: int
    raw_llm_response: str = ""

    def get_premise_nodes(self) -> List[LogicNode]:
        return [
            fs.formal_node
            for fs in self.formalized_premises
            if fs.formal_node is not None
        ]

    def get_conclusion_node(self) -> Optional[LogicNode]:
        return self.formalized_conclusion.formal_node

    def to_dict(self) -> Dict[str, Any]:
        return {
            "formalized_premises": [f.to_dict() for f in self.formalized_premises],
            "formalized_conclusion": self.formalized_conclusion.to_dict(),
            "all_atoms": self.all_atoms,
            "success": self.success,
            "failed_count": self.failed_count,
        }


class FormalizationError(Exception):
    pass


class LogicFormalizer:
    """
    Translates natural-language logical statements into LogicNode AST objects.
    Uses LLM for the NL→JSON step, then pure Python for JSON→AST.
    """

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self._llm = llm_client or LLMClient()

    def _parse_single_result(
        self, raw: Dict[str, Any], original_text: str
    ) -> FormalizedStatement:
        """Convert a single LLM result dict into a FormalizedStatement."""
        natural_language = raw.get("natural_language", original_text)
        ast_dict = raw.get("formal_ast") or raw.get("ast")
        if ast_dict is None and ("type" in raw or "operator" in raw):
            ast_dict = raw
        atoms_used = raw.get("atoms_used", [])
        confidence = float(raw.get("confidence", 0.9 if ast_dict else 0.0))
        notes = raw.get("notes", "")

        if ast_dict is None:
            # Fallback for atomic proposition if text is simple
            safe_atom = "".join(c for c in natural_language if c.isalnum())
            if safe_atom:
                node = Atom(name=safe_atom)
                return FormalizedStatement(
                    natural_language=natural_language,
                    formal_node=node,
                    formal_str=str(node),
                    atoms_used=[safe_atom],
                    confidence=0.7,
                    notes="Atomic fallback",
                    raw_ast_dict={"type": "atom", "name": safe_atom},
                )
            return FormalizedStatement(
                natural_language=natural_language,
                formal_node=None,
                formal_str="[could not formalize]",
                atoms_used=[],
                confidence=confidence,
                notes=notes,
                parse_error=f"LLM could not formalize. Notes: {notes}",
                raw_ast_dict=None,
            )

        try:
            node = node_from_dict(ast_dict)
            formal_str = logic_node_to_str(node)
            return FormalizedStatement(
                natural_language=natural_language,
                formal_node=node,
                formal_str=formal_str,
                atoms_used=atoms_used,
                confidence=confidence,
                notes=notes,
                raw_ast_dict=ast_dict,
            )
        except (ValueError, TypeError) as e:
            logger.warning(f"Failed to parse AST dict for '{natural_language}': {e}")
            return FormalizedStatement(
                natural_language=natural_language,
                formal_node=None,
                formal_str="[parse error]",
                atoms_used=[],
                confidence=confidence,
                notes=notes,
                parse_error=str(e),
                raw_ast_dict=ast_dict,
            )

    async def formalize(
        self,
        premise_texts: List[str],
        conclusion_text: str,
    ) -> FormalizationResult:
        """
        Formalize all premises and the conclusion in a single LLM call.

        Args:
            premise_texts: List of premise strings from the parser.
            conclusion_text: Conclusion string from the parser.

        Returns:
            FormalizationResult with LogicNode objects for each statement.
        """
        all_texts = premise_texts + [conclusion_text]

        statements_json = json.dumps(
            [{"index": i, "text": t} for i, t in enumerate(all_texts)],
            indent=2,
        )

        user_prompt = FORMALIZATION_BATCH_USER.format(
            statements_json=statements_json
        )

        try:
            raw_response = await self._llm.complete(
                system_prompt=FORMALIZATION_SYSTEM,
                user_prompt=user_prompt,
                temperature=0.0,
                max_tokens=3000,
            )
        except LLMClientError as e:
            raise FormalizationError(f"LLM call failed during formalization: {e}") from e

        # The LLM may return a JSON array directly
        try:
            parsed = json.loads(raw_response)
            if isinstance(parsed, dict):
                # Handle case where LLM wraps in an object
                parsed = parsed.get("results", parsed.get("statements", [parsed]))
        except json.JSONDecodeError as e:
            raise FormalizationError(
                f"LLM returned invalid JSON during formalization: {e}. "
                f"Response: {raw_response[:300]}"
            ) from e

        if not isinstance(parsed, list):
            raise FormalizationError(
                f"Expected JSON array, got {type(parsed).__name__}: {raw_response[:200]}"
            )

        # Align results with input texts (LLM might return fewer)
        results: List[FormalizedStatement] = []
        for i, text in enumerate(all_texts):
            if i < len(parsed) and isinstance(parsed[i], dict):
                results.append(self._parse_single_result(parsed[i], text))
            else:
                logger.warning(f"LLM did not return a result for statement {i}: {text!r}")
                results.append(
                    FormalizedStatement(
                        natural_language=text,
                        formal_node=None,
                        formal_str="[missing]",
                        atoms_used=[],
                        confidence=0.0,
                        parse_error="LLM did not return a result for this statement.",
                    )
                )

        formalized_premises = results[: len(premise_texts)]
        formalized_conclusion = results[len(premise_texts)]

        # Collect all atoms
        all_atoms: set[str] = set()
        for fs in results:
            all_atoms.update(fs.atoms_used)

        failed_count = sum(1 for fs in results if not fs.is_valid())
        success = failed_count == 0

        return FormalizationResult(
            formalized_premises=formalized_premises,
            formalized_conclusion=formalized_conclusion,
            all_atoms=sorted(all_atoms),
            success=success,
            failed_count=failed_count,
            raw_llm_response=raw_response,
        )
