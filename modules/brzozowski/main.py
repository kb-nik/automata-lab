"""Построение ДКА по производным Бжозовского и запуск через JSON."""

import json
import sys
from collections import deque
from string import ascii_letters, digits

from .derivatives import derivative, normalize, nullable


def build_dfa(ast: dict, alphabet: list[str]) -> dict:
    """Обойти достижимые производные и собрать переходы ДКА."""
    start = "q0"
    start_expression = normalize(ast)
    states_by_expression = {json.dumps(start_expression, sort_keys=True): start}
    pending = deque([(start, start_expression)])
    finals = []
    transitions = []

    while pending:
        state, expression = pending.popleft()
        if nullable(expression):
            finals.append(state)

        for symbol in alphabet:
            next_expression = normalize(derivative(expression, symbol))
            key = json.dumps(next_expression, sort_keys=True)
            if key not in states_by_expression:
                name = f"q{len(states_by_expression)}"
                states_by_expression[key] = name
                pending.append((name, next_expression))

            transitions.append({
                "from": state,
                "symbol": symbol,
                "to": states_by_expression[key],
            })

    return {
        "kind": "dfa",
        "alphabet": alphabet,
        "states": list(states_by_expression.values()),
        "start": start,
        "finals": finals,
        "transitions": transitions,
    }


def main() -> int:
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Ожидался JSON-объект")
        version = payload.get("version")
        if type(version) is not int or version != 1:
            raise ValueError("Поддерживается только версия 1")
        ast = payload.get("ast")
        alphabet = payload.get("alphabet")
        if not isinstance(ast, dict):
            raise ValueError("Поле ast должно быть объектом")
        symbols = frozenset(ascii_letters + digits)
        if not isinstance(alphabet, list) or any(
            not isinstance(symbol, str) or symbol not in symbols for symbol in alphabet
        ):
            raise ValueError("Алфавит должен быть списком ASCII-букв и цифр")
        if len(set(alphabet)) != len(alphabet):
            raise ValueError("Алфавит содержит повторяющиеся символы")
        dfa = build_dfa(ast, alphabet)
    except (ValueError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print(json.dumps({"dfa": dfa}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
