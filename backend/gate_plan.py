"""Share students between gates without breaking any gate's limit.

Run python -m backend.gate_plan. This is a constraint satisfaction problem (CSP),
solved with Google OR-Tools CP-SAT.

  Variable     one per student
  Domain       every (gate, time slot) that student can reach in time
  Constraints  1. each student gets exactly one gate and one slot
               2. a gate never takes more students in a slot than its limit
               3. groups walking to different gates never cross or share a path
  Goal         clear the campus in the fewest slots, then keep the total time low
"""
from collections import Counter
from math import ceil

from ortools.sat.python import cp_model

from .astar import astar, expected_delays
from .crowd_walk import GAP, SPEEDS
from .umt_map import build_graph, load_campus

# Students keep 30 units apart. Behind the slowest walker (25 units/s) that means
# one student every 1.2 seconds, so a gate can take 5 students in 6 seconds.
SPACING = GAP / min(SPEEDS)
SLOT = 6
CAPACITY = int(SLOT / SPACING)


def make_students(size, building_count):
    """The same starting buildings and speeds as the Milestone 3 crowd."""
    return [{"id": f"S{i+1:03d}", "building": i % building_count,
             "speed": SPEEDS[(i + i // building_count) % len(SPEEDS)],
             "door_wait": (i // building_count) * SPACING}
            for i in range(size)]


def find_options(graph, campus, closed_gates=(), delays=()):
    """Use A* to find one route from every building to every open gate."""
    unknown = set(closed_gates) - {gate["id"] for gate in campus["gates"]}
    if unknown:
        raise ValueError(f"Unknown gate: {sorted(unknown)}")
    extra = expected_delays(graph, delays)
    options = {}
    for b, building in enumerate(campus["buildings"]):
        for g, gate in enumerate(campus["gates"]):
            if gate["id"] in closed_gates:
                continue
            path = astar(graph, building["door"], gate["point"], sum(SPEEDS)/len(SPEEDS), extra)
            if path is not None:
                delay = sum(extra.get(frozenset(step), 0)
                            for step in zip(path["points"], path["points"][1:]))
                options[b, g] = {"points": path["points"], "distance": path["distance"],
                                 "gate": g, "building": b, "name": building["name"],
                                 "delay": delay}
    return options


def shared_start(a, b):
    """How many points two routes have in common before they split."""
    count = 0
    for p, q in zip(a["points"], b["points"]):
        if p != q:
            break
        count += 1
    return count


def compatible(a, b):
    """Can people use both routes without walking through each other?"""
    common = len(set(a["points"]) & set(b["points"]))
    if a["gate"] == b["gate"]:
        # Routes to one gate may join, then must stay together to the end.
        together = shared_start({"points": a["points"][::-1]}, {"points": b["points"][::-1]})
        return common == together
    # Routes from one door may split, then must stay apart.
    return common == shared_start(a, b)


def first_slot(student, option, opens=None):
    """The first time slot in which this student could be at the gate."""
    arrival = student["door_wait"] + option["distance"] / student["speed"] + option["delay"]
    return int(max(arrival, (opens or {}).get(option["gate"], 0)) // SLOT)


def plan_gates(students, options, capacity, seed=21, opens=None, may_cross=False):
    """Return a gate and slot for every student. capacity holds one limit per gate.

    seed only changes the order the solver searches in. The gates stay the same.
    opens can hold {gate index: seconds} for a gate that opens late.
    may_cross=True drops constraint 3. The Milestone 5 engine lets groups cross safely.
    """
    if any(limit < 0 for limit in capacity.values()):
        raise ValueError("A gate limit cannot be negative.")
    usable = {key: o for key, o in options.items() if capacity.get(key[1], 0) > 0}
    stranded = [i for i, s in enumerate(students)
                if not any(b == s["building"] for b, _ in usable)]
    planned = [i for i in range(len(students)) if i not in stranded]
    result = {"assignments": [None] * len(students), "stranded": stranded, "slots": 0}
    if not planned:
        return {**result, "status": "no_route" if stranded else "ok"}

    # The first slot in which each student could possibly be at each gate.
    earliest = {}
    for i in planned:
        s = students[i]
        for (b, g), o in usable.items():
            if b == s["building"]:
                earliest[i, g] = first_slot(s, o, opens)
    horizon = max(earliest.values()) + ceil(len(planned) / min(
        capacity[g] for _, g in usable)) + 1

    model = cp_model.CpModel()
    choice = {(i, g, t): model.new_bool_var(f"{students[i]['id']}_gate{g}_slot{t}")
              for (i, g), first in earliest.items() for t in range(first, horizon)}

    by_student, by_slot, by_route = {}, {}, {}
    for (i, g, t), var in choice.items():
        by_student.setdefault(i, []).append(var)
        by_slot.setdefault((g, t), []).append(var)
        by_route.setdefault((students[i]["building"], g), []).append(var)

    # Constraint 1. One gate and one slot each.
    for variables in by_student.values():
        model.add_exactly_one(variables)
    # Constraint 2. The gate limit in every slot.
    for (g, _), variables in by_slot.items():
        model.add(sum(variables) <= capacity[g])
    # Constraint 3. No crossing between groups heading for different gates.
    used = {}
    for key, variables in by_route.items():
        used[key] = model.new_bool_var(f"used_{key}")
        model.add_max_equality(used[key], variables)
    keys = sorted(used)
    for n, a in enumerate(keys):
        for b in keys[n+1:]:
            if not may_cross and not compatible(usable[a], usable[b]):
                model.add_at_most_one(used[a], used[b])

    last = model.new_int_var(0, horizon, "last_slot")
    for (_, _, t), var in choice.items():
        model.add(last >= t).only_enforce_if(var)

    solver = cp_model.CpSolver()
    # This limit counts work done, not clock time, so a slow laptop is treated the same.
    solver.parameters.max_deterministic_time = 60
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = seed

    # First find the fewest slots. Then keep that, and shorten waiting and walking.
    model.minimize(last)
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {**result, "status": "not_solved"}
    proved = status == cp_model.OPTIMAL
    model.add(last <= solver.value(last))
    for var in choice.values():
        model.add_hint(var, solver.value(var))
    # Several plans can be equally good. The tie rule prefers to keep students at their
    # nearest gate, then to move lower student numbers. TIE keeps it less important
    # than time, so it can only decide between plans that are otherwise equal.
    nearest = {}
    for (b, g), o in sorted(usable.items()):
        if b not in nearest or o["distance"] < usable[b, nearest[b]]["distance"]:
            nearest[b] = g
    tie = {(i, g): 0 if g == nearest[students[i]["building"]] else (i+1)**2 * (g+1)
           for i, g in earliest}
    TIE = 1 + sum(max(v for (n, _), v in tie.items() if n == i) for i in planned)
    model.minimize(sum(
        var * (TIE * round(10 * (t * SLOT + usable[students[i]["building"], g]["distance"]
                                 / students[i]["speed"])) + tie[i, g])
        for (i, g, t), var in choice.items()))
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {**result, "status": "not_solved"}

    for (i, g, t), var in choice.items():
        if solver.value(var):
            result["assignments"][i] = {"gate": g, "slot": t}
    result["slots"] = solver.value(last) + 1
    result["status"] = "ok" if not stranded else "some_stranded"
    result["proved_best"] = proved and status == cp_model.OPTIMAL
    return result


def demo():
    campus = load_campus()
    graph = build_graph(campus)
    gates = campus["gates"]
    options = find_options(graph, campus)
    students = make_students(100, len(campus["buildings"]))
    print(f"100 students. Each gate takes at most {CAPACITY} students every {SLOT} seconds.\n")

    nearest = Counter()
    for s in students:
        nearest[min((o["distance"], g) for (b, g), o in options.items()
                    if b == s["building"])[1]] += 1
    plan = plan_gates(students, options, {g: CAPACITY for g in range(len(gates))})
    shared = Counter(a["gate"] for a in plan["assignments"])
    print("Gate      Nearest gate   AI plan")
    for g, gate in enumerate(gates):
        print(f"{gate['name']:<8} {nearest[g]:>8} {shared[g]:>12}")

    print("\nBuildings where the AI plan changed the gate")
    for b, building in enumerate(campus["buildings"]):
        home = min((o["distance"], g) for (n, g), o in options.items() if n == b)[1]
        moved = Counter(a["gate"] for s, a in zip(students, plan["assignments"])
                        if s["building"] == b and a["gate"] != home)
        for g, count in sorted(moved.items()):
            print(f"   {building['name']:<14} {count:>2} students  "
                  f"{gates[home]['name']} -> {gates[g]['name']}")
    fullest = max(Counter((a["gate"], a["slot"]) for a in plan["assignments"]).values())
    print(f"\nFullest slot: {fullest} of {CAPACITY}. Planned slots: {plan['slots']}."
          f" Best possible plan proved: {plan['proved_best']}")


if __name__ == "__main__":
    demo()
