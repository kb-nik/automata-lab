"""Операции над AST для построения ДКА по производным."""

import json
from collections.abc import Mapping


def nullable(ast: Mapping[str, object]) -> bool:
    """Проверить, принадлежит ли пустое слово языку выражения."""
    match ast:
        case {"op": "epsilon" | "star"}:
            return True
        case {"op": "empty" | "literal"}:
            return False
        case {"op": "union", "left": left, "right": right}:
            return nullable(left) or nullable(right)
        case {"op": "concat", "left": left, "right": right}:
            return nullable(left) and nullable(right)
        case _:
            raise ValueError(f"Некорректный узел AST: {ast!r}")


def _union(left: dict, right: dict) -> dict:
    if left["op"] == "empty":
        return right
    if right["op"] == "empty" or left == right:
        return left
    return {"op": "union", "left": left, "right": right}


def _concat(left: dict, right: dict) -> dict:
    if left["op"] == "empty" or right["op"] == "empty":
        return {"op": "empty"}
    if left["op"] == "epsilon":
        return right
    if right["op"] == "epsilon":
        return left
    return {"op": "concat", "left": left, "right": right}


def derivative(ast: dict, symbol: str) -> dict:
    """Вернуть выражение для слов, оставшихся после чтения символа."""
    match ast:
        case {"op": "empty" | "epsilon"}:
            return {"op": "empty"}
        case {"op": "literal", "value": value}:
            if value == symbol:
                return {"op": "epsilon"}
            return {"op": "empty"}
        case {"op": "union", "left": left, "right": right}:
            return _union(derivative(left, symbol), derivative(right, symbol))
        case {"op": "concat", "left": left, "right": right}:
            from_left = _concat(derivative(left, symbol), right)
            # Если левая часть допускает ε, символ можно взять и из правой.
            if nullable(left):
                return _union(from_left, derivative(right, symbol))
            return from_left
        case {"op": "star", "expr": body}:
            return _concat(derivative(body, symbol), ast)
        case _:
            raise ValueError(f"Некорректный узел AST: {ast!r}")


def _normalize_union(left: dict, right: dict) -> dict:
    parts = {}
    pending = [left, right]
    while pending:
        part = pending.pop()
        match part:
            case {"op": "union", "left": left_part, "right": right_part}:
                pending.extend([left_part, right_part])
            case {"op": "empty"}:
                continue
            case _:
                # Один и тот же AST даёт одинаковую строку для сортировки.
                key = json.dumps(part, sort_keys=True)
                parts[key] = part

    ordered_parts = iter(parts[key] for key in sorted(parts))
    result = next(ordered_parts, {"op": "empty"})
    for part in ordered_parts:
        result = {"op": "union", "left": result, "right": part}
    return result


def normalize(ast: dict) -> dict:
    """Упростить AST и привести объединения к единому виду."""
    match ast:
        case {"op": "empty" | "epsilon" | "literal"}:
            return ast
        case {"op": "union", "left": left, "right": right}:
            return _normalize_union(normalize(left), normalize(right))
        case {"op": "concat", "left": left, "right": right}:
            return _concat(normalize(left), normalize(right))
        case {"op": "star", "expr": body}:
            body = normalize(body)
            if body["op"] in {"empty", "epsilon"}:
                return {"op": "epsilon"}
            if body["op"] == "star":
                return body
            return {"op": "star", "expr": body}
        case _:
            raise ValueError(f"Некорректный узел AST: {ast!r}")
