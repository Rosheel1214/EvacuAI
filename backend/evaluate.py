"""Compare three methods on many different crowds. Run python -m backend.evaluate.

  fixed    Shortest path only. A student never changes their route.
  nearest  Nearest gate. A student whose route is not safe gets a new nearest gate.
  ai       A*, gate limits and planning again for everyone after each emergency.

A crowd is a random mix of buildings and walking speeds, made from a seed. All three
methods always get the same crowd, the same scenario and the same walking rules.

  python -m backend.evaluate                                   the full comparison
  python -m backend.evaluate --check                           repeat a part and compare
  python -m backend.evaluate --size 50 --crowds 5 --seed 900   try new crowds
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import os
import platform
from random import Random
from statistics import mean, median
from time import perf_counter

from .astar import astar
from .crowd_walk import HZ, SIZES, SPEEDS, campus, graph, routes as nearest_routes
from .emergency import GATES, run_emergency
from .gate_plan import CAPACITY, SPACING, find_options, plan_gates
from .scenarios import load_scenarios
from .umt_map import ROOT
from .uncertainty import run_trials, time_table

METHODS = ("fixed", "nearest", "ai")
NAMES = {"fixed": "Shortest path only", "nearest": "Nearest gate", "ai": "AI plan"}
CROWDS = 20
FIRST_SEED = 100
FOLDER = ROOT / "results" / "evaluation"
OPTIONS = find_options(graph, campus)


def make_crowd(size, seed):
    """A random crowd that is always the same for the same size and seed."""
    rng = Random(f"{size}-{seed}")
    queue = Counter()
    crowd = []
    for i in range(size):
        building = rng.randrange(len(campus["buildings"]))
        crowd.append({"id": f"S{i+1:03d}", "building": building, "speed": rng.choice(SPEEDS),
                      "door_wait": queue[building] * SPACING})
        queue[building] += 1
    return crowd


def first_plan(crowd, method):
    """The points each student starts with, before anything goes wrong."""
    if method != "ai":
        return [nearest_routes[s["building"]]["points"] for s in crowd]
    plan = plan_gates(crowd, OPTIONS, {g: CAPACITY for g in range(len(GATES))})
    if plan["status"] != "ok":
        raise RuntimeError("The gate planner found no complete plan.")
    return [OPTIONS[s["building"], a["gate"]]["points"]
            for s, a in zip(crowd, plan["assignments"])]


def measure(run):
    """The three things the project brief asks for, and a few more."""
    students = run["students"]
    out = [s["end"] / HZ for s in students if s["state"] == "evacuated"]
    waiting = 0            # Student-seconds spent held up, inside or on a path
    held = Counter()       # {(tick, gate): students held up on the way to that gate}
    for s in students:
        legs = [(leg["tick"], leg["gate"]) for leg in s["legs"]]
        lost = s["stranded"][0][0] if s["stranded"] else None
        waiting += s["start"] if s["start"] is not None else 0
        for step, (a, b) in enumerate(zip(s["positions"], s["positions"][1:])):
            tick = s["start"] + step
            if lost is not None and tick >= lost:
                break
            if a == b:
                waiting += 1
                gate = [g for t, g in legs if t <= tick][-1]
                held[tick, gate] += 1
    return {"evacuated": len(out),
            "stranded": sum(s["state"] == "stranded" for s in students),
            "last_out": round(max(out), 1) if out else None,
            "average_out": round(mean(out), 2) if out else None,
            "waiting": round(waiting / HZ, 1),
            "longest_queue": max(held.values(), default=0),
            "needed_route": sum(e["needed"] for e in run["log"]),
            "found_route": sum(e["found"] for e in run["log"])}


def run_crowd_everywhere(job):
    """Every method and every scenario for one crowd. Return one row for each run."""
    size, seed = job
    crowd = make_crowd(size, seed)
    rows = []
    for method in METHODS:
        clock = perf_counter()
        points = first_plan(crowd, method)
        planning = perf_counter() - clock
        for key, scenario in load_scenarios().items():
            run = run_emergency(crowd, points, scenario["events"], method)
            rows.append({"size": size, "seed": seed, "scenario": key, "method": method,
                         **measure(run), "first_plan_ms": round(planning * 1000, 1)})
    return rows


def evaluate(sizes=SIZES, crowds=CROWDS, first_seed=FIRST_SEED, workers=1, tell=print):
    """Run every crowd. More workers finish sooner, and never change the results."""
    jobs = [(size, seed) for size in sizes for seed in range(first_seed, first_seed + crowds)]
    rows, started = [], perf_counter()

    def collect(results):
        for number, found in enumerate(results, 1):
            rows.extend(found)
            if number % 10 == 0 or number == len(jobs):
                tell(f"{number} of {len(jobs)} crowds finished, {perf_counter() - started:.0f} s")

    if workers == 1:
        collect(map(run_crowd_everywhere, jobs))
    else:
        with ProcessPoolExecutor(workers) as pool:
            collect(pool.map(run_crowd_everywhere, jobs))
    return rows


def pairs(rows):
    """Put the three runs of the same crowd and scenario next to each other."""
    together = {}
    for row in rows:
        together.setdefault((row["size"], row["scenario"], row["seed"]), {})[row["method"]] = row
    return together


def summarise(rows):
    """Averages for each size and scenario, and how often the AI was faster."""
    together = pairs(rows)
    groups = []
    for size in sorted({row["size"] for row in rows}):
        for key, scenario in load_scenarios().items():
            same = [v for k, v in together.items() if k[:2] == (size, key)]
            if not same:
                continue
            saved = [round(v["nearest"]["last_out"] - v["ai"]["last_out"], 1) for v in same]
            group = {"size": size, "scenario": key, "name": scenario["name"], "crowds": len(same),
                     "saved_average": round(mean(saved), 1), "saved_least": min(saved),
                     "saved_most": max(saved), "faster": sum(s > 0 for s in saved),
                     "equal": sum(s == 0 for s in saved), "slower": sum(s < 0 for s in saved),
                     "methods": {}}
            for method in METHODS:
                runs = [v[method] for v in same]
                needed = sum(r["needed_route"] for r in runs)
                group["methods"][method] = {
                    "last_out": round(mean(r["last_out"] for r in runs), 1),
                    "stranded": round(mean(r["stranded"] for r in runs), 1),
                    "wait_each": round(mean(r["waiting"] for r in runs) / size, 2),
                    "longest_queue": round(mean(r["longest_queue"] for r in runs), 1),
                    "needed_route": needed,
                    "found_route": sum(r["found_route"] for r in runs)}
            groups.append(group)
    return groups


def topic_evidence():
    """One separate check for A* and one for Bayes' rule."""
    with_h = without_h = 0
    for building in campus["buildings"]:
        for gate in campus["gates"]:
            with_h += astar(graph, building["door"], gate["point"], 30)["explored"]
            without_h += astar(graph, building["door"], gate["point"], 30,
                               heuristic=lambda *_: 0)["explored"]
    trials = run_trials(time_table(100))
    return {"astar_explored": with_h, "no_heuristic_explored": without_h,
            "routes": len(campus["buildings"]) * len(campus["gates"]),
            "bayes_days": trials["count"], "bayes_average": trials["average"],
            "bayes_worst": trials["worst"]}


def save(rows, folder=FOLDER):
    from .charts import draw_all
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "raw.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    planning = {size: median(r["first_plan_ms"] for r in rows
                             if r["size"] == size and r["method"] == "ai")
                for size in sorted({r["size"] for r in rows})}
    more = sum(v["ai"]["stranded"] > v["nearest"]["stranded"] for v in pairs(rows).values())
    fewer = sum(v["ai"]["stranded"] < v["nearest"]["stranded"] for v in pairs(rows).values())
    summary = {"crowds": len({r["seed"] for r in rows}), "first_seed": min(r["seed"] for r in rows),
               "runs": len(rows), "groups": summarise(rows), "topics": topic_evidence(),
               "ai_left_more_behind": more, "ai_left_fewer_behind": fewer,
               "ai_first_plan_ms": planning,
               "computer": f"Python {platform.python_version()} on {platform.system()}"}
    (folder / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8",
                                         newline="\n")
    draw_all(summary, folder)
    return summary


def load_rows(folder=FOLDER):
    """Read raw.csv with the same types as before it was saved."""
    def value(key, text):
        if key in ("scenario", "method"):
            return text
        if text == "":
            return None
        return float(text) if "." in text else int(text)
    with (folder / "raw.csv").open(newline="", encoding="utf-8") as file:
        return [{k: value(k, v) for k, v in row.items()} for row in csv.DictReader(file)]


def differences(new, saved):
    """Rows that are not the same as the saved ones. Computer time is left out."""
    def key(row):
        return row["size"], row["seed"], row["scenario"], row["method"]
    def facts(row):
        return {k: v for k, v in row.items() if k != "first_plan_ms"}
    old = {key(row): facts(row) for row in saved}
    return [key(row) for row in new if old.get(key(row)) != facts(row)]


def show(groups):
    print(f"\n{'Students':<10}{'Scenario':<24}{'Last student out (s)':>22}{'AI saves':>10}"
          f"{'AI faster / equal / slower':>29}")
    print(f"{'':<34}{'Nearest':>12}{'AI':>10}")
    for g in groups:
        near, ai = g["methods"]["nearest"], g["methods"]["ai"]
        print(f"{g['size']:<10}{g['name']:<24}{near['last_out']:>12.1f}{ai['last_out']:>10.1f}"
              f"{g['saved_average']:>8.1f} s{g['faster']:>13} / {g['equal']} / {g['slower']}")
    print("\nStudents left behind on average (shortest path only / nearest gate / AI)")
    for g in groups:
        if g["methods"]["fixed"]["stranded"]:
            print(f"{g['size']:<10}{g['name']:<24}" + " / ".join(
                f"{g['methods'][m]['stranded']:.1f}" for m in METHODS))


def main():
    parser = argparse.ArgumentParser(description="Compare the three methods.")
    parser.add_argument("--size", type=int, choices=SIZES, help="try only this group size")
    parser.add_argument("--crowds", type=int, default=3, help="how many crowds to try")
    parser.add_argument("--seed", type=int, default=900, help="the first crowd number")
    parser.add_argument("--check", action="store_true", help="repeat a part of the saved results")
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    options = parser.parse_args()
    if options.crowds < 1 or options.workers < 1:
        parser.error("Use at least 1 crowd and 1 worker.")

    if options.check:
        print("Repeating 10 crowds of 25 and 50 students, please wait...")
        saved = load_rows()
        new = evaluate((25, 50), 10, FIRST_SEED, options.workers)
        wrong = differences(new, saved)
        if wrong:
            raise SystemExit(f"{len(wrong)} of {len(new)} runs are different. First: {wrong[0]}")
        print(f"All {len(new)} runs are exactly the same as the saved results.")
    elif options.size:
        rows = evaluate((options.size,), options.crowds, options.seed, options.workers)
        show(summarise(rows))
        print("\nThis was only a trial. The saved results have not been changed.")
    else:
        print(f"Running {CROWDS} crowds of each size. This can take 10 to 20 minutes.")
        rows = evaluate(workers=options.workers)
        show(save(rows)["groups"])
        print(f"\nSaved in {FOLDER}")


if __name__ == "__main__":
    main()
