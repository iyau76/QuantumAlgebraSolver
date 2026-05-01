"""Utility functions for the quantum algebra solver."""

import sympy as sp


def is_operator(symbol):
    """Check if a SymPy symbol is a non-commutative quantum operator."""
    return isinstance(symbol, sp.Symbol) and not symbol.is_commutative


def is_scalar(expr):
    """Check if an expression is purely commutative (a scalar coefficient)."""
    if expr.is_commutative:
        return True
    if isinstance(expr, sp.Mul):
        return all(a.is_commutative for a in expr.args)
    if isinstance(expr, sp.Pow):
        return expr.base.is_commutative
    return False


def extract_operators_from_pow(arg):
    """Expand a SymPy Pow of a non-commutative operator into a list of repeated operators.

    Sx**3 -> [Sx, Sx, Sx]
    """
    if isinstance(arg, sp.Pow):
        base, exp = arg.args
        if not base.is_commutative and exp.is_Integer and exp > 0:
            return [base] * int(exp)
    return [arg]


def decompose_term(term):
    """Decompose a single SymPy term into (coefficient, operator_tuple).

    A term is a Mul (product) or a single element (Symbol, Number, Pow).
    Returns (coeff, (op1, op2, ...)) where coeff is commutative and ops are non-commutative.

    Examples:
        2*i*hbar*Sx*Sy -> (2*i*hbar, (Sx, Sy))
        Sx**2          -> (1, (Sx, Sx))
        3              -> (3, ())
    """
    if isinstance(term, sp.Add):
        raise ValueError("decompose_term expects a single term, not a sum. Use sp.expand() first.")

    # Phase 3 guard: reject unevaluated CommutatorOp (must not be silently treated as scalar)
    from .commutator import CommutatorOp
    if isinstance(term, CommutatorOp):
        raise ValueError(
            "decompose_term received an unevaluated CommutatorOp. "
            "Call .doit(strategy='raw') or .doit(strategy='leibniz') first."
        )

    if isinstance(term, sp.Mul):
        coeff_parts = []
        op_parts = []
        for arg in term.args:
            if arg.is_commutative:
                coeff_parts.append(arg)
            else:
                if isinstance(arg, sp.Pow):
                    base, exp = arg.args
                    if not base.is_commutative and exp.is_Integer and exp > 0:
                        op_parts.extend([base] * int(exp))
                    else:
                        op_parts.append(arg)
                else:
                    op_parts.append(arg)
        coeff = sp.Mul(*coeff_parts) if coeff_parts else sp.Integer(1)
        return (coeff, tuple(op_parts))

    if isinstance(term, sp.Pow):
        base, exp = term.args
        if not base.is_commutative and exp.is_Integer and exp > 0:
            return (sp.Integer(1), tuple([base] * int(exp)))
        return (term, ())
    if isinstance(term, (sp.Symbol, sp.Number, sp.core.numbers.ImaginaryUnit)):
        if term.is_commutative:
            return (term, ())
        return (sp.Integer(1), (term,))
    return (term, ())


def decompose_expression(expr):
    """Decompose a SymPy expression into a list of (coefficient, operator_tuple) pairs.

    Expands the expression first.
    """
    expr = sp.expand(expr)
    if isinstance(expr, sp.Add):
        terms = []
        for arg in expr.args:
            terms.extend(decompose_expression(arg))
        return terms
    return [decompose_term(expr)]


def reconstruct_term(coeff, operators):
    """Reconstruct a SymPy Mul from a coefficient and an operator tuple.

    (2*i*hbar, (Sx, Sy)) -> 2*i*hbar*Sx*Sy
    """
    if not operators:
        return coeff
    result = coeff
    for op in operators:
        result = result * op
    return result


def safe_simplify(expr):
    """Simplify only if the expression is safe (purely commutative).

    SymPy's simplify can enter infinite recursion on expressions that
    contain non-commutative symbols inside functions like exp/cos.
    For non-commutative expressions, skip SymPy's simplify entirely.
    """
    if expr.is_commutative:
        return sp.simplify(expr)
    return expr  # non-commutative — skip SymPy's simplify


def reconstruct_expression(terms):
    """Reconstruct a SymPy expression from a list of (coeff, operators) pairs.

    Like terms (same operator sequence) are collected.
    """
    if not terms:
        return sp.Integer(0)

    # Collect like terms by operator tuple
    collected = {}
    for coeff, ops in terms:
        if ops in collected:
            collected[ops] = collected[ops] + coeff
        else:
            collected[ops] = coeff

    # Build the expression
    result = sp.Integer(0)
    for ops, coeff in collected.items():
        coeff_simplified = safe_simplify(coeff)
        if coeff_simplified == 0:
            continue
        result = result + reconstruct_term(coeff_simplified, ops)

    return result


def operator_name(op):
    """Get a string name for a SymPy operator symbol."""
    return str(op)


def has_known_commutator(a, b, algebra_rules):
    """Check if two operators have a known commutator in the algebra rules."""
    a_name = operator_name(a)
    b_name = operator_name(b)
    return (a_name, b_name) in algebra_rules.rules
