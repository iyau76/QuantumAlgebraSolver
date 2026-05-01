"""Variable substitution engine for quantum algebra expressions.

Allows users to define intermediate variables like::

    theta_xy = (gx*Omega + gy*Pi)/(Omega^2 - Pi^2)

These are substituted into the main expression before computation.
"""

import re
import sympy as sp


def parse_definitions(text, symbol_table=None):
    """Parse a multi-line string of variable definitions.

    Each line should be of the form:  name = expression
    Lines starting with # are comments; blank lines are ignored.

    Returns a dict mapping SymPy Symbol -> SymPy expression.
    """
    if not text or not text.strip():
        return {}

    subs = {}
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' not in line:
            continue

        name, expr_str = line.split('=', 1)
        name = name.strip()
        expr_str = expr_str.strip()

        if not name or not expr_str:
            continue

        # Create the substitution symbol (commutative parameter)
        sym = sp.Symbol(name, commutative=True)
        subs[sym] = expr_str

    return subs


def apply_substitutions(expr_str, definitions, solver):
    """Apply variable definitions to an expression string.

    Substitution is done textually on the expression string, then the
    result is parsed through the solver's parser.

    Args:
        expr_str: The main expression string.
        definitions: Dict of {Symbol: definition_string}.
        solver: QuantumAlgebraSolver instance (for parsing).

    Returns:
        Parsed SymPy expression with substitutions applied.
    """
    if not definitions:
        return solver.parse(expr_str)

    s = expr_str

    # Process definitions in order of decreasing length to avoid partial matches
    for sym, defn_str in sorted(definitions.items(), key=lambda x: -len(str(x[0]))):
        name = str(sym)
        # Replace the variable name with its definition, wrapped in parens
        # Use word-boundary-aware replacement to avoid matching substrings
        pattern = r'(?<![a-zA-Z0-9_])' + re.escape(name) + r'(?![a-zA-Z0-9_])'
        s = re.sub(pattern, '(' + defn_str + ')', s)

    return solver.parse(s)
