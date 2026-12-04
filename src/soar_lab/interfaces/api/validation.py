"""Response contract validation helpers — full JSON Schema (Draft 7).

Delegates to the reference ``jsonschema`` implementation: every keyword
(``type``, ``required``, ``properties``, ``items``, ``enum``, ``pattern``,
``minLength``, ``minimum``, ``oneOf``, ``$ref``...) is enforced. The
previous hand-rolled subset silently ignored keywords it did not know —
a contract could declare ``minLength: 1`` and still accept empty strings.
"""

from typing import Any

import jsonschema
from jsonschema import Draft7Validator

__all__ = ["validate_response_schema"]


def validate_response_schema(data: Any, schema: Any) -> tuple[bool, list[str]]:
    """Validate *data* against a JSON Schema *schema*.

    Args:
        data: Data to validate (any type).
        schema: JSON Schema dict (Draft 7 semantics).

    Returns:
        tuple: ``(True, [])`` if valid, ``(False, [errors])`` if invalid.
        Errors are formatted ``<json_path>: <message>`` — ``$`` denotes
        the document root.

    A missing, non-dict or structurally invalid schema cannot judge the
    data and is treated as valid (same leniency as the previous subset
    implementation — a broken contract must not turn a check into an
    arbitrary rejection).
    """
    if not schema or not isinstance(schema, dict):
        return True, []
    try:
        Draft7Validator.check_schema(schema)
    except jsonschema.SchemaError:
        return True, []
    errors = [f"{e.json_path}: {e.message}" for e in Draft7Validator(schema).iter_errors(data)]
    return not errors, errors
