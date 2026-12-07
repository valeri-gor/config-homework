
"""Parse configuration files and evaluate constants."""

import operator
from pathlib import Path

from lark import Lark, Transformer


GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")

PARSER = Lark.open(
    str(GRAMMAR_PATH),
    parser="lalr",
    maybe_placeholders=False,
)


class ConfigError(ValueError):
    """Report configuration evaluation errors."""


def calculate(operation, values):
    """Evaluate an arithmetic operation."""
    left, right = values

    if not isinstance(left, int) or not isinstance(right, int):
        raise ConfigError("Arithmetic operands must be integers")

    try:
        result = operation(left, right)
    except ZeroDivisionError as error:
        raise ConfigError("modulo by zero") from error
    except ArithmeticError as error:
        raise ConfigError(str(error)) from error

    if not isinstance(result, int):
        raise ConfigError("Arithmetic result must be an integer")

    return result


class ConfigTransformer(Transformer):
    """Transform syntax trees into configuration values."""

    def __init__(self):
        """Initialize the constant table."""
        super().__init__()
        self.constants = {}

    def start(self, items):
        """Return the configuration without declarations."""
        return items[-1]

    def binary(self, items):
        """Convert a binary literal to an integer."""
        return int(items[0], 2)

    def decimal(self, items):
        """Convert a decimal expression operand."""
        return int(items[0])

    def array(self, items):
        """Create an array."""
        return list(items)

    def pair(self, items):
        """Create a dictionary entry."""
        return str(items[0]), items[1]

    def dictionary(self, items):
        """Create a dictionary and reject duplicate keys."""
        result = {}

        for name, value in items:
            if name in result:
                raise ConfigError(f"Duplicate key: {name}")
            result[name] = value

        return result

    def declaration(self, items):
        """Store a compile-time constant."""
        name, value = items
        name = str(name)

        if name in self.constants:
            raise ConfigError(f"Duplicate constant: {name}")

        self.constants[name] = value

    def reference(self, items):
        """Retrieve a previously declared constant."""
        name = str(items[0])

        if name not in self.constants:
            raise ConfigError(f"Unknown constant: {name}")

        return self.constants[name]

    def computation(self, items):
        """Return the evaluated expression."""
        return items[0]

    def add(self, items):
        """Calculate addition."""
        return calculate(operator.add, items)

    def subtract(self, items):
        """Calculate subtraction."""
        return calculate(operator.sub, items)

    def power(self, items):
        """Calculate exponentiation."""
        return calculate(operator.pow, items)

    def modulo(self, items):
        """Calculate the remainder."""
        return calculate(operator.mod, items)


def parse_config(source):
    """Parse source text and return its configuration value."""
    tree = PARSER.parse(source)
    return ConfigTransformer().transform(tree)
