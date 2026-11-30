import ast
import operator

from langchain_core.tools import tool

from app.knowledge.rag import search_reference


@tool("search_course_pdf")
def search_course_pdf(query: str) -> str:
    """Retrieve relevant passages and page citations from the configured course PDF."""
    import json

    return json.dumps(search_reference(query), ensure_ascii=False)


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _evaluate(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 12:
            raise ValueError("Exponents must be between -12 and 12")
        result = _BINARY_OPERATORS[type(node.op)](left, right)
        if abs(result) > 1e30:
            raise ValueError("Calculation result is too large")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("Only basic arithmetic expressions are allowed")


@tool("calculate_expression")
def calculate_expression(expression: str) -> str:
    """Safely calculate a basic arithmetic expression supplied in a question."""
    if len(expression) > 120:
        raise ValueError("Expression is too long")
    try:
        result = _evaluate(ast.parse(expression, mode="eval").body)
    except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("Invalid arithmetic expression") from exc
    return str(result)
