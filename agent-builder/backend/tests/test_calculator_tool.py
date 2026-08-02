import pytest

from app.tools import CalculatorError, calculate


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", 14), ("(10 - 4) / 2", 3), ("2 ** 8", 256), ("-5 % 3", 1)],
)
def test_calculates_numeric_expressions(expression: str, expected: int) -> None:
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    ["open('secret')", "value + 1", "[1, 2, 3]", "2 ** 101", "1 / 0"],
)
def test_rejects_unsafe_or_invalid_expressions(expression: str) -> None:
    with pytest.raises(CalculatorError):
        calculate(expression)
