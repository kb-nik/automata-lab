import json
import sys
from collections import deque

def build_transitions(automaton): #Преобразование переходов во внутренний формат
    transit_raw = automaton["transitions"]
    transit = dict()
    for i in transit_raw:
        key = (i["from"], i["symbol"])

        if key not in transit:
            transit[key] = set()

        transit[key].add(i["to"])
    return transit

def epsilon_closure(state, transit): #Вычисление ε-замыкания состояния
    visited = {state}
    queue = deque([state])
    while queue:
        st = queue.popleft()
        for next_st in transit.get((st, None),set()):
            if next_st not in visited:
                visited.add(next_st)
                queue.append(next_st)
    return visited

def remove_epsilon(automaton, transit): #Удаление ε-переходов
    closures = {}
    new_finals = set()
    states = automaton["states"]
    alp = automaton["alphabet"]
    finals = set(automaton["finals"])
    for st in states:
        closures[st] = epsilon_closure(st, transit)
    new_transit = {}
    for st in states:
        for a in alp:
           new_transit[(st,a)] = set()
           for p in closures[st]:
               for r in transit.get((p,a), set()):
                   new_transit[(st,a)].update(closures[r])
        if closures[st] & finals:
            new_finals.add(st)
    transitions_list = []
    for (st, a), targets in new_transit.items():
        for target in sorted(targets):
            transitions_list.append({"from": st, "symbol": a, "to": target})
    return{
        "kind": "nfa",
        "alphabet": alp,
        "states": states,
        "start": automaton["start"],
        "finals": sorted(new_finals),
        "transitions": transitions_list
    }
            
def determinize(automaton,transit): #Детерминизация методом подмножеств
    start = automaton["start"]
    final = set(automaton["finals"])
    alp = automaton["alphabet"]
    new_start = frozenset([start])
    new_transit = {}
    new_final = set()
    visited = {new_start}
    queue = deque([new_start])
    while queue:
        cur_st = queue.popleft()
        for a in alp:
            new_state = set()
            for st in cur_st:
                new_state.update(transit.get((st,a), set()))
            new_state = frozenset(new_state)
            if new_state not in visited:
                visited.add(new_state)
                queue.append(new_state)
            new_transit[(cur_st, a)] = new_state
    for st in visited:
        if st & final:
            new_final.add(st)
    names = {st: f"d{i}" for i,st in enumerate(visited)}
    transitions_list = []
    for (st, a), target in new_transit.items():
        transitions_list.append({
            "from": names[st],
            "symbol": a,
            "to": names[target]
        })
    return{
        "kind": "dfa",
        "alphabet": alp,
        "states": list(names.values()),
        "start": names[new_start],
        "finals": sorted(names[st] for st in new_final),
        "transitions": transitions_list
    }

def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        data = json.load(sys.stdin)

        if data["version"] != 1:
            raise ValueError("Unsupported version")

        automaton = data["enfa"]

        transit = build_transitions(automaton)
        nfa = remove_epsilon(automaton, transit)

        nfa_transit = build_transitions(nfa)
        dfa = determinize(nfa, nfa_transit)

        print(json.dumps({
            "nfa": nfa,
            "dfa": dfa
        }, indent=4))

    except (ValueError, KeyError, TypeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()