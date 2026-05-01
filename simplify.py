"""Heuristic simplification for display purposes.

Provides human-friendly simplifications:
    - Detect AB + BA → {A, B} (anti-commutator notation)
    - Factor common coefficients
    - Symmetric structure recognition

These do NOT alter the internal canonical (PBW) form.
"""

import sympy as sp
from .utils import decompose_expression, reconstruct_expression


def heuristic_simplify(expr, algebra):
    """Apply heuristic simplifications for display.

    Args:
        expr: SymPy expression (already in PBW normal form).
        algebra: AlgebraRegistry.

    Returns:
        SymPy expression with heuristic simplifications.
    """
    if expr == 0 or expr == sp.Integer(0):
        return expr

    expr = sp.expand(expr)

    if isinstance(expr, sp.Add):
        terms = list(expr.args)
        result_terms = []
        paired = set()

        # Try to pair AB + BA patterns
        for i, ti in enumerate(terms):
            if i in paired:
                continue
            found_pair = False
            for j, tj in enumerate(terms):
                if j <= i or j in paired:
                    continue
                pair_result = _try_pair_as_anticommutator(ti, tj)
                if pair_result is not None:
                    result_terms.append(pair_result)
                    paired.add(i)
                    paired.add(j)
                    found_pair = True
                    break
            if not found_pair:
                result_terms.append(ti)

        return sp.Add(*result_terms) if result_terms else sp.Integer(0)

    return expr


def _try_pair_as_anticommutator(t1, t2):
    """Try to pair two terms as an anti-commutator {A, B} = A*B + B*A.

    Returns coeff * {A, B} if paired, None otherwise.
    """
    t1_parts = decompose_expression(t1)
    t2_parts = decompose_expression(t2)

    if len(t1_parts) != 1 or len(t2_parts) != 1:
        return None

    c1, ops1 = t1_parts[0]
    c2, ops2 = t2_parts[0]

    # Same coefficient? Use safe comparison (avoid simplify on non-commutative)
    from .utils import safe_simplify
    if safe_simplify(c1 - c2) != 0:
        return None

    # Same operators but reversed?
    if len(ops1) != len(ops2) or len(ops1) < 2:
        return None

    if tuple(ops1) == tuple(reversed(ops2)):
        # Build anti-commutator notation
        if len(ops1) == 2:
            a = reconstruct_expression([(sp.Integer(1), (ops1[0],))])
            b = reconstruct_expression([(sp.Integer(1), (ops1[1],))])
            return c1 * AntiCom(a, b)
        else:
            # Multi-operator case: still useful to show the pair
            mid = len(ops1) // 2
            a = reconstruct_expression([(sp.Integer(1), ops1[:mid])])
            b = reconstruct_expression([(sp.Integer(1), ops1[mid:])])
            return c1 * AntiCom(a, b)

    return None


class AntiCom(sp.Function):
    """Anti-commutator {A, B} = A*B + B*A for display purposes."""
    nargs = 2

    def _latex(self, printer):
        a = printer.doprint(self.args[0])
        b = printer.doprint(self.args[1])
        return r'\{%s, %s\}' % (a, b)

    def __str__(self):
        return "{%s, %s}" % (self.args[0], self.args[1])
