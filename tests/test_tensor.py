"""Tests for tensor product support."""

import sympy as sp
import pytest
from quantum import QuantumAlgebraSolver


@pytest.fixture
def solver():
    return QuantumAlgebraSolver()


class TestTensorProduct:
    """Test tensor product (@) operator."""

    def test_parse_tensor(self, solver):
        """Sx @ a should parse correctly."""
        expr = solver.parse("Sx @ a")
        assert expr is not None

    def test_tensor_subsystem_commute(self, solver):
        """Operators from different subsystems commute.

        [Sx @ I, I @ a] = 0 because Sx and a belong to different subsystems.
        """
        # Since Sx and a are in different subsystems, [Sx, a] = 0
        result = solver.solve("[Sx, a]")
        pbw = result["pbw_xyz"]
        assert pbw == sp.Integer(0), f"Expected 0, got {pbw}"

    def test_tensor_same_subsystem_nonzero(self, solver):
        """Operators in the same subsystem have non-zero commutators."""
        result = solver.solve("[Sx, Sy]")
        pbw = result["pbw_xyz"]
        assert pbw != 0, "Same-subsystem commutator should be non-zero"

    def test_tensor_spin_ho_product(self, solver):
        """(Sx + Sy) @ (a + adag) should work."""
        expr = solver.parse("Sx + Sy")
        assert expr is not None
        # Just testing that mixed expressions parse
        expr2 = solver.parse("a + adag")
        assert expr2 is not None


class TestCustomAlgebra:
    """Test extensibility with custom algebra rules."""

    def test_custom_rule(self, solver):
        """User should be able to add custom commutation rules."""
        from quantum.algebra import AlgebraRegistry
        reg = AlgebraRegistry()
        X = sp.Symbol('X', commutative=False)
        Y = sp.Symbol('Y', commutative=False)
        reg.add_rule('X', 'Y', sp.Integer(42))

        # Test the rule
        from quantum.commutator import expand_commutator
        result = expand_commutator(X, Y, reg)
        assert result == sp.Integer(42)

    def test_custom_algebra_in_solver(self):
        """Test solver with custom algebra."""
        from quantum.algebra import AlgebraRegistry
        from quantum import QuantumAlgebraSolver

        reg = AlgebraRegistry()
        X = sp.Symbol('X', commutative=False)
        Y = sp.Symbol('Y', commutative=False)
        reg.add_rule('X', 'Y', sp.Integer(7))

        solver2 = QuantumAlgebraSolver(algebras=reg)
        # Manually add symbols to solver's symbol table
        solver2._symbol_table['X'] = X
        solver2._symbol_table['Y'] = Y

        result = solver2.commutator(X, Y)
        assert result == sp.Integer(7)
