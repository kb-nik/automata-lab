"""Операции над AST для построения ДКА по производным."""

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
