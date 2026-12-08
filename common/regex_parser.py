"""Парсер регулярных выражений для JSON-контракта Automata Lab."""

from string import ascii_letters, digits
from typing import TypedDict


_LITERALS = frozenset(ascii_letters + digits)
_ATOM_STARTS = _LITERALS | {"(", "ε", "∅"}


class RegexPayload(TypedDict):
    version: int
    alphabet: list[str]
    ast: dict


class RegexSyntaxError(ValueError):
    """Ошибка синтаксиса с позицией в исходном выражении."""

    def __init__(self, message: str, position: int) -> None:
        self.position = position
        super().__init__(f"{message} (позиция {position})")


class _Parser:
    def __init__(self, expression: str) -> None:
        self.tokens = [
            (symbol, position)
            for position, symbol in enumerate(expression, start=1)
            if not symbol.isspace()
        ]
        self.tokens.append(("", len(expression) + 1))
        self.index = 0
        self.alphabet: set[str] = set()

    @property
    def symbol(self) -> str:
        return self.tokens[self.index][0]

    def take(self, symbol: str) -> bool:
        if self.symbol != symbol:
            return False
        self.index += 1
        return True

    def error(self, message: str) -> RegexSyntaxError:
        return RegexSyntaxError(message, self.tokens[self.index][1])

    def parse_union(self) -> dict:
        node = self.parse_concat()
        while self.take("+"):
            node = {"op": "union", "left": node, "right": self.parse_concat()}
        return node

    def parse_concat(self) -> dict:
        node = self.parse_star()
        while self.symbol in _ATOM_STARTS:
            node = {"op": "concat", "left": node, "right": self.parse_star()}
        return node

    def parse_star(self) -> dict:
        node = self.parse_atom()
        while self.take("*"):
            node = {"op": "star", "expr": node}
        return node

    def parse_atom(self) -> dict:
        symbol = self.symbol
        if symbol in _LITERALS:
            self.index += 1
            self.alphabet.add(symbol)
            return {"op": "literal", "value": symbol}
        if self.take("ε"):
            return {"op": "epsilon"}
        if self.take("∅"):
            return {"op": "empty"}
        if self.take("("):
            node = self.parse_union()
            if not self.take(")"):
                raise self.error("Ожидалась закрывающая скобка «)»")
            return node
        if not symbol:
            raise self.error("Ожидалось выражение, получен конец ввода")
        raise self.error(f"Ожидалось выражение, получен символ {symbol!r}")


def parse_regex(expression: str) -> RegexPayload:
    """Вернуть AST и отсортированный алфавит для модулей построения автоматов."""
    parser = _Parser(expression)
    ast = parser.parse_union()
    if parser.symbol:
        raise parser.error(f"Неожиданный символ {parser.symbol!r}")
    return {"version": 1, "alphabet": sorted(parser.alphabet), "ast": ast}
