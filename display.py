"""Multi-view output formatting.

Provides multi-view output for quantum expressions:
    - raw: Unprocessed expression
    - pbw_xyz: Normal-ordered with Sx < Sy < Sz
    - pbw_zyx: Normal-ordered with Sz < Sy < Sx
    - intermediate: Commutator before full coefficient simplification
    - symmetrized: Heuristic human-friendly form
    - latex: LaTeX representation
"""

import sympy as sp


def format_result(expr, view, algebra):
    """Format an expression for a specific view."""
    if view == 'latex':
        return _to_latex(expr)
    elif view == 'symmetrized':
        from .simplify import heuristic_simplify
        simplified = heuristic_simplify(expr, algebra)
        return _pretty_str(simplified)
    else:
        return _pretty_str(expr)


def _to_latex(expr):
    """Convert expression to LaTeX with proper formatting.

    Note: sp.latex() already outputs \\hbar for Symbol('hbar').
    """
    s = sp.latex(expr)
    s = s.replace('adag', r'a^\dagger')
    for op in ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz']:
        s = s.replace(op, f'{op[0]}_{{{op[1]}}}')
    for op, sub in [('Sp', '+'), ('Sm', '-'), ('Jp', '+'), ('Jm', '-')]:
        s = s.replace(op, f'{op[0]}_{{{sub}}}')
    return s


def _pretty_str(expr):
    """Convert a SymPy expression to a pretty string."""
    s = str(expr)
    s = s.replace('**', '^')
    s = s.replace('*', ' ')
    s = s.replace('hbar', 'ħ')
    s = s.replace('adag', 'a†')
    s = s.replace('Sp', 'S⁺')
    s = s.replace('Sm', 'S⁻')
    s = s.replace('Jp', 'J⁺')
    s = s.replace('Jm', 'J⁻')
    import re
    s = re.sub(r'\s*\^\s*', '^', s)
    s = re.sub(r'\s{2,}', ' ', s)
    return s


def structured_output(expr, algebra, target_order='xyz'):
    """Build a structured result dict for an expression."""
    from .normal_order import normal_order
    from .simplify import heuristic_simplify

    result = {}
    result['raw'] = _pretty_str(expr)

    order_specs = {
        'xyz': ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz', 'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag'],
        'zyx': ['Sz', 'Sy', 'Sx', 'Jz', 'Jy', 'Jx', 'Jp', 'Jm', 'Sp', 'Sm', 'a', 'adag'],
    }

    for view_name, order in order_specs.items():
        try:
            no = normal_order(expr, order, algebra)
            result[f'pbw_{view_name}'] = _pretty_str(no)
        except Exception as e:
            result[f'pbw_{view_name}'] = f"Error: {e}"

    try:
        pbw_xyz = normal_order(expr, order_specs['xyz'], algebra)
        result['symmetrized'] = _pretty_str(heuristic_simplify(pbw_xyz, algebra))
    except Exception:
        result['symmetrized'] = result.get('pbw_xyz', 'Error')

    try:
        pbw_xyz = normal_order(expr, order_specs['xyz'], algebra)
        result['latex'] = _to_latex(pbw_xyz)
    except Exception as e:
        result['latex'] = f"Error: {e}"

    return result
