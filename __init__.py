"""QuantumAlgebraSolver — A pure Python quantum operator algebra computation library.

Supports:
    - Spin operators: Sx, Sy, Sz, Jx, Jy, Jz, S+, S-, J+, J-, S^2, J^2
    - Harmonic oscillator operators: a, a† (adag)
    - Commutators: [A, B]
    - BCH expansion: BCH(X, Y, order=N)
    - Exponential conjugation: exp(A) * B * exp(-A)
    - Tensor products: A @ B
    - PBW normal ordering
    - Multi-view output: raw, pbw_xyz, pbw_zyx, symmetrized, LaTeX

Usage::

    from quantum import QuantumAlgebraSolver

    solver = QuantumAlgebraSolver()
    result = solver.solve("[Sx, Sy]")
    print(result['pbw_xyz'])   # i*hbar*Sz
    print(result['latex'])     # i \\hbar S_{z}
"""

from .core import QuantumAlgebraSolver
from .algebra import AlgebraRegistry, build_su2_algebra, build_ho_algebra, build_default_algebra
from .tensor_product import TensorProduct, tensor_product
from .normal_order import normal_order
from .commutator import expand_commutator, exp_conjugate
from .bch import bch_expand
from .parser import parse_expression
from .rotation import exact_rotate_expression, try_exact_exp_conjugation
from .op_exp import OpExp

__version__ = "0.1.0"
__all__ = [
    "QuantumAlgebraSolver",
    "AlgebraRegistry",
    "build_su2_algebra",
    "build_ho_algebra",
    "build_default_algebra",
    "TensorProduct",
    "tensor_product",
    "normal_order",
    "expand_commutator",
    "exp_conjugate",
    "bch_expand",
    "parse_expression",
]
