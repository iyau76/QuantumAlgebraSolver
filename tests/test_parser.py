"""Tests for the expression parser."""

import sympy as sp
import pytest
from quantum import QuantumAlgebraSolver
from quantum.parser import parse_expression, _preprocess_input
from quantum.algebra import build_default_algebra


@pytest.fixture
def solver():
    return QuantumAlgebraSolver()


class TestPreprocessing:
    """Test input preprocessing."""

    def test_s_plus(self):
        assert _preprocess_input("S+") == "Sp"

    def test_s_minus(self):
        assert _preprocess_input("S-") == "Sm"

    def test_j_plus(self):
        assert _preprocess_input("J+") == "Jp"

    def test_s_plus_in_brackets(self):
        assert _preprocess_input("[Sz, S+]") == "[Sz, Sp]"

    def test_s2(self):
        assert _preprocess_input("S^2") == "S2"

    def test_hbar_unicode(self):
        assert _preprocess_input("ħ") == "hbar"

    def test_adag_unicode(self):
        assert _preprocess_input("a†") == "adag"

    def test_no_false_positive(self):
        """Sx should not be changed."""
        assert _preprocess_input("Sx") == "Sx"


class TestParser:
    """Test expression parsing."""

    def test_parse_simple_symbol(self, solver):
        expr = solver.parse("Sx")
        assert isinstance(expr, sp.Symbol)
        assert str(expr) == "Sx"

    def test_parse_product(self, solver):
        expr = solver.parse("Sx*Sy")
        assert expr == sp.Symbol('Sx', commutative=False) * sp.Symbol('Sy', commutative=False)

    def test_parse_sum(self, solver):
        expr = solver.parse("Sx + Sy")
        assert isinstance(expr, sp.Add)

    def test_parse_power(self, solver):
        expr = solver.parse("Sx^2")
        assert isinstance(expr, sp.Pow)
        assert expr.base == sp.Symbol('Sx', commutative=False)
        assert expr.exp == 2

    def test_parse_commutator(self, solver):
        from quantum.commutator import CommutatorOp
        expr = solver.parse("[Sx, Sy]")
        # Phase 2: parser returns unevaluated CommutatorOp AST node
        assert isinstance(expr, CommutatorOp)
        assert str(expr.args[0]) == 'Sx'
        assert str(expr.args[1]) == 'Sy'
        # Verify .doit() still gives the correct result
        evaluated = expr.doit(strategy='pbw', algebra=solver.algebra)
        assert evaluated == sp.I * solver.hbar * sp.Symbol('Sz', commutative=False)

    def test_parse_exp(self, solver):
        expr = solver.parse("exp(Sx)")
        from quantum.op_exp import OpExp
        assert isinstance(expr, OpExp)
        assert expr.args[0] == sp.Symbol('Sx', commutative=False)

    def test_parse_hbar(self, solver):
        expr = solver.parse("hbar")
        assert expr == solver.hbar

    def test_parse_i(self, solver):
        expr = solver.parse("i")
        assert expr == sp.I

    def test_parse_error_raises(self, solver):
        with pytest.raises(ValueError):
            solver.parse("!!!invalid!!!")

    def test_parse_with_spaces(self, solver):
        """Spaces should be ignored."""
        expr1 = solver.parse("Sx+Sy")
        expr2 = solver.parse("Sx + Sy")
        assert expr1 == expr2


class TestSpecialOperators:
    """Test parsing of special operator names."""

    def test_parse_s2(self, solver):
        """S^2 should become the Casimir operator."""
        expr = solver.parse("S2")
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        assert expr == Sx**2 + Sy**2 + Sz**2

    def test_solve_s2_commutes(self, solver):
        """[S^2, Sx] = 0 (Casimir commutes with all generators)."""
        result = solver.solve("[S2, Sx]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        assert pbw == sp.Integer(0), f"Casimir should commute, got {pbw}"
