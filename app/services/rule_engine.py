import operator
import re
from string import Formatter
from typing import Any


MISSING = object()


def get_value(payload: dict, field_path: str) -> Any:
    current: Any = payload

    for part in field_path.split("."):
        if isinstance(current, dict):
            current = current.get(part, MISSING)
        elif isinstance(current, list) and part.isdecimal():
            index = int(part)
            current = current[index] if 0 <= index < len(current) else MISSING
        else:
            return MISSING

        if current is MISSING:
            return MISSING

    return current


def _to_number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _compare_numbers(actual: Any, expected: Any, compare) -> bool:
    actual_number = _to_number(actual)
    expected_number = _to_number(expected)

    if actual_number is None or expected_number is None:
        return False

    return compare(actual_number, expected_number)


def evaluate(payload: dict, field: str, rule_operator: str, expected: str | None = None) -> tuple[bool, Any | None]:
    actual = get_value(payload, field)

    if rule_operator == "exists":
        return actual is not MISSING, None if actual is MISSING else actual

    if rule_operator == "not_exists":
        return actual is MISSING, None if actual is MISSING else actual

    if actual is MISSING:
        return False, None

    actual_text = str(actual)
    expected_text = "" if expected is None else str(expected)

    try:
        regex_matched = re.search(expected_text, actual_text) is not None
    except re.error:
        regex_matched = False

    checks = {
        "equals": actual_text == expected_text,
        "not_equals": actual_text != expected_text,
        "contains": expected_text in actual_text,
        "not_contains": expected_text not in actual_text,
        "starts_with": actual_text.startswith(expected_text),
        "ends_with": actual_text.endswith(expected_text),
        "in": actual_text in [item.strip() for item in expected_text.split(",")],
        "regex": regex_matched,
        "gt": _compare_numbers(actual, expected, operator.gt),
        "gte": _compare_numbers(actual, expected, operator.ge),
        "lt": _compare_numbers(actual, expected, operator.lt),
        "lte": _compare_numbers(actual, expected, operator.le),
    }

    return checks.get(rule_operator, False), actual


def render_message(template: str, payload: dict) -> str:
    result = template

    for _, field_name, _, _ in Formatter().parse(template):
        if not field_name:
            continue

        value = get_value(payload, field_name)
        result = result.replace("{" + field_name + "}", "" if value is MISSING else str(value))

    return result
