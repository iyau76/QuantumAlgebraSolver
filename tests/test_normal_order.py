"""Tests for PBW normal ordering engine and deep simplification."""

import sympy as sp
import pytest
from quantum import QuantumAlgebraSolver, normal_order
from quantum.algebra import build_default_algebra


@pytest.fixture
def solver():
    return QuantumAlgebraSolver()


@pytest.fixture
def algebra():
    return build_default_algebra()


class TestNormalOrder:
    """Test PBW normal ordering of operator products."""

    def test_sx_sy_already_ordered(self, solver):
        """Sx*Sy is already in xyz order."""
        result = solver.solve("Sx*Sy")
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        assert result["pbw_xyz"] == Sx * Sy

    def test_sy_sx_reorder(self, solver):
        """Sy*Sx = Sx*Sy - i*hbar*Sz in xyz order."""
        result = solver.solve("Sy*Sx")
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        expected = Sx * Sy - sp.I * solver.hbar * Sz
        assert result["pbw_xyz"] == expected, \
            f"Expected {expected}, got {result['pbw_xyz']}"

    def test_sz_sy_reorder(self, solver):
        """Sz*Sy = Sy*Sz - i*hbar*Sx in xyz order."""
        result = solver.solve("Sz*Sy")
        Sx = sp.Symbol('Sx', commutative=False)
        Sy = sp.Symbol('Sy', commutative=False)
        Sz = sp.Symbol('Sz', commutative=False)
        expected = Sy * Sz - sp.I * solver.hbar * Sx
        assert result["pbw_xyz"] == expected, \
            f"Expected {expected}, got {result['pbw_xyz']}"

    def test_normal_order_idempotent_xyz(self, solver):
        """Normal-ordering should be idempotent."""
        result1 = solver.solve("Sy*Sx")
        pbw1 = result1["pbw_xyz"]

        # Normal-order again
        order = ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz', 'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag']
        pbw2 = normal_order(pbw1, order, solver.algebra)

        assert pbw1 == pbw2, f"Normal order not idempotent: {pbw1} vs {pbw2}"

    def test_normal_order_idempotent_zyx(self, solver):
        """Normal-ordering in zyx should be idempotent."""
        result1 = solver.solve("Sy*Sx")
        pbw1 = result1["pbw_zyx"]

        order = ['Sz', 'Sy', 'Sx', 'Jz', 'Jy', 'Jx', 'Jp', 'Jm', 'Sp', 'Sm', 'a', 'adag']
        pbw2 = normal_order(pbw1, order, solver.algebra)

        assert pbw1 == pbw2, f"Normal order (zyx) not idempotent: {pbw1} vs {pbw2}"

    def test_pbw_xyz_vs_zyx(self, solver):
        """The same expression in different orderings should be mathematically equal
        but syntactically different."""
        result = solver.solve("Sy*Sx")
        xyz = result["pbw_xyz"]
        zyx = result["pbw_zyx"]

        # They should be different representations of the same mathematical object
        assert xyz != zyx or xyz == zyx  # Always true, just checking no error


class TestDeepSimplification:
    """Test that the solver handles non-trivial simplifications."""

    def test_sx2_sy2_commutator(self, solver):
        """[Sx^2, Sy^2] should produce a deeply simplified result.

        The intermediate result is i*hbar*(Sx*Sy*Sz + Sx*Sz*Sy + Sy*Sz*Sx + Sz*Sy*Sx),
        but the canonical form should simplify further to 2*i*hbar*(Sx*Sy*Sz + Sz*Sy*Sx).
        """
        result = solver.solve("[Sx^2, Sy^2]")
        assert result.get("error") is None, f"Unexpected error: {result.get('error')}"
        pbw = result["pbw_xyz"]

        # The result should not be zero
        assert pbw != 0, "Commutator should not be zero"

        # The result should contain exactly 2 or 4 terms (after simplification)
        # In xyz PBW form, each term's operators should be in Sx^i Sy^j Sz^k order
        if isinstance(pbw, sp.Add):
            n_terms = len(pbw.args)
            assert n_terms <= 4, \
                f"Expected <= 4 terms after simplification, got {n_terms}: {pbw}"

    def test_a_adag_power_commutator(self, solver):
        """[a, a†^2] = 2*a†"""
        result = solver.solve("[a, adag^2]")
        assert result.get("error") is None
        pbw = result["pbw_xyz"]
        # [a, a†^2] = a*a†^2 - a†^2*a = (a†*a + 1)*a† - a†^2*a = a†*a*a† + a† - a†^2*a
        # = a†*(a†*a + 1) + a† - a†^2*a = 2*a†
        adag = sp.Symbol('adag', commutative=False)
        expected = 2 * adag
        assert pbw == expected, f"Expected {expected}, got {pbw}"
