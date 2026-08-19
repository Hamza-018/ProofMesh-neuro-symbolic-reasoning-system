"""
logic_ast.py — Pure Python logic AST representation.

This module defines the abstract syntax tree for propositional logic.
It is completely independent of Z3 and any LLM library.

Supported constructs:
    Atom        — propositional variable (e.g., "Rain")
    Not         — logical negation
    And         — logical conjunction
    Or          — logical disjunction
    Implies     — logical implication (→)
    Iff         — biconditional (↔)
    Contradiction — ⊥ (always false)
    Tautology   — ⊤ (always true)

All nodes are immutable dataclasses.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from enum import Enum


class NodeType(str, Enum):
    ATOM = "atom"
    NOT = "not"
    AND = "and"
    OR = "or"
    IMPLIES = "implies"
    IFF = "iff"
    CONTRADICTION = "contradiction"
    TAUTOLOGY = "tautology"


@dataclass(frozen=True)
class Atom:
    """A propositional variable. Name should be a valid identifier."""
    name: str
    node_type: NodeType = field(default=NodeType.ATOM, init=False)

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"Atom({self.name!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "atom", "name": self.name}


@dataclass(frozen=True)
class Not:
    """Logical negation: ¬operand"""
    operand: LogicNode
    node_type: NodeType = field(default=NodeType.NOT, init=False)

    def __str__(self) -> str:
        return f"¬{self.operand}"

    def __repr__(self) -> str:
        return f"Not({self.operand!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "not", "operand": _node_to_dict(self.operand)}


@dataclass(frozen=True)
class And:
    """Logical conjunction: left ∧ right"""
    left: LogicNode
    right: LogicNode
    node_type: NodeType = field(default=NodeType.AND, init=False)

    def __str__(self) -> str:
        return f"({self.left} ∧ {self.right})"

    def __repr__(self) -> str:
        return f"And({self.left!r}, {self.right!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "and",
            "left": _node_to_dict(self.left),
            "right": _node_to_dict(self.right),
        }


@dataclass(frozen=True)
class Or:
    """Logical disjunction: left ∨ right"""
    left: LogicNode
    right: LogicNode
    node_type: NodeType = field(default=NodeType.OR, init=False)

    def __str__(self) -> str:
        return f"({self.left} ∨ {self.right})"

    def __repr__(self) -> str:
        return f"Or({self.left!r}, {self.right!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "or",
            "left": _node_to_dict(self.left),
            "right": _node_to_dict(self.right),
        }


@dataclass(frozen=True)
class Implies:
    """Logical implication: antecedent → consequent"""
    antecedent: LogicNode
    consequent: LogicNode
    node_type: NodeType = field(default=NodeType.IMPLIES, init=False)

    def __str__(self) -> str:
        return f"({self.antecedent} → {self.consequent})"

    def __repr__(self) -> str:
        return f"Implies({self.antecedent!r}, {self.consequent!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "implies",
            "antecedent": _node_to_dict(self.antecedent),
            "consequent": _node_to_dict(self.consequent),
        }


@dataclass(frozen=True)
class Iff:
    """Biconditional: left ↔ right"""
    left: LogicNode
    right: LogicNode
    node_type: NodeType = field(default=NodeType.IFF, init=False)

    def __str__(self) -> str:
        return f"({self.left} ↔ {self.right})"

    def __repr__(self) -> str:
        return f"Iff({self.left!r}, {self.right!r})"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "iff",
            "left": _node_to_dict(self.left),
            "right": _node_to_dict(self.right),
        }


@dataclass(frozen=True)
class Contradiction:
    """Logical contradiction: ⊥ (always false)"""
    node_type: NodeType = field(default=NodeType.CONTRADICTION, init=False)

    def __str__(self) -> str:
        return "⊥"

    def __repr__(self) -> str:
        return "Contradiction()"

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "contradiction"}


@dataclass(frozen=True)
class Tautology:
    """Logical tautology: ⊤ (always true)"""
    node_type: NodeType = field(default=NodeType.TAUTOLOGY, init=False)

    def __str__(self) -> str:
        return "⊤"

    def __repr__(self) -> str:
        return "Tautology()"

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "tautology"}


# Type alias for any logic node
LogicNode = Union[Atom, Not, And, Or, Implies, Iff, Contradiction, Tautology]


def _node_to_dict(node: LogicNode) -> Dict[str, Any]:
    """Convert a LogicNode to a JSON-serializable dictionary."""
    return node.to_dict()


def node_from_dict(d: Any) -> LogicNode:
    """
    Reconstruct a LogicNode from a dictionary or string shorthand.

    Supports standard schema as well as operator aliases (e.g. 'operator': '→', 'left'/'right').
    """
    if isinstance(d, str):
        # Shorthand string atom
        safe = "".join(c if c.isalnum() or c == "_" else "_" for c in d.strip())
        if not safe:
            raise ValueError(f"Atom name produced empty identifier from: {d!r}")
        return Atom(name=safe)

    if not isinstance(d, dict):
        raise ValueError(f"Expected dict or string, got {type(d)}: {d!r}")

    # Determine node type from 'type', 'node_type', or 'operator'
    t = str(d.get("type") or d.get("node_type") or d.get("operator") or "").strip().lower()

    if t in ("atom", ""):
        name = d.get("name") or d.get("value") or d.get("atom")
        if not name or not isinstance(name, str):
            # Check if there is an operator field
            op = str(d.get("operator", "")).strip()
            if op in ("→", "->", "implies", "=>"):
                t = "implies"
            elif op in ("∧", "&", "and"):
                t = "and"
            elif op in ("∨", "|", "or"):
                t = "or"
            elif op in ("¬", "~", "not", "!"):
                t = "not"
            elif op in ("↔", "<->", "iff", "<=>"):
                t = "iff"
            else:
                raise ValueError(f"Atom requires a non-empty string 'name', got: {d!r}")
        else:
            safe_name = "".join(c if c.isalnum() or c == "_" else "_" for c in name.strip())
            if not safe_name:
                raise ValueError(f"Atom name produced empty identifier from: {name!r}")
            return Atom(name=safe_name)

    if t in ("not", "¬", "~", "!"):
        operand_dict = d.get("operand") if "operand" in d else (d.get("child") or d.get("left") or d.get("target"))
        if operand_dict is None:
            raise ValueError(f"'not' node requires 'operand', got: {d!r}")
        return Not(operand=node_from_dict(operand_dict))

    elif t in ("and", "∧", "&"):
        left = d.get("left") or d.get("lhs")
        right = d.get("right") or d.get("rhs")
        if left is None or right is None:
            raise ValueError(f"'and' node requires 'left' and 'right', got: {d!r}")
        return And(left=node_from_dict(left), right=node_from_dict(right))

    elif t in ("or", "∨", "|"):
        left = d.get("left") or d.get("lhs")
        right = d.get("right") or d.get("rhs")
        if left is None or right is None:
            raise ValueError(f"'or' node requires 'left' and 'right', got: {d!r}")
        return Or(left=node_from_dict(left), right=node_from_dict(right))

    elif t in ("implies", "→", "->", "=>", "implication"):
        ant = d.get("antecedent") if "antecedent" in d else (d.get("left") or d.get("lhs"))
        con = d.get("consequent") if "consequent" in d else (d.get("right") or d.get("rhs"))
        if ant is None or con is None:
            raise ValueError(f"'implies' node requires 'antecedent' and 'consequent', got: {d!r}")
        return Implies(antecedent=node_from_dict(ant), consequent=node_from_dict(con))

    elif t in ("iff", "↔", "<->", "<=>", "biconditional"):
        left = d.get("left") or d.get("lhs") or d.get("antecedent")
        right = d.get("right") or d.get("rhs") or d.get("consequent")
        if left is None or right is None:
            raise ValueError(f"'iff' node requires 'left' and 'right', got: {d!r}")
        return Iff(left=node_from_dict(left), right=node_from_dict(right))

    elif t in ("contradiction", "⊥", "false"):
        return Contradiction()

    elif t in ("tautology", "⊤", "true"):
        return Tautology()

    else:
        raise ValueError(f"Unknown node type: {t!r} in {d!r}")


def collect_atoms(node: LogicNode) -> set[str]:
    """Collect all atomic proposition names that appear in a logic tree."""
    if isinstance(node, Atom):
        return {node.name}
    elif isinstance(node, Not):
        return collect_atoms(node.operand)
    elif isinstance(node, (And, Or, Iff)):
        return collect_atoms(node.left) | collect_atoms(node.right)
    elif isinstance(node, Implies):
        return collect_atoms(node.antecedent) | collect_atoms(node.consequent)
    elif isinstance(node, (Contradiction, Tautology)):
        return set()
    else:
        return set()


def logic_node_to_str(node: LogicNode) -> str:
    """Human-readable string with standard logic symbols."""
    return str(node)


def logic_node_to_json(node: LogicNode) -> str:
    """Serialize a LogicNode to a JSON string."""
    return json.dumps(_node_to_dict(node), indent=2)
