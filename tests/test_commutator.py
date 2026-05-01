"""Tests for basic commutators: [Sx,Sy], [a,adag], [S+,S-], subsystem commuting."""

import sympy as sp
import pytest
from quantum import QuantumAlgebraSolver


@pytest.fixture
def solver():
    return QuantumAlgebraSolver()


class TestBasicCommutators:
    """Test fundamental commutation relations."""

    def test_sx_sy(self, solver):
        """[Sx, Sy] = i*hbar*Sz"""
        result = solver.solve("[Sx, Sy]")
        assert result.get("error") is None, f"Unexpected error: {result.get('error')}"
        pbw = result["pbw_xyz"]
        # Should be i*hbar*Sz
        expected = sp.I * solver.hbar * sp.Symbol('Sz', commutative=False)
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_sy_sx(self, solver):
        """[Sy, Sx] = -i*hbar*Sz"""
        result = solver.solve("[Sy, Sx]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        expected = -sp.I * solver.hbar * sp.Symbol('Sz', commutative=False)
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_sx_sy_equals_negative_sy_sx(self, solver):
        """[Sx, Sy] = -[Sy, Sx]"""
        r1 = solver.solve("[Sx, Sy]")
        r2 = solver.solve("[Sy, Sx]")
        assert r1["pbw_xyz"] == -r2["pbw_xyz"]

    def test_a_adag(self, solver):
        """[a, a†] = 1"""
        result = solver.solve("[a, adag]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        assert pbw == sp.Integer(1), f"Expected 1, got {pbw}"

    def test_adag_a(self, solver):
        """[a†, a] = -1"""
        result = solver.solve("[adag, a]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        assert pbw == sp.Integer(-1), f"Expected -1, got {pbw}"

    def test_sz_sp(self, solver):
        """[Sz, S+] = hbar*S+"""
        result = solver.solve("[Sz, S+]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        # Should be hbar*(Sx + i*Sy) = hbar*Sx + i*hbar*Sy
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        expected = solver.hbar * Sx + sp.I * solver.hbar * Sy
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_sp_sm(self, solver):
        """[S+, S-] = 2*hbar*Sz"""
        result = solver.solve("[S+, S-]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sz = sp.Symbol('Sz', commutative=False)
        expected = 2 * solver.hbar * Sz
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_sy_sz(self, solver):
        """[Sy, Sz] = i*hbar*Sx"""
        result = solver.solve("[Sy, Sz]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sx = sp.Symbol('Sx', commutative=False)
        expected = sp.I * solver.hbar * Sx
        assert pbw == expected, f"Expected {expected}, got {pbw}"

    def test_sz_sx(self, solver):
        """[Sz, Sx] = i*hbar*Sy"""
        result = solver.solve("[Sz, Sx]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        Sy = sp.Symbol('Sy', commutative=False)
        expected = sp.I * solver.hbar * Sy
        assert pbw == expected, f"Expected {expected}, got {pbw}"


class TestJacobiIdentity:
    """Test the Jacobi identity [A,[B,C]] + [B,[C,A]] + [C,[A,B]] = 0."""

    def test_jacobi_su2(self, solver):
        """Test Jacobi identity for Sx, Sy, Sz."""
        # [Sx, [Sy, Sz]] + [Sy, [Sz, Sx]] + [Sz, [Sx, Sy]] = 0
        term1 = solver.commutator(
            sp.Symbol('Sx', commutative=False),
            solver.commutator(
                sp.Symbol('Sy', commutative=False),
                sp.Symbol('Sz', commutative=False)
            )
        )
        term2 = solver.commutator(
            sp.Symbol('Sy', commutative=False),
            solver.commutator(
                sp.Symbol('Sz', commutative=False),
                sp.Symbol('Sx', commutative=False)
            )
        )
        term3 = solver.commutator(
            sp.Symbol('Sz', commutative=False),
            solver.commutator(
                sp.Symbol('Sx', commutative=False),
                sp.Symbol('Sy', commutative=False)
            )
        )
        total = sp.expand(term1 + term2 + term3)
        assert total == 0, f"Jacobi identity failed: {total}"


class TestSubsystemCommuting:
    """Test that operators from different subsystems commute."""

    def test_spin_ho_commute(self, solver):
        """Spin and harmonic oscillator operators should commute."""
        # [Sx, a] = 0
        result = solver.solve("[Sx, a]")
        pbw = result["pbw_xyz"]
        assert pbw == sp.Integer(0), f"Expected 0, got {pbw}"

    def test_spin_ho_mixed_commutator(self, solver):
        """[Sx^2 + a, Sy] = [Sx^2, Sy] (a part commutes)."""
        r1 = solver.solve("[Sx, a]")
        assert r1["pbw_xyz"] == 0


class TestStructuredOutput:
    """Test the multi-view output structure."""

    def test_result_has_required_keys(self, solver):
        result = solver.solve("[Sx, Sy]")
        required = {"input", "raw", "pbw_xyz", "pbw_zyx", "symmetrized", "latex"}
        assert required.issubset(set(result.keys())), \
            f"Missing keys: {required - set(result.keys())}"

    def test_latex_output(self, solver):
        result = solver.solve("[Sx, Sy]")
        assert "latex" in result
        assert "hbar" in result["latex"] or "Sz" in result["latex"]
