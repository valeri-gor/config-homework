
"""Convert configuration files to JSON."""

import argparse
import json
import sys
from pathlib import Path

from lark.exceptions import UnexpectedInput, VisitError

from src.parser import ConfigError, parse_config


def parse_arguments():
    """Read command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Configuration language translator. Variant 4."
    )
    parser.add_argument(
        "--input", "-i", required=True, type=Path,
        help="Path to the input configuration file",
    )
    parser.add_argument(
        "--output", "-o", required=True, type=Path,
        help="Path to the output JSON file",
    )
    return parser.parse_args()


def convert_file(input_path, output_path):
    """Read, translate and save a configuration file."""
    source = input_path.read_text(encoding="utf-8")
    result = parse_config(source)
    content = json.dumps(result, indent=4, ensure_ascii=False)
    output_path.write_text(content + "\n", encoding="utf-8")


def main():
    """Run the translator and report errors."""
    args = parse_arguments()

    try:
        convert_file(args.input, args.output)
    except UnexpectedInput as error:
        print(
            f"Syntax error: line {error.line}, column {error.column}",
            file=sys.stderr,
        )
        return 1
    except VisitError as error:
        print(f"Error: {error.orig_exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, ConfigError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"JSON saved to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
