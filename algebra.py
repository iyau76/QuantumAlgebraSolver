"""Algebra registry — stores commutation relations and normal-ordering rules.

Supports built-in SU(2), harmonic oscillator, and user-extensible custom algebras.
"""

import sympy as sp


class AlgebraRegistry:
    """Registry of commutation relations for quantum operator algebras.

    Each rule maps (operator_name_a, operator_name_b) -> commutator_expression,
    where commutator_expression is a SymPy expression.
    """

    def __init__(self, hbar=None):
        self.hbar = hbar if hbar is not None else sp.Symbol('hbar', commutative=True)
        self._rules = {}  # {(a_name, b_name): expr}  meaning [a, b] = expr
        self._subsystems = {}  # {op_name: subsystem_id}
        self._casimirs = {}  # {op_name: expression}
        self._definitions = {}  # {op_name: definition_expr}  for S+, S-, etc.

    @property
    def rules(self):
        return self._rules

    def add_rule(self, a_name, b_name, commutator_expr):
        """Add a commutation relation [a, b] = commutator_expr.

        Automatically derives [b, a] = -[a, b].
        """
        self._rules[(a_name, b_name)] = commutator_expr
        self._rules[(b_name, a_name)] = -commutator_expr

    def add_definition(self, name, expr):
        """Register a composite operator definition (e.g., S+ = Sx + i*Sy)."""
        self._definitions[name] = expr

    def add_casimir(self, name, expr):
        """Register a Casimir operator that commutes with all generators."""
        self._casimirs[name] = expr

    def set_subsystem(self, op_name, subsystem_id):
        """Assign an operator to a subsystem. Operators in different subsystems commute."""
        self._subsystems[op_name] = subsystem_id

    def get_commutator(self, a_name, b_name):
        """Get the commutator [a, b] if known, else None."""
        return self._rules.get((a_name, b_name))

    def get_subsystem(self, op_name):
        """Get the subsystem ID for an operator, or None."""
        return self._subsystems.get(op_name)

    def same_subsystem(self, a_name, b_name):
        """Check if two operators belong to the same subsystem."""
        sa = self._subsystems.get(a_name)
        sb = self._subsystems.get(b_name)
        if sa is None or sb is None:
            return True  # unassigned operators are assumed same subsystem
        return sa == sb

    def get_definition(self, name):
        """Get the definition of a composite operator."""
        return self._definitions.get(name)


def build_su2_algebra(hbar=None):
    """Build the SU(2) algebra: [S_i, S_j] = i*hbar*epsilon_ijk*S_k."""
    h = hbar if hbar is not None else sp.Symbol('hbar', commutative=True)
    reg = AlgebraRegistry(hbar=h)

    # SU(2) commutation relations: [S_i, S_j] = i*hbar*epsilon_ijk*S_k
    Sx = sp.Symbol('Sx', commutative=False)
    Sy = sp.Symbol('Sy', commutative=False)
    Sz = sp.Symbol('Sz', commutative=False)

    reg.add_rule('Sx', 'Sy', sp.I * h * Sz)
    reg.add_rule('Sy', 'Sz', sp.I * h * Sx)
    reg.add_rule('Sz', 'Sx', sp.I * h * Sy)

    # J operators (same algebra, different naming)
    Jx = sp.Symbol('Jx', commutative=False)
    Jy = sp.Symbol('Jy', commutative=False)
    Jz = sp.Symbol('Jz', commutative=False)

    reg.add_rule('Jx', 'Jy', sp.I * h * Jz)
    reg.add_rule('Jy', 'Jz', sp.I * h * Jx)
    reg.add_rule('Jz', 'Jx', sp.I * h * Jy)

    # Raising/lowering operators: S± = Sx ± i*Sy, J± = Jx ± i*Jy
    Sp = Sx + sp.I * Sy
    Sm = Sx - sp.I * Sy
    Jp = Jx + sp.I * Jy
    Jm = Jx - sp.I * Jy

    reg.add_definition('S+', Sp)
    reg.add_definition('S-', Sm)
    reg.add_definition('Sp', Sp)
    reg.add_definition('Sm', Sm)
    reg.add_definition('J+', Jp)
    reg.add_definition('J-', Jm)
    reg.add_definition('Jp', Jp)
    reg.add_definition('Jm', Jm)

    # Commutation relations for S±, J±
    # Also register under both 'S+'/'S-' and 'Sp'/'Sm' (parser alias) names
    for s_plus, s_minus, j_plus, j_minus in [
        ('S+', 'S-', 'J+', 'J-'),
        ('Sp', 'Sm', 'Jp', 'Jm'),
    ]:
        reg.add_rule('Sz', s_plus, h * Sp)
        reg.add_rule('Sz', s_minus, -h * Sm)
        reg.add_rule(s_plus, s_minus, 2 * h * Sz)
        reg.add_rule('Jz', j_plus, h * Jp)
        reg.add_rule('Jz', j_minus, -h * Jm)
        reg.add_rule(j_plus, j_minus, 2 * h * Jz)

    # Casimir operators: S^2 = Sx^2+Sy^2+Sz^2, J^2 = Jx^2+Jy^2+Jz^2
    S2 = Sx**2 + Sy**2 + Sz**2
    J2 = Jx**2 + Jy**2 + Jz**2
    reg.add_casimir('S^2', S2)
    reg.add_casimir('S2', S2)
    reg.add_casimir('J^2', J2)
    reg.add_casimir('J2', J2)

    # S and J are DIFFERENT subsystems (they act on different Hilbert spaces)
    for name in ['Sx', 'Sy', 'Sz', 'S+', 'S-', 'Sp', 'Sm', 'S^2', 'S2']:
        reg.set_subsystem(name, 1)  # Spin-1/2 operators
    for name in ['Jx', 'Jy', 'Jz', 'J+', 'J-', 'Jp', 'Jm', 'J^2', 'J2']:
        reg.set_subsystem(name, 2)  # Angular momentum operators

    return reg


def build_ho_algebra(hbar=None):
    """Build the harmonic oscillator algebra: [a, a†] = 1."""
    h = hbar if hbar is not None else sp.Symbol('hbar', commutative=True)
    reg = AlgebraRegistry(hbar=h)

    a = sp.Symbol('a', commutative=False)
    adag = sp.Symbol('adag', commutative=False)

    # The fundamental commutation relation: [a, a†] = 1
    reg.add_rule('a', 'adag', sp.Integer(1))

    # Also support alternative names
    reg.add_rule('a', 'a†', sp.Integer(1))

    # HO operators are subsystem 2 by default (different from spin)
    reg.set_subsystem('a', 2)
    reg.set_subsystem('adag', 2)
    reg.set_subsystem('a†', 2)

    return reg


def build_default_algebra(hbar=None):
    """Build the default algebra with SU(2) + harmonic oscillator rules."""
    h = hbar if hbar is not None else sp.Symbol('hbar', commutative=True)

    su2 = build_su2_algebra(h)
    ho = build_ho_algebra(h)

    # Merge into su2 registry
    for key, val in ho._rules.items():
        su2._rules[key] = val
    for key, val in ho._subsystems.items():
        su2._subsystems[key] = val
    for key, val in ho._casimirs.items():
        su2._casimirs[key] = val
    for key, val in ho._definitions.items():
        su2._definitions[key] = val

    return su2
