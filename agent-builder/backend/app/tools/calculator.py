import ast
import math
import operator
from collections.abc import Callable


class CalculatorError(ValueError):
    pass


BinaryOperator = Callable[[float, float], float]
UnaryOperator = Callable[[float], float]

BINARY_OPERATORS: dict[type[ast.operator], BinaryOperator] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPERATORS: dict[type[ast.unaryop], UnaryOperator] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
MAX_EXPRESSION_LENGTH = 500
MAX_AST_NODES = 100
MAX_ABSOLUTE_VALUE = 1e100
MAX_EXPONENT = 100


def calculate(expression: str) -> int | float:
    if not expression.strip():
        raise CalculatorError("Calculator expression is required")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise CalculatorError("Calculator expression is too long")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise CalculatorError("Calculator expression is invalid") from error
    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise CalculatorError("Calculator expression is too complex")
    try:
        result = _evaluate(tree.body)
    except (ArithmeticError, OverflowError) as error:
        raise CalculatorError("Calculator operation failed") from error
    if not math.isfinite(result) or abs(result) > MAX_ABSOLUTE_VALUE:
        raise CalculatorError("Calculator result is outside the allowed range")
    return int(result) if result.is_integer() else result


def _evaluate(node: ast.expr) -> float:
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    ):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
        return UNARY_OPERATORS[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise CalculatorError("Calculator exponent is outside the allowed range")
        return BINARY_OPERATORS[type(node.op)](left, right)
    raise CalculatorError("Calculator expression contains an unsupported operation")
