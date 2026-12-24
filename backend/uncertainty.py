"""Choose a plan when nobody is sure what will happen. Run python -m backend.uncertainty.

The story: Gate N might open 40 seconds late. A guard sends a report, but guards
are sometimes wrong.

  Step 1  Bayes' rule turns the report into an updated chance that the gate is late.
  Step 2  Each plan gets an expected time, averaged over "on time" and "late".
  Step 3  The AI picks the plan with the lowest expected time.
  Step 4  Many random trials check that the rule works on average.
"""
from functools import lru_cache
from random import Random
from statistics import mean

from .crowd_walk import SIZES, campus, graph, routes as nearest_routes
from .gate_plan import CAPACITY, find_options, make_students, plan_gates
from .smart_crowd import run_crowd, summary

GATE = 1            # Gate N, by its position in the campus file.
LATE_BY = 40        # Seconds. These three numbers are classroom examples.
PRIOR = 0.3         # Chance of a late gate before any report.
ACCURACY = 0.9      # How often a guard's report is correct.
PLANS = ("usual", "backup")
REPORTS = (None, "on_time", "late")


def update_belief(prior, accuracy, report):
    """Bayes' rule. Return the chance that the gate is late, given the report.

    P(late | report) = P(report | late) x P(late) / P(report)
    """
    for number in (prior, accuracy):
        if not 0 <= number <= 1:
            raise ValueError("A probability must be between 0 and 1.")
    if report not in REPORTS:
        raise ValueError("A report must be None, 'on_time' or 'late'.")
    if report is None:
        return prior
    if_late = accuracy if report == "late" else 1 - accuracy
    if_on_time = 1 - accuracy if report == "late" else accuracy
    total = if_late * prior + if_on_time * (1 - prior)
    if total == 0:
        raise ValueError("This report could never happen with these numbers.")
    return if_late * prior / total


def expected_time(chance_late, times):
    return (1 - chance_late) * times["on_time"] + chance_late * times["late"]


def choose_plan(chance_late, table):
    """Pick the lowest expected time. A tie keeps the usual plan."""
    return min(PLANS, key=lambda plan: expected_time(chance_late, table[plan]))


@lru_cache(maxsize=len(SIZES))
def simulate_plans(size):
    """Run three plans in both situations. The two AI plans come from the CSP.

    usual   assumes that Gate N opens on time
    backup  assumes that Gate N opens late
    nearest ignores the problem, like Milestone 3
    """
    if size not in SIZES:
        raise ValueError("Choose 25, 50 or 100 students.")
    students = make_students(size, len(campus["buildings"]))
    options = find_options(graph, campus)
    limits = {g: CAPACITY for g in range(len(campus["gates"]))}
    gates = {"nearest": [nearest_routes[s["building"]]["gate"] for s in students]}
    for name, opens in (("usual", {}), ("backup", {GATE: LATE_BY})):
        plan = plan_gates(students, options, limits, opens=opens)
        if plan["status"] != "ok":
            raise RuntimeError("The gate planner found no complete plan.")
        gates[name] = [a["gate"] for a in plan["assignments"]]

    runs = {}
    for name, chosen in gates.items():
        keys = sorted({(s["building"], g) for s, g in zip(students, chosen)})
        routes = [options[k] for k in keys]
        index = [keys.index((s["building"], g)) for s, g in zip(students, chosen)]
        runs[name] = {}
        for truth, opens in (("on_time", {}), ("late", {GATE: LATE_BY})):
            run = run_crowd(students, routes, index, opens)
            runs[name][truth] = {**run, "summary": summary(run)}
    return runs


def time_table(size):
    """Last arrival for every plan in every situation."""
    return {name: {truth: run["summary"]["last_arrival"] for truth, run in both.items()}
            for name, both in simulate_plans(size).items()}


def decide(table, prior=PRIOR, accuracy=ACCURACY, report=None):
    """The full decision, with everything needed to explain it."""
    chance = update_belief(prior, accuracy, report)
    return {"prior": prior, "accuracy": accuracy, "report": report, "chance_late": chance,
            "expected": {name: expected_time(chance, times) for name, times in table.items()},
            "choice": choose_plan(chance, table)}


def run_trials(table, prior=PRIOR, accuracy=ACCURACY, count=1000, seed=21):
    """Try the methods on the same random days, so the comparison is fair."""
    rng = Random(seed)
    results = {name: [] for name in ("nearest", "usual", "no_report", "with_report")}
    late_days = 0
    for _ in range(count):
        late = rng.random() < prior
        correct = rng.random() < accuracy
        late_days += late
        truth = "late" if late else "on_time"
        report = "late" if late == correct else "on_time"
        results["nearest"].append(table["nearest"][truth])
        results["usual"].append(table["usual"][truth])
        for name, seen in (("no_report", None), ("with_report", report)):
            plan = choose_plan(update_belief(prior, accuracy, seen), table)
            results[name].append(table[plan][truth])
    pairs = list(zip(results["usual"], results["with_report"]))
    return {"count": count, "seed": seed, "late_days": late_days,
            "average": {name: mean(times) for name, times in results.items()},
            "worst": {name: max(times) for name, times in results.items()},
            "report_vs_usual": {"better": sum(b < a for a, b in pairs),
                                "same": sum(b == a for a, b in pairs),
                                "worse": sum(b > a for a, b in pairs)}}


def demo():
    size = 100
    print(f"{size} students. Working out the plans, please wait...\n")
    table = time_table(size)
    print("Last arrival        Gate N on time   Gate N 40 s late")
    for name in ("nearest", *PLANS):
        print(f"   {name:<10} {table[name]['on_time']:>14.1f} s {table[name]['late']:>14.1f} s")

    print(f"\nBefore any report, the chance of a late gate is {PRIOR:.0%}."
          f" Guards are right {ACCURACY:.0%} of the time.\n")
    print("Guard says     Chance late    Usual plan   Backup plan   AI chooses")
    for report, words in ((None, "nothing"), ("on_time", "on time"), ("late", "late")):
        d = decide(table, report=report)
        print(f"{words:<14} {d['chance_late']:>8.1%} {d['expected']['usual']:>13.1f} s"
              f" {d['expected']['backup']:>11.1f} s   {d['choice']}")

    trials = run_trials(table)
    print(f"\n{trials['count']} random days, {trials['late_days']} with a late gate")
    for name, words in (("nearest", "Nearest gate"), ("usual", "AI, ignores the risk"),
                        ("no_report", "AI, knows the risk"),
                        ("with_report", "AI, also uses the report")):
        print(f"   {words:<26} average {trials['average'][name]:.1f} s"
              f"   worst {trials['worst'][name]:.1f} s")
    r = trials["report_vs_usual"]
    print(f"   Using the risk and report was better on {r['better']} days,"
          f" the same on {r['same']} and worse on {r['worse']}.")


if __name__ == "__main__":
    demo()
