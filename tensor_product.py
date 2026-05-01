"""Tensor product handling for multi-subsystem quantum operators.

Operators from different subsystems commute. The tensor product A @ B represents
an operator acting on a composite Hilbert space.

For internal representation, tensor products are wrapped in a TensorProduct class.
During normal ordering, operators from different subsystems are treated as commuting.
"""

import sympy as sp


class TensorProduct:
    """Represents a tensor product of operators on different subsystems.

    TensorProduct([A, B, C]) represents A ⊗ B ⊗ C.
    """

    def __init__(self, factors):
        self.factors = tuple(factors)

    def __repr__(self):
        inner = ' @ '.join(str(f) for f in self.factors)
        return f"TP({inner})"

    def __eq__(self, other):
        if isinstance(other, TensorProduct):
            return self.factors == other.factors
        return False

    def __hash__(self):
        return hash(('TensorProduct', self.factors))


def tensor_product(*factors):
    """Create a tensor product of expressions.

    Args:
        *factors: SymPy expressions, one per subsystem.

    Returns:
        TensorProduct instance.
    """
    return TensorProduct(factors)


def expand_tensor(tp):
    """Expand a TensorProduct by distributing operations across factors.

    This is called before normal ordering to resolve the tensor product structure.

    For now, operators from different subsystems are treated as commuting,
    which is enforced through the algebra registry (different subsystem IDs).
    The tensor product is flattened into a single product with implicit
    subsystem labels via the operator symbols themselves.
    """
    if not isinstance(tp, TensorProduct):
        return tp

    # For algebraic manipulation, treat tensor product as ordinary product
    # since operators from different subsystems commute via algebra rules.
    result = tp.factors[0]
    for f in tp.factors[1:]:
        result = result * f
    return result


def handle_tensor_products(expr):
    """Walk through a SymPy expression and expand any TensorProduct wrappers.

    Args:
        expr: SymPy expression potentially containing TensorProduct objects.

    Returns:
        SymPy expression with tensor products resolved.
    """
    if isinstance(expr, TensorProduct):
        return expand_tensor(expr)

    if isinstance(expr, sp.Add):
        return sp.Add(*[handle_tensor_products(a) for a in expr.args])

    if isinstance(expr, sp.Mul):
        new_args = []
        for arg in expr.args:
            if isinstance(arg, TensorProduct):
                new_args.append(expand_tensor(arg))
            else:
                new_args.append(arg)
        return sp.Mul(*new_args)

    if isinstance(expr, sp.Pow):
        base = handle_tensor_products(expr.base)
        return sp.Pow(base, expr.exp)

    return expr
