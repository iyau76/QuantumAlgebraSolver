"""Exact SU(2) rotation formulas for finite-angle operator conjugation.

Replaces Taylor-series (Hadamard lemma) expansion with exact trigonometric
rotation when the generator is a single spin operator::

    exp(-i*theta*X) * Y * exp(i*theta*X) = Y*cos(hbar*theta) ∓ Z*sin(hbar*theta)

This avoids enormous π-polynomial truncation artifacts for macroscopic
rotations (e.g., π/2 pulses).
"""

import sympy as sp
from .utils import decompose_expression, reconstruct_term
from .op_exp import OpExp


# Mapping: (generator_base, operator_base) -> (cos_component, sin_component, sign)
# cos_component: which operator gets the cos factor
# sin_component: which operator gets the sin factor
# sign: +1 or -1 for the sin term
# Formula: exp(-i*theta*gen) * op * exp(i*theta*gen)
#        = cos_component * cos(hbar*theta) + sign * sin_component * sin(hbar*theta)

# Derived via Hadamard lemma: exp(-iθ·gen) * op * exp(iθ·gen)
# with [gen_a, gen_b] = iħ·ε_abc·gen_c.
#
# Formulas (all use rotation angle = ħ·θ):
#   X-rotation: Y → Y·cos + Z·sin,  Z → Z·cos - Y·sin
#   Y-rotation: Z → Z·cos + X·sin,  X → X·cos - Z·sin
#   Z-rotation: X → X·cos + Y·sin,  Y → Y·cos - X·sin

_ROTATION_RULES = {
    # X-axis rotation (generator = Sx): Sy→Sy+Sz, Sz→Sz-Sy
    ('Sx', 'Sx'): ('Sx', None, 0),
    ('Sx', 'Sy'): ('Sy', 'Sz', +1),   # Sy·cos + Sz·sin
    ('Sx', 'Sz'): ('Sz', 'Sy', -1),   # Sz·cos - Sy·sin
    # Y-axis rotation (generator = Sy): Sz→Sz+Sx, Sx→Sx-Sz
    ('Sy', 'Sx'): ('Sx', 'Sz', -1),   # Sx·cos - Sz·sin
    ('Sy', 'Sy'): ('Sy', None, 0),
    ('Sy', 'Sz'): ('Sz', 'Sx', +1),   # Sz·cos + Sx·sin
    # Z-axis rotation (generator = Sz): Sx→Sx+Sy, Sy→Sy-Sx
    ('Sz', 'Sx'): ('Sx', 'Sy', +1),   # Sx·cos + Sy·sin
    ('Sz', 'Sy'): ('Sy', 'Sx', -1),   # Sy·cos - Sx·sin
    ('Sz', 'Sz'): ('Sz', None, 0),
}

# Extend with J-operator equivalents
_J_RULES = {}
for (gen, op), (cos_op, sin_op, sign) in _ROTATION_RULES.items():
    j_gen = gen.replace('S', 'J')
    j_op = op.replace('S', 'J')
    j_cos = cos_op.replace('S', 'J') if cos_op else None
    j_sin = sin_op.replace('S', 'J') if sin_op else None
    _J_RULES[(j_gen, j_op)] = (j_cos, j_sin, sign)

_ROTATION_RULES.update(_J_RULES)


# Also handle Sp, Sm, Jp, Jm
# Sp = Sx + i*Sy, Sm = Sx - i*Sy
# Under rotation, these transform as:
#   exp(-iθ Sz) Sp exp(iθ Sz) = Sp * exp(-iħθ)
#   exp(-iθ Sz) Sm exp(iθ Sm) = Sm * exp(+iħθ)
# For X and Y rotations, they mix in more complex ways — expand to Sx,Sy first.
# For now, we handle Sp/Sm by expanding them into Sx ± i*Sy and rotating those.

_RAISING_LOWERING = {
    'Sp': ('Sx', sp.I, 'Sy'),
    'Sm': ('Sx', -sp.I, 'Sy'),
    'Jp': ('Jx', sp.I, 'Jy'),
    'Jm': ('Jx', -sp.I, 'Jy'),
}


def _get_generator_info(exp_arg, algebra):
    """Try to extract (generator_symbol, coefficient) from an exp argument.

    Looks for patterns like: -i*theta*X  or  -i*theta*X/2
    where X is a single spin operator.

    Returns (gen_name, effective_angle_coeff) or (None, None).
    effective_angle_coeff is the coefficient that multiplies hbar in the
    rotation angle: rotation_angle = hbar * effective_angle_coeff.
    """
    # exp_arg should be something like -i*coeff*X or variations
    # We need to find the single non-commutative symbol in it
    if not isinstance(exp_arg, sp.Mul) and not isinstance(exp_arg, sp.Symbol):
        # Could be a single Symbol like just 'Sx' — but that wouldn't have -i
        # More likely it's a complex Mul
        if isinstance(exp_arg, sp.Symbol) and not exp_arg.is_commutative:
            return (str(exp_arg), sp.Integer(1))
        return (None, None)

    # Collect non-commutative symbols
    nc_symbols = []
    comm_parts = []
    if isinstance(exp_arg, sp.Mul):
        for a in exp_arg.args:
            if isinstance(a, sp.Symbol) and not a.is_commutative:
                nc_symbols.append(a)
            else:
                comm_parts.append(a)
    elif isinstance(exp_arg, sp.Symbol) and not exp_arg.is_commutative:
        nc_symbols.append(exp_arg)
        comm_parts = [sp.Integer(1)]
    else:
        return (None, None)

    # Must be exactly one non-commutative symbol
    if len(nc_symbols) != 1:
        return (None, None)

    gen = nc_symbols[0]
    gen_name = str(gen)

    # Must be a known generator
    if gen_name not in {'Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz'}:
        return (None, None)

    # Compute the coefficient: remove -i and the generator
    # exp_arg = -i * coeff * gen
    # coeff = exp_arg / (-i * gen)
    full_coeff = sp.simplify(exp_arg / (-sp.I * gen))
    # Now full_coeff = coeff (the thing that multiplies -i*gen)
    # The effective rotation angle is hbar * full_coeff

    if not full_coeff.is_commutative:
        return (None, None)

    return (gen_name, full_coeff)


def _exact_rotate_operator(op, gen_name, angle_coeff, hbar):
    """Apply exact rotation to a single operator symbol.

    Args:
        op: SymPy Symbol (non-commutative operator).
        gen_name: Name of the rotation generator (e.g., 'Sx').
        angle_coeff: Coefficient such that rotation angle = hbar * angle_coeff.
        hbar: Planck's constant symbol.

    Returns:
        Rotated SymPy expression.
    """
    op_name = str(op)

    # Handle Sp, Sm, Jp, Jm by expanding to their definition
    if op_name in _RAISING_LOWERING:
        a_name, i_sign, b_name = _RAISING_LOWERING[op_name]
        a = sp.Symbol(a_name, commutative=False)
        b = sp.Symbol(b_name, commutative=False)
        expanded = a + i_sign * b
        # Recursively rotate each component
        rotated_a = _exact_rotate_operator(a, gen_name, angle_coeff, hbar)
        rotated_b = _exact_rotate_operator(b, gen_name, angle_coeff, hbar)
        return sp.expand(rotated_a + i_sign * rotated_b)

    # Look up rotation rule
    rule = _ROTATION_RULES.get((gen_name, op_name))
    if rule is None:
        # Operator not affected by this rotation (different subsystem or unknown)
        return op

    cos_op_name, sin_op_name, sign = rule

    if sin_op_name is None:
        # Unchanged (gen == op)
        return op

    cos_sym = sp.Symbol(cos_op_name, commutative=False)
    sin_sym = sp.Symbol(sin_op_name, commutative=False)
    hbar_theta = hbar * angle_coeff

    result = cos_sym * sp.cos(hbar_theta) + sign * sin_sym * sp.sin(hbar_theta)
    return sp.expand(result)


def exact_rotate_expression(expr, gen_name, angle_coeff, hbar, algebra):
    """Apply exact finite rotation to an entire expression.

    Decomposes the expression into (coeff, operators) terms, rotates each
    operator individually, and reconstructs.

    Args:
        expr: SymPy expression to rotate.
        gen_name: Name of the generator (e.g., 'Sx').
        angle_coeff: Rotation angle coefficient.
        hbar: Planck's constant.
        algebra: Algebra registry.

    Returns:
        Rotated SymPy expression.
    """
    terms = decompose_expression(expr)
    result = sp.Integer(0)

    for coeff, ops in terms:
        if not ops:
            # Pure commutative term — unchanged
            result = result + coeff
            continue

        # Rotate each operator in the monomial
        rotated_product = sp.Integer(1)
        for op in ops:
            rotated_op = _exact_rotate_operator(op, gen_name, angle_coeff, hbar)
            rotated_product = rotated_product * rotated_op

        result = result + coeff * rotated_product

    return sp.expand(result)


def try_exact_exp_conjugation(exp_arg, B, algebra):
    """Attempt exact finite-rotation conjugation: exp(A) * B * exp(-A).

    Detects if exp_arg (= A) is of the form -i*theta*X where X is a single
    spin operator. If so, applies exact SU(2) rotation instead of the
    Taylor-series Hadamard lemma.

    Args:
        exp_arg: The argument A inside exp(A).
        B: The middle expression being conjugated.
        algebra: Algebra registry.

    Returns:
        Rotated SymPy expression if exact rotation was applied, None otherwise.
    """
    gen_name, angle_coeff = _get_generator_info(exp_arg, algebra)
    if gen_name is None:
        return None

    hbar = algebra.hbar

    # Handle the case where B is itself an exponential: rotate its argument
    # exp(A) * exp(H) * exp(-A) = exp(rotate(H))
    if isinstance(B, OpExp) and len(B.args) == 1:
        H = B.args[0]
        rotated_H = exact_rotate_expression(H, gen_name, angle_coeff, hbar, algebra)
        return OpExp(rotated_H)

    # General case: rotate B directly
    return exact_rotate_expression(B, gen_name, angle_coeff, hbar, algebra)
