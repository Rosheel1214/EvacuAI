"""Load and check the emergency scenarios. Run python -m backend.scenarios.

Each file in the scenarios folder is one scenario. To make a new one, copy a file,
change its id, name and events, and run this again. Mistakes are reported in words.
"""
from functools import lru_cache
import json
from math import isfinite
import sys

from .crowd_walk import SIZES, campus, graph
from .emergency import GATE_IDS, LIMIT, run_emergency, summary
from .gate_plan import make_students
from .smart_crowd import compare
from .umt_map import ROOT

FOLDER = ROOT / "scenarios"
ACTIONS = ("close_gates", "open_gates", "block_paths", "fires")


def check(scenario):
    """Raise ValueError with a clear message if a scenario has a mistake."""
    def wrong(message):
        raise ValueError(f"Scenario {scenario.get('id', '?')}: {message}")

    def number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)

    for key in ("id", "name", "description", "events"):
        if key not in scenario:
            wrong(f"'{key}' is missing.")
    for event in scenario["events"]:
        name = event.get("name")
        if not name:
            wrong("every event needs a name.")
        if not number(event.get("time")) or not 0 <= event["time"] < LIMIT:
            wrong(f"'{name}' needs a time from 0 to {LIMIT} seconds.")
        extra = set(event) - {"name", "time", *ACTIONS}
        if extra:
            wrong(f"'{name}' has something unknown: {', '.join(sorted(extra))}.")
        if not any(event.get(action) for action in ACTIONS):
            wrong(f"'{name}' does not do anything.")
        for gate in event.get("close_gates", []) + event.get("open_gates", []):
            if gate not in GATE_IDS:
                wrong(f"there is no gate called '{gate}'. Use {', '.join(GATE_IDS)}.")
        for path in event.get("block_paths", []):
            if len(path) != 2 or not graph.has_edge(*map(tuple, path)):
                wrong(f"there is no path between {path}.")
        for fire in event.get("fires", []):
            center = fire.get("center", [])
            if (len(center) != 2 or not all(map(number, center))
                    or not number(fire.get("radius")) or fire["radius"] <= 0):
                wrong(f"the fire in '{name}' needs a center and a radius above 0.")
    return scenario


@lru_cache(maxsize=1)
def load_scenarios():
    found = {}
    for file in sorted(FOLDER.glob("*.json")):
        scenario = check(json.loads(file.read_text(encoding="utf-8")))
        if scenario["id"] in found:
            raise ValueError(f"Two scenarios have the id {scenario['id']}.")
        found[scenario["id"]] = scenario
    return found


@lru_cache(maxsize=32)
def play(size, scenario_id):
    """Run both methods on one scenario, with the same students and the same events."""
    if size not in SIZES:
        raise ValueError("Choose 25, 50 or 100 students.")
    scenario = load_scenarios()[scenario_id]
    people = make_students(size, len(campus["buildings"]))
    before = compare(size)  # Both methods start with their Milestone 4 routes.
    result = {"scenario": scenario}
    for name, policy in (("basic", "nearest"), ("smart", "ai")):
        old = before[name]
        first = [old["routes"][s["route"]]["points"] for s in old["students"]]
        run = run_emergency(people, first, scenario["events"], policy)
        result[name] = {**run, "summary": summary(run)}
    return result


def main(size="100"):
    size = int(size)
    print(f"{size} students. Playing {len(load_scenarios())} scenarios, please wait...\n")
    print(f"{'Scenario':<24}{'Method':<10}{'Got out':>8}{'Stranded':>10}{'Last out':>10}"
          f"{'New routes':>12}")
    for key, scenario in load_scenarios().items():
        for name, words in (("basic", "Nearest"), ("smart", "AI")):
            s = play(size, key)[name]["summary"]
            title = scenario["name"] if name == "basic" else ""
            routes = f"{s['found_route']} of {s['needed_route']}" if s["needed_route"] else "-"
            print(f"{title:<24}{words:<10}{s['evacuated']:>8}{s['stranded']:>10}"
                  f"{s['last_out']:>8.1f} s{routes:>12}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
