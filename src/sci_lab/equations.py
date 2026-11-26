"""Small, deliberately restricted arithmetic language; no eval or Python execution."""

import ast
import operator

import numpy as np
from scipy.special import ellipk

FUNCTIONS = {"sqrt": np.sqrt, "sin": np.sin, "cos": np.cos,
             "exp": np.exp, "log": np.log, "log10": np.log10,
             "abs": np.abs, "ellipk": ellipk}
OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub,
             ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}


def evaluate(expression: str, **variables):
    """Evaluate numbers, named arrays and approved single-argument functions.

    Powers use **. Attributes, indexing, imports, strings and comprehensions
    are forbidden. Results must be finite and have a manageable magnitude.
    """
    if len(expression) > 500:
        raise ValueError("Equation is too long (maximum 500 characters).")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, RecursionError) as exc:
        raise ValueError("Invalid equation syntax; use ** for powers.") from exc
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("Equation is too complex.")
    names = {"pi": np.pi, "e": np.e, **variables}

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in names:
            return names[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return visit(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and np.any(np.abs(right) > 16):
                raise ValueError("Power exponent must be between -16 and 16.")
            return OPERATORS[type(node.op)](left, right)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords):
            return FUNCTIONS[node.func.id](visit(node.args[0]))
        raise ValueError("Unsupported equation element; use arithmetic and approved functions only.")

    try:
        with np.errstate(all="raise"):
            result = np.asarray(visit(tree), dtype=float)
    except (ArithmeticError, OverflowError) as exc:
        raise ValueError("Equation is undefined on the chosen data range.") from exc
    if not np.all(np.isfinite(result)) or np.any(np.abs(result) > 1e100):
        raise ValueError("Equation produced non-finite or excessive values.")
    return result
