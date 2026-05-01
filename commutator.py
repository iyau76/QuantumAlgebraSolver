"""Commutator expansion, exponential conjugation, and the CommutatorOp AST node.

Phase 4 (v2.0): Three separable expansion strategies dispatched via CommutatorOp.doit().
"""

import math
import sympy as sp
from .normal_order import normal_order
from .utils import operator_name


# ═══════════════════════════════════════════════════════════════════════════════
# Phase 1: CommutatorOp — pure AST node (NO implicit evaluation)
# ═══════════════════════════════════════════════════════════════════════════════

class CommutatorOp(sp.Function):
    """Unevaluated commutator [A, B] — a pure structural AST node.

    Does NOT compute anything on construction.  All evaluation is deferred to
    ``.doit(strategy=...)`` so the caller controls the expansion depth.
    """
    nargs = 2
    is_commutative = False

    def _latex(self, printer):
        a = printer.doprint(self.args[0])
        b = printer.doprint(self.args[1])
        return r"\left[ %s, %s \right]" % (a, b)

    def _sympystr(self, printer):
        a = printer.doprint(self.args[0])
        b = printer.doprint(self.args[1])
        return "[%s, %s]" % (a, b)

    def doit(self, **hints):
        """Unified evaluation dispatch.

        ``strategy`` key selects the expansion pipeline:

        =========== ============================================================
        strategy     behaviour
        =========== ============================================================
        ``'raw'``    Mechanical substitution  A*B – B*A  (no PBW / Leibniz).
        ``'leibniz'`` Structured Leibniz expansion with strict subsystem checks.
        ``'pbw'``    Full PBW normal-order expansion (default, used internally).
        =========== ============================================================

        The ``'leibniz'`` and ``'pbw'`` strategies **require** an explicit
        ``algebra`` keyword argument.
        """
        strategy = hints.get('strategy', 'pbw')

        if strategy in ('leibniz', 'pbw'):
            if 'algebra' not in hints:
                raise ValueError(
                    f"Strategy '{strategy}' requires 'algebra' argument.")
            algebra = hints['algebra']

        if strategy == 'raw':
            return raw_expand(self.args[0], self.args[1])
        elif strategy == 'leibniz':
            return leibniz_expand(self.args[0], self.args[1], algebra)
        else:  # pbw (default — used by BCH / Hadamard / internal maths)
            return pbw_commutator(self.args[0], self.args[1], algebra)


# ═══════════════════════════════════════════════════════════════════════════════
# Phase 4: Three separable expansion strategies
# ═══════════════════════════════════════════════════════════════════════════════

def raw_expand(a, b):
    """Strategy 'raw': purely mechanical A*B - B*A, NO normal ordering."""
    return sp.expand(a * b - b * a)


def leibniz_expand(a, b, algebra):
    """Strategy 'leibniz': structured Leibniz-rule expansion.

    Recursively applies linearity rules BEFORE consulting the algebra
    registry, so that nested operator structures are fully broken down:

    * Scalar extraction:      [c·A, B]  →  c·[A, B]
    * Add distribution:       [A+B, C]  →  [A,C] + [B,C]
    * Mul  distribution:      [A·B, C]  →  A·[B,C] + [A,C]·B
    * Power expansion:        [Aⁿ, B]   →  recursive Mul rule

    After reducing to single-operator commutators, the algebra registry
    is consulted.  Different subsystems → 0; known rule → substituted;
    unknown → left as symbolic.
    """
    result = _leibniz_rec(a, b, algebra)
    return sp.expand(result)


def _leibniz_rec(a, b, algebra):
    """Recursive Leibniz expander.  Returns the expanded form of [a, b]."""

    # ── 0. Already a CommutatorOp?  Expand its children first ──
    if isinstance(a, CommutatorOp):
        a = a.doit(strategy='leibniz', algebra=algebra)
    if isinstance(b, CommutatorOp):
        b = b.doit(strategy='leibniz', algebra=algebra)

    # ── 1. Scalar extraction ──
    coeff_a, core_a = _extract_scalar(a)
    coeff_b, core_b = _extract_scalar(b)

    if coeff_a != 1 or coeff_b != 1:
        return sp.expand(coeff_a * coeff_b * _leibniz_rec(core_a, core_b, algebra))

    # ── 2. Add distribution: [A+B, C] = [A,C] + [B,C] ──
    #    and [A, B+C] = [A,B] + [A,C]
    if isinstance(a, sp.Add):
        return sp.Add(*[_leibniz_rec(arg, b, algebra) for arg in a.args])
    if isinstance(b, sp.Add):
        return sp.Add(*[_leibniz_rec(a, arg, algebra) for arg in b.args])

    # ── 3. Mul distribution: [A·B, C] = A·[B,C] + [A,C]·B ──
    if isinstance(a, sp.Mul):
        nc_factors = []
        coeff = sp.Integer(1)
        for arg in a.args:
            if arg.is_commutative:
                coeff = coeff * arg
            else:
                nc_factors.append(arg)
        if len(nc_factors) >= 2:
            # Split: a = coeff * first * rest
            first = nc_factors[0]
            rest = sp.Mul(*nc_factors[1:])
            if coeff != 1:
                first = coeff * first
            return sp.expand(
                first * _leibniz_rec(rest, b, algebra)
                + _leibniz_rec(first, b, algebra) * rest
            )
        elif len(nc_factors) == 1:
            # Already handled — fall through to base case
            a = sp.Mul(coeff, *nc_factors) if coeff != 1 else nc_factors[0]

    # Similarly for b side: [A, B·C] = B·[A,C] + [A,B]·C
    if isinstance(b, sp.Mul):
        nc_factors = []
        coeff = sp.Integer(1)
        for arg in b.args:
            if arg.is_commutative:
                coeff = coeff * arg
            else:
                nc_factors.append(arg)
        if len(nc_factors) >= 2:
            first_b = nc_factors[0]
            rest_b = sp.Mul(*nc_factors[1:])
            if coeff != 1:
                first_b = coeff * first_b
            return sp.expand(
                first_b * _leibniz_rec(a, rest_b, algebra)
                + _leibniz_rec(a, first_b, algebra) * rest_b
            )

    # ── 4. Power: [Aⁿ, B] → recursive Mul rule ──
    if isinstance(a, sp.Pow):
        base, exp = a.args
        if exp.is_Integer and exp > 1 and not base.is_commutative:
            # A^n = A * A^(n-1)
            a_reduced = sp.Pow(base, exp - 1)
            return sp.expand(
                base * _leibniz_rec(a_reduced, b, algebra)
                + _leibniz_rec(base, b, algebra) * a_reduced
            )
    if isinstance(b, sp.Pow):
        base, exp = b.args
        if exp.is_Integer and exp > 1 and not base.is_commutative:
            b_reduced = sp.Pow(base, exp - 1)
            return sp.expand(
                base * _leibniz_rec(a, b_reduced, algebra)
                + _leibniz_rec(a, base, algebra) * b_reduced
            )

    # ── 5. Base case: both are single operator symbols ──
    a_name = operator_name(a) if isinstance(a, sp.Symbol) else None
    b_name = operator_name(b) if isinstance(b, sp.Symbol) else None

    if a_name is not None and b_name is not None:
        # Self-commutator: [A, A] = 0
        if a_name == b_name:
            return sp.Integer(0)

        # Strict subsystem check (Phase 4, item 4)
        a_subsys = algebra.get_subsystem(a_name)
        b_subsys = algebra.get_subsystem(b_name)
        if a_subsys is not None and b_subsys is not None and a_subsys != b_subsys:
            return sp.Integer(0)

        comm = algebra.get_commutator(a_name, b_name)
        if comm is not None:
            return comm

    # Unknown — leave as symbolic [A, B]
    return CommutatorOp(a, b)


def _extract_scalar(expr):
    """Extract commutative coefficient from an expression.

    Returns (coeff, core) where coeff * core == expr and core contains
    no commutative factors that can be factored out.
    """
    if isinstance(expr, sp.Mul):
        comm_parts = []
        nc_parts = []
        for arg in expr.args:
            if arg.is_commutative:
                comm_parts.append(arg)
            else:
                nc_parts.append(arg)
        if comm_parts:
            coeff = sp.Mul(*comm_parts)
            if len(nc_parts) == 1:
                return (coeff, nc_parts[0])
            elif len(nc_parts) > 1:
                return (coeff, sp.Mul(*nc_parts))
            else:
                return (coeff, sp.Integer(1))
    return (sp.Integer(1), expr)


def pbw_commutator(a, b, algebra, normal_order_spec=None):
    """Strategy 'pbw': full PBW normal-order expansion of [A, B].

    This is the core engine used by BCH, Hadamard lemma, and all internal
    mathematical pipelines.  It goes all the way to canonical PBW form.
    """
    if normal_order_spec is None:
        normal_order_spec = ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz',
                             'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag']

    # Direct single-operator lookup for speed
    a_is_single = isinstance(a, sp.Symbol) and not a.is_commutative
    b_is_single = isinstance(b, sp.Symbol) and not b.is_commutative

    if a_is_single and b_is_single:
        a_name = operator_name(a)
        b_name = operator_name(b)
        # Self-commutator: [A, A] = 0
        if a_name == b_name:
            return sp.Integer(0)
        if not algebra.same_subsystem(a_name, b_name):
            return sp.Integer(0)
        direct = algebra.get_commutator(a_name, b_name)
        if direct is not None:
            return direct

    raw = sp.expand(a * b - b * a)
    return normal_order(raw, normal_order_spec, algebra)


# ═══════════════════════════════════════════════════════════════════════════════
# Backward-compatible wrapper (Phase 4, item 4)
# ═══════════════════════════════════════════════════════════════════════════════

def expand_commutator(a, b, algebra, normal_order_spec=None):
    """Legacy wrapper — delegates to ``pbw_commutator``.

    Kept for backward compatibility with external callers and existing tests.
    New code should prefer ``CommutatorOp(a,b).doit(strategy='pbw', algebra=alg)``.
    """
    return pbw_commutator(a, b, algebra, normal_order_spec)


# ═══════════════════════════════════════════════════════════════════════════════
# Nested commutator & Hadamard lemma (Phase 4, item 5 — migrated internally)
# ═══════════════════════════════════════════════════════════════════════════════

def nested_commutator(a_list, algebra):
    """Compute a nested commutator [a_1, [a_2, [... [a_{n-1}, a_n]...]]]."""
    if len(a_list) == 1:
        return a_list[0]
    if len(a_list) == 2:
        return pbw_commutator(a_list[0], a_list[1], algebra)
    inner = nested_commutator(a_list[1:], algebra)
    return pbw_commutator(a_list[0], inner, algebra)


def exp_conjugate(a, b, order, algebra):
    """Expand exp(A)*B*exp(-A) using the Hadamard lemma.

    exp(A) * B * exp(-A) = sum_{k=0}^{order-1} (1/k!) * ad_A^k (B)
    """
    result = sp.Integer(0)
    current = b

    for k in range(order):
        factorial = math.factorial(k)
        term = sp.Rational(1, factorial) * current
        result = result + term
        # Internal migration: use pbw_commutator for mathematical closure
        current = pbw_commutator(a, current, algebra)
        if current == 0 or current == sp.Integer(0):
            break

    return sp.expand(result)
