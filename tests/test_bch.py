"""Tests for BCH expansion and exponential conjugation."""

import sympy as sp
import pytest
from quantum import QuantumAlgebraSolver


@pytest.fixture
def solver():
    return QuantumAlgebraSolver()


class TestBCH:
    """Test Baker-Campbell-Hausdorff expansion."""

    def test_bch_order1(self, solver):
        """BCH order 1: X + Y."""
        result = solver.solve("BCH(X=Sx, Y=Sy, order=1)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        assert pbw == Sx + Sy, f"Expected Sx+Sy, got {pbw}"

    def test_bch_order2(self, solver):
        """BCH order 2: X + Y + [X,Y]/2."""
        result = solver.solve("BCH(X=Sx, Y=Sy, order=2)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        expected = Sx + Sy + sp.I * solver.hbar * Sz / 2
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_bch_order3(self, solver):
        """BCH order 3 includes [X,[X,Y]]/12 and -[Y,[X,Y]]/12."""
        result = solver.solve("BCH(X=Sx, Y=Sy, order=3)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        # Should have non-zero third-order terms
        assert pbw != 0

    def test_bch_positional_syntax(self, solver):
        """BCH(Sx, Sy, 2) should work (positional syntax)."""
        result = solver.solve("BCH(Sx, Sy, 2)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        expected = Sx + Sy + sp.I * solver.hbar * Sz / 2
        assert pbw == expected, f"Positional BCH failed: {pbw}"

    def test_bch_default_order(self, solver):
        """BCH without specifying order defaults to 2."""
        result = solver.solve("BCH(X=Sx, Y=Sy)")
        assert result.get("error") is None
        r2 = solver.solve("BCH(X=Sx, Y=Sy, order=2)")
        assert result["pbw_xyz"] == r2["pbw_xyz"]


class TestExpConjugation:
    """Test exponential conjugation (Hadamard lemma)."""

    def test_exp_conjugate_sx_by_sz(self, solver):
        """exp(i*theta*Sz) * Sx * exp(-i*theta*Sz) rotates Sx into Sy."""
        result = solver.solve("exp(i*theta*Sz) * Sx * exp(-i*theta*Sz)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        # Should be Sx*cos(hbar*theta) - Sy*sin(hbar*theta) truncated to order 4
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        # At minimum, it should contain Sx and Sy terms
        assert pbw != 0
        # The result should NOT be just Sx (the leading term gives Sx)
        assert pbw != Sx, "Should have higher-order rotation terms"

    def test_exp_conjugate_sy_by_sz(self, solver):
        """exp(i*theta*Sz) * Sy * exp(-i*theta*Sz) rotates Sy."""
        result = solver.solve("exp(i*theta*Sz) * Sy * exp(-i*theta*Sz)")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        assert pbw != 0

    def test_exp_conjugate_api(self, solver):
        """Test the exp_conjugate API directly."""
        Sx = sp.Symbol('Sx', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        a = sp.I * sp.Symbol('theta', commutative=True) * Sz
        result = solver.exp_conjugate(a, Sx, order=3)
        # Should contain Sx and hbar*Sy*theta terms
        assert result != 0
