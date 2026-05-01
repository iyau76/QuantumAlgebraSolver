"""Term reordering by operator degree for display purposes.

Allows sorting terms in ascending or descending order by the total
degree of non-commutative operators.
"""

import sympy as sp


def _term_degree(term):
    """Compute the total degree (exponent sum) of non-commutative operators in a term.

    For example:
        hbar^2 * Sx  -> degree 1
        Sx^2 * Sy    -> degree 3
        I * hbar * Sz -> degree 1
        3            -> degree 0
    """
    if not isinstance(term, sp.Mul):
        # Could be a Symbol, Pow, or Number
        if isinstance(term, sp.Pow):
            base, exp = term.args
            if not base.is_commutative and exp.is_Integer:
                return int(exp)
            return 0
        if isinstance(term, sp.Symbol) and not term.is_commutative:
            return 1
        return 0

    degree = 0
    for arg in term.args:
        if isinstance(arg, sp.Pow):
            base, exp = arg.args
            if not base.is_commutative and exp.is_Integer:
                degree += int(exp)
            # else: commutative Pow, degree 0
        elif isinstance(arg, sp.Symbol) and not arg.is_commutative:
            degree += 1
        # else: commutative factor, degree 0
    return degree


def sort_terms(expr, ascending=True):
    """Reorder terms of a SymPy expression by operator degree.

    Args:
        expr: SymPy expression (usually an Add).
        ascending: If True, lowest degree first. If False, highest degree first.

    Returns:
        SymPy expression with terms reordered.
    """
    if not isinstance(expr, sp.Add):
        return expr

    terms = list(expr.args)
    terms.sort(key=_term_degree, reverse=not ascending)
    return sp.Add(*terms)
