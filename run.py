"""Запустить оба способа построения ДКА и сравнить результат."""

import json
from pathlib import Path
import subprocess
import sys

from common.regex_parser import parse_regex


ROOT = Path(__file__).resolve().parent


def read_commands() -> dict:
    path = ROOT / "commands.json"
    if not path.exists():
        path = ROOT / "commands.example.json"
    with path.open(encoding="utf-8-sig") as file:
        commands = json.load(file)
    if not isinstance(commands, dict):
        raise ValueError(f"{path.name}: ожидался объект с командами")
    return commands


def run_module(commands: dict, name: str, payload: dict, *fields: str) -> dict:
    command = commands.get(name)
    if not isinstance(command, list) or not command or not all(
        isinstance(arg, str) and arg for arg in command
    ):
        raise ValueError(f"{name}: укажите команду запуска в commands.json")
    if command[0] == "{python}":
        command = [sys.executable, *command[1:]]

    try:
        result = subprocess.run(
            command,
            input=json.dumps(payload),
            capture_output=True,
            encoding="utf-8",
            cwd=ROOT,
            timeout=10,
        )
    except FileNotFoundError as error:
        raise ValueError(
            f"{name}: команда {command[0]!r} не найдена. Проверьте путь в commands.json"
        ) from error
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{name}: превышено время ожидания (10 секунд)") from error
    except (OSError, UnicodeError) as error:
        raise ValueError(f"{name}: {error}") from error

    if result.returncode:
        message = result.stderr.strip() or f"код выхода {result.returncode}"
        raise ValueError(f"{name}: {message}")
    try:
        output = json.loads(result.stdout)
    except ValueError as error:
        raise ValueError(f"{name}: ответ модуля должен быть JSON") from error
    if not isinstance(output, dict) or any(field not in output for field in fields):
        raise ValueError(f"{name}: в ответе ожидаются поля {', '.join(fields)}")
    return output


def run_pipeline(regex: str, commands: dict) -> dict:
    parsed = parse_regex(regex)
    enfa = run_module(commands, "thompson", parsed, "enfa")["enfa"]
    subset = run_module(
        commands, "determinization", {"version": 1, "enfa": enfa}, "nfa", "dfa"
    )
    derivative = run_module(commands, "brzozowski", parsed, "dfa")["dfa"]
    comparison = run_module(
        commands,
        "equivalence",
        {"version": 1, "left": subset["dfa"], "right": derivative},
        "equivalent",
        "counterexample",
    )
    return {
        "version": 1,
        "regex": regex,
        "enfa": enfa,
        "nfa": subset["nfa"],
        "dfa_subset": subset["dfa"],
        "dfa_derivative": derivative,
        "equivalent": comparison["equivalent"],
        "counterexample": comparison["counterexample"],
    }


def main() -> int:
    try:
        request = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not isinstance(request, dict):
            raise ValueError("На входе ожидается JSON-объект")
        version = request.get("version")
        if type(version) is not int or version != 1:
            raise ValueError("Поддерживается только версия 1")
        regex = request.get("regex")
        if not isinstance(regex, str):
            raise ValueError("Поле regex должно содержать строку")
        result = run_pipeline(regex, read_commands())
    except (OSError, ValueError, RecursionError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
