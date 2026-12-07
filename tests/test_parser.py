
"""Test configuration language syntax and evaluation."""

import pytest
from lark.exceptions import UnexpectedInput, VisitError

from src.parser import ConfigError, parse_config


@pytest.mark.parametrize(
    "source, expected",
    [
        ("0b1010", 10),
        ("0B111", 7),
        ("0b0", 0),
        ("()", []),
        ("@{}", {}),
        ("(0b1, 0b10, 0b11)", [1, 2, 3]),
        ("@{ A = 0b10; }", {"A": 2}),
        ("((0b1, 0b10), (0b11))", [[1, 2], [3]]),
        ("@{ A = @{ B = 0b1; }; }", {"A": {"B": 1}}),
        ("(@{ A = 0b1; })", [{"A": 1}]),
        ("@{ A = (0b1, 0b10); }", {"A": [1, 2]}),
        ("var A = 0b101; #[A]", 5),
        ("var A = 0b101; #[A + 1]", 6),
        ("#[0b101 - 0b10]", 3),
        ("#[pow(2, 3)]", 8),
        ("#[mod(10, 3)]", 1),
        ("#[pow(2 + 1, 2) - mod(5, 2)]", 8),
        ("#[(2 + 3) - 1]", 4),
        ("#[1 - 2]", -1),
        ("var A = (0b1, 0b10); #[A]", [1, 2]),
        ("var A = @{ B = 0b1; }; #[A]", {"B": 1}),
        ("var A = 0b1; var B = #[A + 1]; #[B]", 2),
        ("@{ A = (#[1 + 2], #[pow(2, 2)]); }", {"A": [3, 4]}),
    ],
)
def test_valid_config(source, expected):
    """Check valid syntax and nested values."""
    assert parse_config(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        "",
        "0b102",
        "0b",
        "123",
        "@{ lower = 0b1; }",
        "@{ A1 = 0b1; }",
        "@{ A = 0b1 }",
        "(0b1 0b10)",
        "(0b1, 0b10",
        "@{ A = 0b1;",
        "var A = 0b1 #[A]",
        "#[1 * 2]",
        "#[pow(2)]",
        "#[1 + ]",
        '"text"',
    ],
)
def test_invalid_syntax(source):
    """Check rejection of invalid syntax."""
    with pytest.raises(UnexpectedInput):
        parse_config(source)


@pytest.mark.parametrize(
    "source, message",
    [
        ("#[UNKNOWN]", "Unknown constant"),
        ("#[mod(1, 0)]", "modulo by zero"),
        ("var A = 0b1; var A = 0b10; #[A]", "Duplicate constant"),
        ("@{ A = 0b1; A = 0b10; }", "Duplicate key"),
        ("var A = (); #[A + 1]", "operands must be integers"),
        ("#[pow(2, 1 - 2)]", "result must be an integer"),
    ],
)
def test_evaluation_errors(source, message):
    """Check errors during constant evaluation."""
    with pytest.raises(VisitError) as error:
        parse_config(source)

    assert isinstance(error.value.orig_exc, ConfigError)
    assert message in str(error.value.orig_exc)


def test_constant_isolation():
    """Ensure constants do not leak between translations."""
    parse_config("var A = 0b1; #[A]")

    with pytest.raises(VisitError):
        parse_config("#[A]")
