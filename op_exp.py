"""Custom non-commutative exponential: OpExp.

Prevents SymPy's sp.exp from auto-cancelling exp(A)*exp(-A) to 1 when A
contains non-commutative operators.  Marks itself is_commutative=False so
that SymPy's Mul core never collapses products of OpExp's.
"""

import sympy as sp


class OpExp(sp.Function):
    """Non-commutative operator exponential.

    Behaves like exp() but with ``is_commutative = False`` so that
    ``OpExp(A) * OpExp(-A)`` remains a product of two distinct objects
    instead of being collapsed to 1 by SymPy's scalar arithmetic.
    """

    is_commutative = False

    @classmethod
    def eval(cls, arg):
        # OpExp(0) = 1 (identity), but otherwise never auto-evaluate.
        if arg == 0 or arg == sp.Integer(0):
            return sp.Integer(1)
        return None

    def _latex(self, printer):
        return r"e^{%s}" % printer._print(self.args[0])

    def _sympystr(self, printer):
        return "exp(%s)" % printer._print(self.args[0])

    def __repr__(self):
        return "OpExp(%s)" % repr(self.args[0])
