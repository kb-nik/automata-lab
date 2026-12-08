import unittest

from common.regex_parser import parse_regex
from modules.brzozowski.derivatives import derivative, normalize, nullable


class DerivativeTests(unittest.TestCase):
    def test_derivative_by_one_symbol(self):
        for expression, symbol, expected in [
            ("∅", "a", "∅"),
            ("ε", "a", "∅"),
            ("a", "a", "ε"),
            ("a", "b", "∅"),
            ("a+b", "b", "ε"),
            ("ab", "a", "b"),
            ("ab", "b", "∅"),
            ("(ε+a)b", "a", "b"),
            ("(ε+a)b", "b", "ε"),
            ("(ε+a)a", "a", "a+ε"),
            ("a*", "a", "a*"),
            ("a*", "b", "∅"),
        ]:
            with self.subTest(expression=expression, symbol=symbol):
                ast = parse_regex(expression)["ast"]
                self.assertEqual(derivative(ast, symbol), parse_regex(expected)["ast"])

    def test_reading_a_word(self):
        for word, accepted in [("", False), ("0a", True), ("0aba", True), ("1a", False)]:
            with self.subTest(word=word):
                ast = parse_regex("(0+1)*0a(ba)*")["ast"]
                for symbol in word:
                    ast = derivative(ast, symbol)
                self.assertEqual(nullable(ast), accepted)


class NormalizeTests(unittest.TestCase):
    def test_union_is_flattened_sorted_and_deduplicated(self):
        expected = parse_regex("a+b+c")["ast"]
        for expression in ["a+(b+c)", "(c+a)+(b+a)", "a+(∅+b)+c", "ε(c+a)+b"]:
            with self.subTest(expression=expression):
                self.assertEqual(normalize(parse_regex(expression)["ast"]), expected)
        self.assertEqual(normalize(expected), expected)

    def test_simplifications_preserve_concat_order(self):
        for expression, expected in [
            ("∅+∅", "∅"),
            ("εabε", "ab"),
            ("bεa", "ba"),
            ("a∅b", "∅"),
            ("∅*", "ε"),
            ("ε*", "ε"),
            ("(a*)*", "a*"),
        ]:
            with self.subTest(expression=expression):
                self.assertEqual(
                    normalize(parse_regex(expression)["ast"]),
                    parse_regex(expected)["ast"],
                )
