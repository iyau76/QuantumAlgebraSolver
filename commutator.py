"""Commutator expansion and exponential conjugation (Hadamard lemma)."""

import math
import sympy as sp
from .normal_order import normal_order
from .utils import decompose_expression, reconstruct_expression, operator_name


def expand_commutator(a, b, algebra, normal_order_spec=None):
    """Expand the commutator [A, B] = A*B - B*A.

    If a known direct commutator exists in the algebra registry for the base operators,
    it substitutes them first, then expands the full expression through normal ordering.

    Args:
        a, b: SymPy expressions.
        algebra: AlgebraRegistry.
        normal_order_spec: Optional ordering for normal form; defaults to xyz.

    Returns:
        SymPy expression for [A, B].
    """
    if normal_order_spec is None:
        normal_order_spec = ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz', 'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag']

    # If both a and b are single operators with a known commutator, use it directly
    a_is_single = isinstance(a, sp.Symbol) and not a.is_commutative
    b_is_single = isinstance(b, sp.Symbol) and not b.is_commutative

    if a_is_single and b_is_single:
        a_name = operator_name(a)
        b_name = operator_name(b)
        if not algebra.same_subsystem(a_name, b_name):
            return sp.Integer(0)
        direct = algebra.get_commutator(a_name, b_name)
        if direct is not None:
            return direct

    # General case: A*B - B*A, then normal order
    raw = sp.expand(a * b - b * a)
    return normal_order(raw, normal_order_spec, algebra)


def nested_commutator(a_list, algebra):
    """Compute a nested commutator [a_1, [a_2, [... [a_{n-1}, a_n]...]]].

    Args:
        a_list: List of SymPy expressions [a_1, a_2, ..., a_n].
        algebra: AlgebraRegistry.

    Returns:
        SymPy expression.
    """
    if len(a_list) == 1:
        return a_list[0]
    if len(a_list) == 2:
        return expand_commutator(a_list[0], a_list[1], algebra)

    inner = nested_commutator(a_list[1:], algebra)
    return expand_commutator(a_list[0], inner, algebra)


def exp_conjugate(a, b, order, algebra):
    """Expand exp(A)*B*exp(-A) using the Hadamard lemma.

    exp(A) * B * exp(-A) = sum_{k=0}^{order-1} (1/k!) * ad_A^k (B)

    where ad_A^0(B) = B, ad_A^{k+1}(B) = [A, ad_A^k(B)].

    Args:
        a: SymPy expression for A.
        b: SymPy expression for B.
        order: Number of terms in the expansion.
        algebra: AlgebraRegistry.

    Returns:
        SymPy expression.
    """
    result = sp.Integer(0)
    current = b  # ad_A^0(B)

    for k in range(order):
        factorial = math.factorial(k)
        term = sp.Rational(1, factorial) * current
        result = result + term

        # Compute ad_A^{k+1}(B) = [A, ad_A^k(B)]
        current = expand_commutator(a, current, algebra)

        # Early termination if commutator vanishes
        if current == 0 or current == sp.Integer(0):
            break

    return sp.expand(result)
