import json


def nullable(ast: dict) -> bool:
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
    """Какие продолжения слова допустимы после чтения symbol?"""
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


def expression_key(ast: dict) -> str:
    """Одинаковые деревья дают одинаковую строку независимо от порядка полей."""
    return json.dumps(ast, sort_keys=True)


def _normalize_union(left: dict, right: dict) -> dict:
    # Повторы убираем по ключу: b + (a + b) превращается в a + b.
    parts = {}
    pending = [left, right]
    while pending:
        part = pending.pop()
        if part["op"] == "union":
            pending.append(part["left"])
            pending.append(part["right"])
        else:
            parts[expression_key(part)] = part

    result = {"op": "empty"}
    for key in sorted(parts):
        result = _union(result, parts[key])
    return result


def normalize(ast: dict) -> dict:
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
