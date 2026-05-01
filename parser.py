"""Lark-based expression parser for quantum operator algebra.

Supports implicit multiplication (i*theta*Sz ≡ i theta Sz), user-defined
commutative parameters, and all quantum operator syntax.
"""

import re
import sympy as sp
from lark import Lark, Transformer, v_args, Token


GRAMMAR = r"""
    ?start: expr

    ?expr: term
         | expr "+" term   -> add
         | expr "-" term   -> sub

    ?term: factor
         | term "*" factor -> mul
         | term "@" factor -> tensor_prod
         | term "/" factor -> div

    ?factor: imul
           | "-" imul      -> neg
           | "+" imul      -> pos

    ?imul: power
         | imul power      -> implicit_mul

    ?power: atom
           | atom "^" power -> pow

    ?atom: NUMBER                   -> number
          | NAME                    -> symbol
          | "(" expr ")"
          | "[" expr "," expr "]"   -> commutator
          | "exp" "(" expr ")"      -> exp_func
          | "BCH" "(" bch_args ")"  -> bch_func

    ?bch_args: bch_named
             | bch_positional

    bch_named: "X" "=" expr "," "Y" "=" expr ("," "order" "=" NUMBER)?
    bch_positional: expr "," expr ("," NUMBER)?

    NAME: /[a-zA-Z_][a-zA-Z0-9_]*[†‡]?/
    NUMBER: /[0-9]+(\\.[0-9]*)?([eE][+-]?[0-9]+)?/

    %import common.WS
    %ignore WS
"""

_parser_cache = {}

# Known non-commutative operator names (will be extended)
_NONCOMMUTATIVE_PATTERNS = [
    'Sx', 'Sy', 'Sz', 'Sp', 'Sm',
    'Jx', 'Jy', 'Jz', 'Jp', 'Jm',
    'a', 'adag',
    # Matches like Sx_1, Jz_2, a_3 etc.
    re.compile(r'^[SJ][xyzpm]_?\d*$'),
    re.compile(r'^[SJ][+-]_?\d*$'),
    re.compile(r'^a_?\d*$'),
    re.compile(r'^adag_?\d*$'),
]


def _is_noncommutative(name):
    """Check if a symbol name should be treated as a non-commutative operator."""
    for pat in _NONCOMMUTATIVE_PATTERNS:
        if isinstance(pat, str):
            if name == pat:
                return True
        else:  # compiled regex
            if pat.match(name):
                return True
    return False


def _preprocess_input(input_str):
    """Preprocess input string to handle special operator names."""
    s = input_str
    s = s.replace('a†', 'adag')
    s = s.replace('a⁺', 'adag')
    s = s.replace('adagger', 'adag')
    s = re.sub(r'(?<!\w)S\+(?!\w)', 'Sp', s)
    s = re.sub(r'(?<!\w)S\-(?!\w)', 'Sm', s)
    s = re.sub(r'(?<!\w)J\+(?!\w)', 'Jp', s)
    s = re.sub(r'(?<!\w)J\-(?!\w)', 'Jm', s)
    s = re.sub(r'(?<!\w)S\^2(?!\w)', 'S2', s)
    s = re.sub(r'(?<!\w)J\^2(?!\w)', 'J2', s)
    s = s.replace('ħ', 'hbar')
    # Convert common Greek letters to their Latin names for consistency
    s = s.replace('π', 'pi')
    s = s.replace('λ', 'lambda')
    s = s.replace('χ', 'chi')
    s = s.replace('τ', 'tau')
    s = s.replace('θ', 'theta')
    return s


class QuantumTransformer(Transformer):
    """Transforms Lark parse tree into SymPy expressions."""

    def __init__(self, algebra, symbol_table):
        super().__init__()
        self.algebra = algebra
        self.symbol_table = symbol_table

    @v_args(inline=True)
    def number(self, token):
        val = token.value
        if '.' in val or 'e' in val.lower():
            return sp.Float(val)
        return sp.Integer(val)

    @v_args(inline=True)
    def symbol(self, token):
        name = str(token)
        return self._resolve_symbol(name)

    def _resolve_symbol(self, name):
        """Resolve a symbol name — operators are non-commutative, parameters are commutative."""
        special = {
            'hbar': self.algebra.hbar,
            'i': sp.I,
            'pi': sp.pi,
            'S2': (self.symbol_table.get('Sx')**2
                    + self.symbol_table.get('Sy')**2
                    + self.symbol_table.get('Sz')**2),
            'J2': (self.symbol_table.get('Jx')**2
                    + self.symbol_table.get('Jy')**2
                    + self.symbol_table.get('Jz')**2),
            'Sp': self.symbol_table.get('Sp'),
            'Sm': self.symbol_table.get('Sm'),
            'Jp': self.symbol_table.get('Jp'),
            'Jm': self.symbol_table.get('Jm'),
            'adag': self.symbol_table.get('adag'),
        }
        if name in special:
            return special[name]
        if name in self.symbol_table:
            return self.symbol_table[name]
        # Unknown name: treat as commutative parameter (lambda, g, tau, theta, chi, X, etc.)
        if _is_noncommutative(name):
            return sp.Symbol(name, commutative=False)
        return sp.Symbol(name, commutative=True)

    @v_args(inline=True)
    def add(self, a, b):
        return a + b

    @v_args(inline=True)
    def sub(self, a, b):
        return a - b

    @v_args(inline=True)
    def mul(self, a, b):
        return a * b

    @v_args(inline=True)
    def implicit_mul(self, a, b):
        return a * b

    @v_args(inline=True)
    def div(self, a, b):
        return a / b

    @v_args(inline=True)
    def neg(self, a):
        return -a

    @v_args(inline=True)
    def pos(self, a):
        return a

    @v_args(inline=True)
    def pow(self, a, b):
        a_name = str(a) if isinstance(a, sp.Symbol) else None
        if a_name == 'S' and isinstance(b, sp.Integer) and b == 2:
            return (self.symbol_table.get('Sx')**2
                    + self.symbol_table.get('Sy')**2
                    + self.symbol_table.get('Sz')**2)
        if a_name == 'J' and isinstance(b, sp.Integer) and b == 2:
            return (self.symbol_table.get('Jx')**2
                    + self.symbol_table.get('Jy')**2
                    + self.symbol_table.get('Jz')**2)
        return a ** b

    @v_args(inline=True)
    def tensor_prod(self, a, b):
        from .tensor_product import TensorProduct, tensor_product
        if isinstance(a, TensorProduct):
            af = list(a.factors)
        else:
            af = [a]
        if isinstance(b, TensorProduct):
            bf = list(b.factors)
        else:
            bf = [b]
        return tensor_product(*(af + bf))

    @v_args(inline=True)
    def commutator(self, a, b):
        from .commutator import expand_commutator
        return expand_commutator(a, b, self.algebra)

    @v_args(inline=True)
    def exp_func(self, arg):
        from .op_exp import OpExp
        return OpExp(arg)

    def bch_func(self, args):
        for arg in args:
            if isinstance(arg, list) and len(arg) >= 2:
                x, y = arg[0], arg[1]
                order_val = arg[2] if len(arg) > 2 else sp.Integer(2)
                if isinstance(order_val, Token):
                    order_val = sp.Integer(int(order_val.value))
                if isinstance(order_val, (sp.Integer, sp.Float)):
                    order_val = int(order_val)
                else:
                    order_val = int(order_val)
                from .bch import bch_expand
                return bch_expand(x, y, order_val, self.algebra)
        raise ValueError("Could not parse BCH arguments")

    def bch_named(self, args):
        result = []
        for a in args:
            if isinstance(a, Token) and a.type == 'NUMBER':
                result.append(sp.Integer(int(a.value)))
            elif not isinstance(a, Token):
                result.append(a)
        if len(result) == 2:
            result.append(sp.Integer(2))
        return result

    def bch_positional(self, args):
        result = []
        for a in args:
            if isinstance(a, Token) and a.type == 'NUMBER':
                result.append(sp.Integer(int(a.value)))
            elif not isinstance(a, Token):
                result.append(a)
        if len(result) == 2:
            result.append(sp.Integer(2))
        return result


def parse_expression(input_str, algebra, symbol_table):
    """Parse a quantum algebra expression string into a SymPy expression."""
    processed = _preprocess_input(input_str.strip())
    grammar_key = 'main_v2'
    if grammar_key not in _parser_cache:
        _parser_cache[grammar_key] = Lark(GRAMMAR, parser='lalr', start='start')
    parser = _parser_cache[grammar_key]
    transformer = QuantumTransformer(algebra, symbol_table)
    try:
        tree = parser.parse(processed)
        result = transformer.transform(tree)
        return result
    except Exception as e:
        raise ValueError(f"Parse error for '{input_str}': {e}") from e
