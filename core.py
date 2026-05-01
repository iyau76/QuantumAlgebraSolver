"""Core module — operator definitions, expression helpers, and QuantumAlgebraSolver API."""

import sympy as sp
from .algebra import build_default_algebra
from .normal_order import normal_order
from .commutator import expand_commutator, exp_conjugate
from .bch import bch_expand
from .parser import parse_expression
from .tensor_product import handle_tensor_products
from .simplify import heuristic_simplify
from .op_exp import OpExp


def _contains_opexp(expr):
    """Check if an expression contains any OpExp instances."""
    if isinstance(expr, OpExp):
        return True
    if isinstance(expr, sp.Mul):
        return any(_contains_opexp(a) for a in expr.args)
    if isinstance(expr, sp.Add):
        return any(_contains_opexp(a) for a in expr.args)
    if isinstance(expr, sp.Pow):
        return _contains_opexp(expr.base)
    return False


def _apply_commutator_doit(expr, strategy, algebra):
    """Replace every CommutatorOp in *expr* by its .doit(strategy) result."""
    from .commutator import CommutatorOp

    def _doit(op):
        return op.doit(strategy=strategy, algebra=algebra)

    # SymPy's replace with a type-matching function
    return expr.replace(
        lambda e: isinstance(e, CommutatorOp),
        _doit
    )


class QuantumAlgebraSolver:
    """Main solver class for quantum operator algebra computations.

    Supports polynomial and exponential modes for expression simplification.

    Usage::

        solver = QuantumAlgebraSolver()
        result = solver.solve("[Sx, Sy]")
        print(result['pbw_xyz'])   # i*hbar*Sz
        print(result['latex'])     # i \\hbar S_{z}
    """

    def __init__(self, hbar_symbol='hbar', algebras=None):
        self.hbar = sp.Symbol(hbar_symbol, commutative=True)
        self.algebra = algebras if algebras is not None else build_default_algebra(self.hbar)
        self._symbol_table = self._build_symbol_table()
        self._bch_order = 3       # default BCH expansion order
        self._hadamard_order = 4  # default Hadamard lemma expansion order

    def _build_symbol_table(self):
        table = {}
        table['Sx'] = sp.Symbol('Sx', commutative=False)
        table['Sy'] = sp.Symbol('Sy', commutative=False)
        table['Sz'] = sp.Symbol('Sz', commutative=False)
        table['Jx'] = sp.Symbol('Jx', commutative=False)
        table['Jy'] = sp.Symbol('Jy', commutative=False)
        table['Jz'] = sp.Symbol('Jz', commutative=False)
        for name in ['Sp', 'Sm', 'Jp', 'Jm']:
            table[name] = sp.Symbol(name, commutative=False)
        table['a'] = sp.Symbol('a', commutative=False)
        table['adag'] = sp.Symbol('adag', commutative=False)
        table['a†'] = sp.Symbol('adag', commutative=False)
        table['hbar'] = self.hbar
        table['ħ'] = self.hbar
        table['i'] = sp.I
        return table

    def get_operator(self, name):
        if name in self.algebra._definitions:
            return self.algebra._definitions[name]
        return self._symbol_table.get(name)

    def parse(self, input_str, definitions=None):
        from .substitutions import apply_substitutions
        if definitions:
            return apply_substitutions(input_str, definitions, self)
        return parse_expression(input_str, self.algebra, self._symbol_table)

    def solve(self, input_str, target_order='xyz', mode='polynomial',
              definitions=None, sort_ascending=None):
        """Parse and compute all views for an input expression.

        Args:
            input_str: Expression string.
            target_order: Primary normal-order target ('xyz' or 'zyx').
            mode: 'polynomial' or 'exponential'.
            definitions: Optional dict of {Symbol: definition_string}.
            sort_ascending: If True, sort terms low-to-high degree.
                            If False, sort high-to-low.
                            If None, keep natural order.

        Returns:
            Structured dict.
        """
        result = {'input': input_str, 'mode': mode}
        try:
            expr = self.parse(input_str, definitions=definitions)
        except Exception as e:
            result['error'] = str(e)
            return result
        return self.compute(expr, target_order, input_str=input_str, mode=mode,
                            sort_ascending=sort_ascending)

    def compute(self, expr, target_order='xyz', input_str=None, mode='polynomial',
                sort_ascending=None):
        result = {}
        if input_str:
            result['input'] = input_str
        result['mode'] = mode

        try:
            from .commutator import CommutatorOp
            from .utils import safe_simplify

            # Phase 5: _resolve only does structural work (tensor, rotation, exp).
            #          It NEVER touches CommutatorOp or calls normal_order.
            ast_expr = self._resolve(expr, mode=mode)

            # ── Intermediate view: Leibniz expand ──
            result['intermediate'] = _apply_commutator_doit(
                ast_expr, strategy='leibniz', algebra=self.algebra)

            # ── Symmetrized view: heuristic on intermediate ──
            result['symmetrized'] = heuristic_simplify(
                result['intermediate'], self.algebra)

            # ── Raw view: mechanical A*B - B*A ──
            raw_expr = _apply_commutator_doit(
                ast_expr, strategy='raw', algebra=self.algebra)
            result['raw'] = safe_simplify(raw_expr)

            # ── PBW views: raw-expand → normal_order ──
            order_specs = {
                'xyz': ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz',
                        'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag'],
                'zyx': ['Sz', 'Sy', 'Sx', 'Jz', 'Jy', 'Jx',
                        'Jp', 'Jm', 'Sp', 'Sm', 'a', 'adag'],
            }
            for view_name, order in order_specs.items():
                try:
                    # raw_expr has no CommutatorOp → safe for normal_order
                    no = normal_order(raw_expr, order, self.algebra)
                    if sort_ascending is not None:
                        from .term_order import sort_terms
                        no = sort_terms(no, ascending=sort_ascending)
                    result[f'pbw_{view_name}'] = no
                except Exception as e:
                    result[f'pbw_{view_name}'] = f"Error: {e}"

            # ── LaTeX & input_format for ALL views ──
            view_keys = ['raw', 'intermediate', 'symmetrized',
                         'pbw_xyz', 'pbw_zyx']
            for vk in view_keys:
                v = result.get(vk)
                if v is not None and not isinstance(v, str):
                    result[f'latex_{vk}'] = self._to_latex(v)
                    result[f'input_fmt_{vk}'] = self._to_input_format(v)
            # Backward-compatible defaults
            pbw_expr = result.get(f'pbw_{target_order}')
            if pbw_expr is not None and not isinstance(pbw_expr, str):
                result['latex'] = result.get(f'latex_pbw_{target_order}', '')
                result['input_format'] = result.get(f'input_fmt_pbw_{target_order}', '')

        except Exception as e:
            result['error'] = str(e)

        return result

    def _to_latex(self, expr):
        """Convert expression to LaTeX with proper operator subscript formatting.

        Note: sp.latex() already outputs \\hbar for Symbol('hbar'), so we do NOT
        re-replace hbar — that would double the backslash.
        """
        s = sp.latex(expr)
        # Fix operators that need subscripts: Sx -> S_x, Jz -> J_z, etc.
        for op in ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz']:
            s = s.replace(op, f'{op[0]}_{{{op[1]}}}')
        for op in ['Sp', 'Sm', 'Jp', 'Jm']:
            base, sub = op[0], op[1]
            sub_map = {'p': '+', 'm': '-'}
            s = s.replace(op, f'{base}_{{{sub_map.get(sub, sub)}}}')
        # adag -> a^\\dagger
        s = s.replace('adag', r'a^\dagger')
        return s

    def _to_input_format(self, expr):
        """Convert a SymPy expression back to the tool's input language.

        Rules:
            I → i, **n → ^n, * → ' ' (implicit multiplication),
            Sp → S+, Sm → S-, Jp → J+, Jm → J-.
        """
        s = str(expr)
        # Order matters: do ** before *
        s = s.replace('**', '^')
        s = s.replace('*', ' ')
        s = s.replace('I ', 'i ')
        s = s.replace(' I', ' i')
        s = s.replace('(I)', '(i)')
        # Fix: standalone I at end or beginning
        if s.endswith(' I'):
            s = s[:-2] + ' i'
        if s.startswith('I '):
            s = 'i ' + s[2:]
        if s == 'I':
            s = 'i'
        # Operator display names
        s = s.replace('Sp', 'S+')
        s = s.replace('Sm', 'S-')
        s = s.replace('Jp', 'J+')
        s = s.replace('Jm', 'J-')
        # Clean up double spaces
        import re
        s = re.sub(r' {2,}', ' ', s)
        return s.strip()

    def _intermediate_form(self, expr, order, algebra):
        """Return intermediate commutator form before full simplification."""
        if isinstance(expr, sp.Add) and len(expr.args) >= 4:
            # Already simplified — try to produce less-simplified view
            # This is a heuristic: collect terms without coefficient simplification
            from .utils import decompose_expression, reconstruct_expression
            terms = decompose_expression(expr)
            # Return with coefficients as-is (no sp.simplify on coefficients)
            result = sp.Integer(0)
            for coeff, ops in terms:
                from .utils import reconstruct_term
                result = result + reconstruct_term(coeff, ops)
            return result
        return expr

    def _resolve(self, expr, mode='polynomial'):
        """Resolve commutators, BCH, tensor products, conjugation, and exponential products."""
        expr = handle_tensor_products(expr)
        expr = self._detect_exp_conjugation(expr)

        # In both modes, resolve products of exponentials into one exponential
        expr = self._resolve_exp_product(expr)

        # In polynomial mode, unwrap the outer OpExp so the exponent is expanded
        # as a plain polynomial by the normal-order engine.
        if mode == 'polynomial' and isinstance(expr, OpExp) and len(expr.args) == 1:
            return expr.args[0]

        return expr

    def _detect_exp_conjugation(self, expr):
        """Detect and expand exp(A)*B*exp(-A) pattern.

        Only applies when the middle expression B is a *polynomial* (no OpExp inside).
        For products of multiple exponentials like exp(A)*exp(B)*exp(-A)*exp(-B),
        the conjugations cancel and we must use BCH on the full product instead.

        Tries exact SU(2) rotation first (for macroscopic angles like π/2).
        Falls back to Taylor-series Hadamard lemma if exact rotation doesn't apply.
        """
        if not isinstance(expr, sp.Mul):
            return expr
        args = list(expr.args)
        for i, arg_i in enumerate(args):
            if not (isinstance(arg_i, OpExp) and len(arg_i.args) == 1):
                continue
            x_i = arg_i.args[0]
            for j, arg_j in enumerate(args):
                if j <= i:
                    continue
                if not (isinstance(arg_j, OpExp) and len(arg_j.args) == 1):
                    continue
                x_j = arg_j.args[0]
                # Structural check: x_j == -x_i means x_j + x_i == 0
                if x_j + x_i == 0:
                    middle_args = [args[k] for k in range(len(args)) if k != i and k != j]
                    y = middle_args[0] if len(middle_args) == 1 else (sp.Mul(*middle_args) if middle_args else sp.Integer(1))

                    # Only apply conjugation if middle is a plain polynomial (no exp inside).
                    # Products of exponentials need BCH on the full product, not conjugation.
                    if _contains_opexp(y):
                        continue

                    # 1) Try exact SU(2) rotation (handles macroscopic angles exactly)
                    from .rotation import try_exact_exp_conjugation
                    exact = try_exact_exp_conjugation(x_i, y, self.algebra)
                    if exact is not None:
                        return exact

                    # 2) Fall back to Taylor-series Hadamard lemma
                    from .commutator import exp_conjugate
                    return exp_conjugate(x_i, y, order=self._hadamard_order, algebra=self.algebra)
        return expr

    def _resolve_exp_product(self, expr):
        """Detect product of exponentials and attempt BCH-based reduction.

        Handles patterns like: exp(A)*exp(B)*exp(C)*... -> exp(BCH)
        """
        if not isinstance(expr, sp.Mul):
            return expr

        args = list(expr.args)
        exp_factors = []
        non_exp_factors = []
        for arg in args:
            if isinstance(arg, OpExp) and len(arg.args) == 1:
                exp_factors.append(arg.args[0])
            else:
                non_exp_factors.append(arg)

        # Only process if we have at least 2 exponential factors
        if len(exp_factors) < 2:
            return expr

        # Combine exponentials: exp(A)*exp(B) = exp(BCH(A,B))
        # For multiple: exp(A)*exp(B)*exp(C) = exp(BCH(BCH(A,B), C))
        from .bch import bch_expand
        combined = exp_factors[0]
        for i in range(1, len(exp_factors)):
            combined = bch_expand(combined, exp_factors[i], order=self._bch_order, algebra=self.algebra)

        result = OpExp(combined)
        if non_exp_factors:
            result = result * sp.Mul(*non_exp_factors)

        return result

    def normal_order(self, expr, order='xyz'):
        if isinstance(expr, str):
            expr = self.parse(expr)
        expr = self._resolve(expr)
        order_list = self._resolve_order(order)
        return normal_order(expr, order_list, self.algebra)

    def commutator(self, a, b):
        if isinstance(a, str):
            a = self.parse(a)
        if isinstance(b, str):
            b = self.parse(b)
        return expand_commutator(a, b, self.algebra)

    def bch_expand(self, x_expr, y_expr, order=2):
        if isinstance(x_expr, str):
            x_expr = self.parse(x_expr)
        if isinstance(y_expr, str):
            y_expr = self.parse(y_expr)
        return bch_expand(x_expr, y_expr, order, self.algebra)

    def exp_conjugate(self, a_expr, b_expr, order=3):
        if isinstance(a_expr, str):
            a_expr = self.parse(a_expr)
        if isinstance(b_expr, str):
            b_expr = self.parse(b_expr)
        return exp_conjugate(a_expr, b_expr, order, self.algebra)

    def _resolve_order(self, order):
        order_map = {
            'xyz': ['Sx', 'Sy', 'Sz', 'Jx', 'Jy', 'Jz', 'Sp', 'Sm', 'Jp', 'Jm', 'a', 'adag'],
            'zyx': ['Sz', 'Sy', 'Sx', 'Jz', 'Jy', 'Jx', 'Jp', 'Jm', 'Sp', 'Sm', 'a', 'adag'],
            'ho': ['adag', 'a'],
            'ho_rev': ['a', 'adag'],
        }
        return order_map.get(order, order_map['xyz'])
