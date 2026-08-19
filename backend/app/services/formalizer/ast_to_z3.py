"""
ast_to_z3.py — Convert LogicAST nodes to Z3 expressions.

This is the ONLY file in the codebase that imports z3.
The separation is intentional: the AST layer is pure Python,
and Z3 is only introduced at the verification boundary.

Usage:
    from app.services.formalizer.ast_to_z3 import ASTToZ3Converter

    converter = ASTToZ3Converter()
    z3_expr = converter.convert(logic_node)
    z3_vars = converter.get_bool_vars()
"""

from __future__ import annotations

from typing import Dict

import z3

from app.services.formalizer.logic_ast import (
    Atom, Not, And, Or, Implies, Iff,
    Contradiction, Tautology, LogicNode, collect_atoms
)


class ASTToZ3Converter:
    """
    Converts LogicAST nodes to Z3 boolean expressions.

    Maintains a shared pool of Z3 Bool variables so the same
    atom name always maps to the same Z3 variable within a
    single verification context.

    Usage:
        converter = ASTToZ3Converter()
        z3_expr = converter.convert(node)
    """

    def __init__(self):
        # Pool of Bool variables: atom_name → z3.BoolRef
        self._bool_vars: Dict[str, z3.BoolRef] = {}

    def get_bool_vars(self) -> Dict[str, z3.BoolRef]:
        """Return all Z3 Bool variables created during conversion."""
        return dict(self._bool_vars)

    def _get_or_create_var(self, name: str) -> z3.BoolRef:
        if name not in self._bool_vars:
            self._bool_vars[name] = z3.Bool(name)
        return self._bool_vars[name]

    def convert(self, node: LogicNode) -> z3.BoolRef:
        """
        Convert a LogicNode to a Z3 BoolRef.

        Raises:
            TypeError: if an unknown node type is encountered.
        """
        if isinstance(node, Atom):
            return self._get_or_create_var(node.name)

        elif isinstance(node, Not):
            return z3.Not(self.convert(node.operand))

        elif isinstance(node, And):
            return z3.And(self.convert(node.left), self.convert(node.right))

        elif isinstance(node, Or):
            return z3.Or(self.convert(node.left), self.convert(node.right))

        elif isinstance(node, Implies):
            return z3.Implies(
                self.convert(node.antecedent),
                self.convert(node.consequent)
            )

        elif isinstance(node, Iff):
            left_z3 = self.convert(node.left)
            right_z3 = self.convert(node.right)
            # A ↔ B  ≡  (A → B) ∧ (B → A)
            return z3.And(
                z3.Implies(left_z3, right_z3),
                z3.Implies(right_z3, left_z3)
            )

        elif isinstance(node, Contradiction):
            return z3.BoolVal(False)

        elif isinstance(node, Tautology):
            return z3.BoolVal(True)

        else:
            raise TypeError(f"Unknown LogicNode type: {type(node).__name__}")


def nodes_to_z3(nodes: list[LogicNode]) -> tuple[list[z3.BoolRef], ASTToZ3Converter]:
    """
    Convert a list of LogicNodes to Z3 expressions using a shared converter.

    Returns:
        (z3_expressions, converter)  — converter exposes the Bool variable pool.
    """
    converter = ASTToZ3Converter()
    z3_exprs = [converter.convert(n) for n in nodes]
    return z3_exprs, converter
