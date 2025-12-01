"""Minimal tools: only a safe calculator for arithmetic expressions."""
import math
from typing import Any, Callable, List

import numexpr
from langchain_core.tools import tool


@tool
def calculator(expression: str) -> str:
    """Evaluate a mathematical expression using numexpr in a restricted context.

    Guidance:
    - Provide a single-line arithmetic expression, e.g.:
      "37593 * 67", "(2 + 3) * 4", "pi * 2", "e ** 2"
    - Allowed constants in the local scope: pi, e
    - Returns the numeric result as a string
    """
    local_dict = {"pi": math.pi, "e": math.e}
    result = numexpr.evaluate(
        expression.strip(),
        global_dict={},  # no globals
        local_dict=local_dict,  # restricted set of constants
    )
    # Convert numpy scalar -> Python native if applicable
    try:
        value = result.item()
    except Exception:
        value = result
    return str(value)


TOOLS: List[Callable[..., Any]] = [calculator]
