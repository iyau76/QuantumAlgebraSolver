"""PBW (Poincaré–Birkhoff–Witt) normal ordering engine.

The core algorithm brings any quantum operator expression into a unique normal form
with respect to a given operator ordering, using known commutation relations.

Algorithm:
    1. Expand the expression (distribute multiplication over addition).
    2. Decompose into (coefficient, operator_tuple) terms.
    3. For each term, use a worklist-based reordering algorithm:
       - If the operator sequence is in order, it's done.
       - Otherwise, find the first adjacent pair (A, B) that is out of order.
       - Replace A*B with B*A + [A, B] using the known commutator.
       - Push both the swapped term and the commutator-contribution term back
         onto the worklist.
    4. Collect like terms (same operator sequence) by summing coefficients.
    5. Drop terms whose coefficient simplifies to zero.

The algorithm is guaranteed to terminate because each swap reduces the inversion
count of the operator sequence under the given total order.
"""

import sympy as sp
from .utils import decompose_expression, reconstruct_expression, operator_name


def _order_index(op, order):
    """Return the position of an operator in the ordering list.

    Operators not in the list come last (position = infinity).
    OpExp instances are treated as opaque — they have highest 'inf' position.
    """
    from .op_exp import OpExp
    if isinstance(op, OpExp) or isinstance(op, sp.exp):
        return float('inf')
    name = operator_name(op)
    try:
        return order.index(name)
    except ValueError:
        base_name = name.rstrip('0123456789†‡')
        try:
            return order.index(base_name)
        except ValueError:
            return float('inf')


def _is_normal_ordered(ops, order):
    """Check if an operator sequence is already in the target order."""
    for i in range(len(ops) - 1):
        if _order_index(ops[i], order) > _order_index(ops[i + 1], order):
            return False
    return True


def _get_commutator(a, b, algebra):
    """Get the commutator [a, b] from the algebra registry, or None if unknown."""
    from .op_exp import OpExp

    # OpExp objects are opaque — never swap them with other operators
    if isinstance(a, (OpExp, sp.exp)) or isinstance(b, (OpExp, sp.exp)):
        return sp.Integer(0)

    a_name = operator_name(a)
    b_name = operator_name(b)

    # Check if same subsystem (different subsystems commute -> commutator = 0)
    if not algebra.same_subsystem(a_name, b_name):
        return sp.Integer(0)

    # Check known rule
    comm = algebra.get_commutator(a_name, b_name)
    if comm is not None:
        return comm

    return None


def _contains_commutator_op(expr):
    """Check recursively whether *expr* contains any CommutatorOp instance."""
    from .commutator import CommutatorOp
    if isinstance(expr, CommutatorOp):
        return True
    if isinstance(expr, sp.Mul):
        return any(_contains_commutator_op(a) for a in expr.args)
    if isinstance(expr, sp.Add):
        return any(_contains_commutator_op(a) for a in expr.args)
    if isinstance(expr, sp.Pow):
        return _contains_commutator_op(expr.base)
    return False


def normal_order(expr, order, algebra):
    """Bring an expression to PBW normal form with respect to the given order.

    Args:
        expr: SymPy expression (may contain Add, Mul, Pow of non-commutative symbols).
        order: List of operator name strings defining the total order.
               E.g., ['Sx', 'Sy', 'Sz'] means Sx comes before Sy before Sz.
        algebra: AlgebraRegistry with known commutation relations.

    Returns:
        SymPy expression in PBW normal form (each monomial has operators sorted
        according to the specified order, with like terms collected).
    """
    # Phase 3 guard: reject expressions containing unevaluated CommutatorOp
    from .commutator import CommutatorOp
    if _contains_commutator_op(expr):
        raise ValueError(
            "Cannot normal_order an expression containing unevaluated "
            "CommutatorOp. Call .doit(strategy='raw') or .doit(strategy='leibniz') first."
        )

    # Step 1: Expand the expression
    expr = sp.expand(expr)

    # Step 2: Decompose into (coeff, operators) terms
    raw_terms = decompose_expression(expr)

    # Step 3: Worklist algorithm — reorder each monomial
    result_terms = []
    for coeff, ops in raw_terms:
        if not ops:
            # Pure coefficient, no operators
            result_terms.append((coeff, ops))
            continue
        normalized = _normal_order_monomial(coeff, list(ops), order, algebra)
        result_terms.extend(normalized)

    # Step 4: Collect like terms
    result = reconstruct_expression(result_terms)

    return result


def _normal_order_monomial(coeff, ops, order, algebra):
    """Normal-order a single monomial using a worklist algorithm.

    Args:
        coeff: SymPy coefficient.
        ops: List of SymPy operator symbols.
        order: Ordering specification.
        algebra: Algebra registry.

    Returns:
        List of (coeff, operator_tuple) pairs in normal order.
    """
    worklist = [(coeff, tuple(ops))]
    finished = []

    while worklist:
        c, current_ops = worklist.pop()

        # If all operators are in order, we're done with this term
        if _is_normal_ordered(current_ops, order):
            finished.append((c, current_ops))
            continue

        # Find the first adjacent pair that's out of order
        ops_list = list(current_ops)
        swapped = False
        for i in range(len(ops_list) - 1):
            a, b = ops_list[i], ops_list[i + 1]
            if _order_index(a, order) > _order_index(b, order):
                # Out of order: A*B = B*A + [A, B]

                # Push the swapped version
                swapped_ops = list(ops_list)
                swapped_ops[i], swapped_ops[i + 1] = swapped_ops[i + 1], swapped_ops[i]
                worklist.append((c, tuple(swapped_ops)))

                # Push the commutator contribution if non-zero
                comm = _get_commutator(a, b, algebra)
                if comm is not None and comm != 0:
                    # Expand the commutator if it's an expression
                    comm_expanded = sp.expand(comm)
                    comm_terms = decompose_expression(comm_expanded)
                    for c_coeff, c_ops in comm_terms:
                        # Insert commutator operators at position i,
                        # replacing a,b with the commutator's operator sequence
                        new_coeff = c * c_coeff
                        remaining = ops_list[:i] + ops_list[i + 2:]
                        new_ops = remaining[:i] + list(c_ops) + remaining[i:]
                        worklist.append((new_coeff, tuple(new_ops)))

                swapped = True
                break  # Restart the while loop to process the new items

        if not swapped:
            # No swappable pair found (should not happen if not is_normal_ordered,
            # but handle edge cases)
            finished.append((c, current_ops))

    return finished
