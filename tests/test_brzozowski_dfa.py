import json
import subprocess
import sys
import unittest

from common.regex_parser import parse_regex
from modules.brzozowski.main import build_dfa


class BrzozowskiDfaTests(unittest.TestCase):
    def test_examples(self):
        for expression, accepted, rejected in [
            ("a", ["a"], ["", "aa"]),
            ("a*", ["", "a", "aaa"], []),
            ("ε", [""], []),
            ("∅", [], [""]),
            ("∅a", [], ["", "a"]),
            ("(ε+a)b", ["b", "ab"], ["", "a", "bb"]),
            ("(0+1)*0a(ba)*", ["0a", "110a", "0aba", "10ababa"], ["", "1a", "0ab"]),
        ]:
            with self.subTest(expression=expression):
                payload = parse_regex(expression)
                dfa = build_dfa(payload["ast"], payload["alphabet"])
                transitions = {
                    (edge["from"], edge["symbol"]): edge["to"]
                    for edge in dfa["transitions"]
                }
                expected_pairs = {
                    (state, symbol) for state in dfa["states"] for symbol in dfa["alphabet"]
                }
                self.assertEqual(set(transitions), expected_pairs)
                self.assertEqual(len(dfa["transitions"]), len(expected_pairs))
                self.assertLessEqual(set(transitions.values()), set(dfa["states"]))

                for word in accepted + rejected:
                    state = dfa["start"]
                    for symbol in word:
                        state = transitions[state, symbol]
                    self.assertEqual(state in dfa["finals"], word in accepted, word)

    def test_cli_returns_dfa(self):
        result = self.run_cli(json.dumps(parse_regex("a*")))
        self.assertEqual(result.returncode, 0, result.stderr)
        dfa = json.loads(result.stdout)["dfa"]
        self.assertEqual(dfa["states"], [dfa["start"]])
        self.assertEqual(dfa["finals"], [dfa["start"]])

    def test_cli_error_uses_stderr(self):
        result = self.run_cli('{"version": 2}')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr)

    def run_cli(self, input_json):
        return subprocess.run(
            [sys.executable, "-B", "-m", "modules.brzozowski.main"],
            input=input_json,
            capture_output=True,
            encoding="utf-8",
            timeout=5,
        )
