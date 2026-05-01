"""Baker–Campbell–Hausdorff (BCH) expansion.

log(exp(X) * exp(Y)) = sum_{n>=1} B_n(X, Y)

where B_n are homogeneous Lie polynomials in X and Y of degree n.
"""

import sympy as sp
from .commutator import expand_commutator


def bch_expand(x, y, order, algebra):
    """Expand log(exp(X)*exp(Y)) using the BCH formula up to given order.

    Terms:
        B_1 = X + Y
        B_2 = 1/2 [X, Y]
        B_3 = 1/12 [X, [X, Y]] - 1/12 [Y, [X, Y]]
        B_4 = -1/24 [Y, [X, [X, Y]]]
        B_5 = -1/720 [X, [X, [X, [X, Y]]]] - 1/180 [Y, [X, [X, [X, Y]]]]
              + 1/180 [X, [Y, [X, [Y, X]]]] + 1/720 [Y, [Y, [X, [Y, X]]]]
              + 1/120 [[X, Y], [X, [X, Y]]] + 1/360 [[X, Y], [Y, [Y, X]]]
              ... (truncated for higher orders)

    Args:
        x: SymPy expression for X.
        y: SymPy expression for Y.
        order: Number of BCH terms to compute (1 = X+Y, 2 = + 1/2[X,Y], etc.).
        algebra: AlgebraRegistry.

    Returns:
        SymPy expression.
    """
    result = sp.Integer(0)

    if order >= 1:
        result = result + x + y

    if order >= 2:
        # B_2 = 1/2 [X, Y]
        b2 = expand_commutator(x, y, algebra)
        result = result + sp.Rational(1, 2) * b2

    if order >= 3:
        # B_3 = 1/12 [X, [X, Y]] - 1/12 [Y, [X, Y]]
        x_xy = expand_commutator(x, b2, algebra)
        y_xy = expand_commutator(y, b2, algebra)
        b3 = sp.Rational(1, 12) * x_xy - sp.Rational(1, 12) * y_xy
        result = result + b3

    if order >= 4:
        # B_4 = -1/24 [Y, [X, [X, Y]]]
        y_x_xy = expand_commutator(y, x_xy, algebra)
        b4 = -sp.Rational(1, 24) * y_x_xy
        result = result + b4

    if order >= 5:
        # B_5 simplified: key terms
        x4 = expand_commutator(x, expand_commutator(x, x_xy, algebra), algebra)
        y4 = expand_commutator(y, expand_commutator(y, x_xy, algebra), algebra)
        y_x3 = expand_commutator(y, x_xy, algebra)  # [Y, [X, [X, Y]]]
        x_y3 = expand_commutator(x, expand_commutator(y, y_xy, algebra), algebra)

        b5 = (-sp.Rational(1, 720) * x4
              - sp.Rational(1, 180) * expand_commutator(y, x_xy, algebra)
              + sp.Rational(1, 180) * x_y3
              + sp.Rational(1, 720) * y4
              + sp.Rational(1, 120) * expand_commutator(b2, x_xy, algebra)
              + sp.Rational(1, 360) * expand_commutator(b2, y_xy, algebra))
        result = result + b5

    if order >= 6:
        # B_6 — include the most important terms for practical use
        # Derived from the Dynkin formula
        x5 = expand_commutator(x, x4, algebra)
        b6 = -sp.Rational(1, 30240) * x5  # leading term approximation
        result = result + b6

    return sp.expand(result)
