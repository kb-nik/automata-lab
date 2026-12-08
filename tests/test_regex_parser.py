import unittest

from common.regex_parser import RegexSyntaxError, parse_regex


class RegexParserTests(unittest.TestCase):
    def test_operator_precedence(self):
        self.assertEqual(
            parse_regex("a+bc*"),
            {
                "version": 1,
                "alphabet": ["a", "b", "c"],
                "ast": {
                    "op": "union",
                    "left": {"op": "literal", "value": "a"},
                    "right": {
                        "op": "concat",
                        "left": {"op": "literal", "value": "b"},
                        "right": {
                            "op": "star",
                            "expr": {"op": "literal", "value": "c"},
                        },
                    },
                },
            },
        )

    def test_grouping_and_demo_alphabet(self):
        payload = parse_regex(" (0 + 1)* 0a (ba)* ")
        self.assertEqual(payload["alphabet"], ["0", "1", "a", "b"])
        ast = payload["ast"]
        self.assertEqual(ast["op"], "concat")
        self.assertEqual(ast["right"]["expr"]["op"], "concat")
        self.assertEqual(ast["left"]["left"]["left"]["expr"]["op"], "union")

    def test_special_atoms_and_alphabet_before_simplification(self):
        payload = parse_regex("∅Z + ε")
        self.assertEqual(payload["alphabet"], ["Z"])
        self.assertEqual(payload["ast"]["left"]["left"], {"op": "empty"})
        self.assertEqual(payload["ast"]["right"], {"op": "epsilon"})

    def test_reports_positions_in_original_input(self):
        for expression, position in [
            ("", 1), ("  ", 3), ("a+", 3), ("(a", 3), ("*a", 1),
            ("()", 2), ("a )", 3), ("a  ?", 4), ("а", 1),
        ]:
            with self.subTest(expression=expression):
                with self.assertRaises(RegexSyntaxError) as error:
                    parse_regex(expression)
                self.assertEqual(error.exception.position, position)
