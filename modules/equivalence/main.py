import json
import sys
from collections import deque

def build_transitions(automaton): 
    transit_raw = automaton["transitions"]
    transit = {}
    for i in transit_raw:
        key = (i["from"], i["symbol"])
        transit[key] = i["to"]
    return transit

def restore_word(parent, current):
    word = []
    while parent[current]:
        word.append(parent[current][1])
        current = parent[current][0]
    return "".join(reversed(word))

def check_equivalence(left, right):
    left_transit = build_transitions(left)
    right_transit = build_transitions(right)
    left_finals = set(left["finals"])
    right_finals = set(right["finals"])
    if set(left["alphabet"]) != set(right["alphabet"]):
        raise ValueError("Alphabets must be equal")
    alp = left["alphabet"]
    start = (left["start"], right["start"])
    visited = {start}
    queue = deque([start])
    parent = {start: None}
    while queue:
        cur_l, cur_r = queue.popleft()
        if (cur_l in left_finals) ^ (cur_r in right_finals):
            return restore_word(parent, (cur_l, cur_r))
        for a in alp:
            new_l = left_transit[(cur_l, a)]
            new_r = right_transit[(cur_r, a)]
            if (new_l, new_r) not in visited:
                queue.append((new_l, new_r))
                visited.add((new_l, new_r))
                parent[(new_l, new_r)] = ((cur_l, cur_r), a)
    return None

def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        data = json.load(sys.stdin)
        if data["version"] != 1:
            raise ValueError("Unsupported version")
        counterexample = check_equivalence(
            data["left"], data["right"]
        )
        result = {
            "equivalent": counterexample is None,
            "counterexample": counterexample
        }

        print(json.dumps(result, indent=4))

    except (ValueError, KeyError, TypeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
