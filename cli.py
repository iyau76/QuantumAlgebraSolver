#!/usr/bin/env python3
"""Command-line interface for QuantumAlgebraSolver.

Usage:
    python -m quantum.cli "[Sx, Sy]"                 # Single expression
    python -m quantum.cli "[Sx, Sy]" --format latex   # LaTeX output
    python -m quantum.cli --interactive               # Interactive REPL
    python -m quantum.cli --file expressions.txt      # Batch processing
"""

import sys
import argparse
from .core import QuantumAlgebraSolver


def parse_args():
    parser = argparse.ArgumentParser(
        description="QuantumAlgebraSolver — Quantum operator algebra CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  quantum "[Sx, Sy]"
  quantum "[Sx, Sy]" --format latex
  quantum "BCH(X=Sx, Y=Sy, order=3)"
  quantum "exp(i*theta*Sz) * Sx * exp(-i*theta*Sz)"
  quantum "Sy * Sx" --normal-order xyz
  quantum --interactive
  quantum --file input.txt
        """,
    )
    parser.add_argument(
        "expression",
        nargs="?",
        help="Expression to compute (e.g., '[Sx, Sy]', 'BCH(X=Sx, Y=Sy, order=2)')",
    )
    parser.add_argument(
        "--format", "-f",
        default="all",
        choices=["raw", "pbw_xyz", "pbw_zyx", "symmetrized", "latex", "all"],
        help="Output format (default: all)",
    )
    parser.add_argument(
        "--order", "-o",
        default="xyz",
        choices=["xyz", "zyx"],
        help="Primary normal-order target (default: xyz)",
    )
    parser.add_argument(
        "--normal-order", "-n",
        metavar="EXPR",
        help="Normal-order a single expression and exit",
    )
    parser.add_argument(
        "--file",
        metavar="FILE",
        help="Read expressions from file (one per line)",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Start interactive REPL mode",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    return parser.parse_args()


def print_result(result, fmt, use_color=True):
    """Print a single result."""
    if result.get("error"):
        print(f"  Error: {result['error']}")
        return

    if fmt == "all":
        _print_all_views(result, use_color)
    elif fmt in result:
        print(f"  {fmt}: {result[fmt]}")
    else:
        print(f"  (no {fmt} view available)")


def _print_all_views(result, use_color):
    """Print all views of a result."""
    views = [
        ("Input", result.get("input", "")),
        ("Raw", str(result.get("raw", ""))),
        ("PBW (xyz)", str(result.get("pbw_xyz", ""))),
        ("PBW (zyx)", str(result.get("pbw_zyx", ""))),
        ("Symmetrized", str(result.get("symmetrized", ""))),
        ("LaTeX", result.get("latex", "")),
    ]

    for label, value in views:
        if value:
            print(f"  {label:15s}: {value}")


def interactive_mode(solver, use_color=True):
    """Run an interactive REPL for quantum expressions."""
    print("=" * 60)
    print("  QuantumAlgebraSolver — Interactive REPL")
    print("  Type 'help' for commands, 'quit' to exit")
    print("  Built-in operators: Sx Sy Sz Jx Jy Jz S+ S- J+ J- a adag")
    print("=" * 60)

    while True:
        try:
            line = input("\nquantum> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not line:
            continue

        cmd = line.lower().split()[0]

        if cmd in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if cmd == "help":
            _print_help()
            continue

        if cmd == "order":
            parts = line.split()
            if len(parts) > 1:
                order = parts[1]
                print(f"  (Order switching not yet implemented in REPL)")
            else:
                print(f"  Current order: xyz")
            continue

        # Process as expression
        result = solver.solve(line)
        print_result(result, "all", use_color)
        print()


def _print_help():
    """Print REPL help."""
    print("""
  Commands:
    help       — Show this help
    quit/exit  — Exit the REPL

  Operators:
    Spin:      Sx, Sy, Sz, S+, S-, S^2 (or S2)
               Jx, Jy, Jz, J+, J-, J^2 (or J2)
    HO:        a, adag (or a†)
    Constants: hbar, i

  Syntax:
    [A, B]     — Commutator A*B - B*A
    A @ B      — Tensor product
    exp(X)     — Exponential
    BCH(X=..., Y=..., order=N)  — BCH expansion

  Examples:
    [Sx, Sy]
    [Sx^2, Sy^2]
    BCH(X=Sx, Y=Sy, order=3)
    exp(i*theta*Sz) * Sx * exp(-i*theta*Sz)
    Sx @ a + Sy @ adag
""")


def process_file(filepath, solver, fmt):
    """Process expressions from a file, one per line."""
    with open(filepath, 'r') as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            print(f"\n[{i}] {line}")
            result = solver.solve(line)
            print_result(result, fmt)


def main():
    args = parse_args()
    solver = QuantumAlgebraSolver()

    # Normal order mode
    if args.normal_order:
        result = solver.normal_order(args.normal_order, order=args.order)
        print(str(result))
        return

    # Interactive mode
    if args.interactive:
        interactive_mode(solver, use_color=not args.no_color)
        return

    # File mode
    if args.file:
        process_file(args.file, solver, args.format)
        return

    # Single expression mode
    if args.expression:
        result = solver.solve(args.expression, target_order=args.order)
        print_result(result, args.format, use_color=not args.no_color)
        return

    # No arguments — show help and enter interactive mode
    print("QuantumAlgebraSolver CLI")
    print("Usage: quantum <expression> [--format FMT] [--order ORD]")
    print("       quantum --interactive")
    print("       quantum --file FILE")
    print("       quantum -n <expression>")
    print()
    print("Try: quantum \"[Sx, Sy]\"")
    print()


if __name__ == "__main__":
    main()
