"""Explain why the AI plan gave a student their gate.

Run python -m backend.explain S008 100 for student S008 in the 100-student plan.

The plan is made for everyone together. To explain one student, we keep everyone
else where they are and check what would happen if only this student changed gate.
"""
from collections import Counter
import sys

from .gate_plan import (CAPACITY, SLOT, compatible, find_options, first_slot,
                        make_students, plan_gates)


def slot_text(slot):
    return f"{slot * SLOT}-{(slot + 1) * SLOT} s"


def explain_plan(students, options, plan, capacity, campus):
    """Return one explanation per student, checked against the finished plan."""
    names = [gate["name"] for gate in campus["gates"]]
    taken = Counter((a["gate"], a["slot"]) for a in plan["assignments"] if a)
    groups = Counter((s["building"], a["gate"])
                     for s, a in zip(students, plan["assignments"]) if a)
    result = []
    for student, chosen in zip(students, plan["assignments"]):
        if chosen is None:
            result.append({"id": student["id"], "gate": None, "slot": None, "options": [],
                           "reason": "No open gate can be reached."})
            continue
        building = student["building"]
        mine = {g: o for (b, g), o in options.items() if b == building}
        nearest = min(sorted(mine), key=lambda g: mine[g]["distance"])
        here = mine[chosen["gate"]]
        # Everyone else's groups, without this student.
        others = [key for key, count in groups.items()
                  if key != (building, chosen["gate"]) or count > 1]

        rows = []
        for g, name in enumerate(names):
            row = {"gate": g, "name": name, "distance": None, "slot": None}
            rows.append(row)
            if g not in mine:
                row.update(result="closed", note="Closed or not reachable")
                continue
            option = mine[g]
            row["distance"] = option["distance"]
            if g == chosen["gate"]:
                row.update(result="chosen", slot=chosen["slot"], note="Chosen")
                continue
            crossing = next((key for key in others if not compatible(options[key], option)), None)
            if crossing is not None:
                who = campus["buildings"][crossing[0]]["name"]
                row.update(result="crosses", note=f"Would cross {who} students")
                continue
            if capacity.get(g, 0) == 0:
                row.update(result="full", note="No places at this gate")
                continue
            slot = first_slot(student, option)
            while taken[g, slot] >= capacity[g]:
                slot += 1
            row["slot"] = slot
            extra = option["distance"] - here["distance"]
            if slot > chosen["slot"]:
                row.update(result="later", note=f"Next free place {slot_text(slot)}")
            elif extra > 0:
                row.update(result="farther", note=f"{extra:g} units farther")
            else:
                row.update(result="equal", note="Equally good")

        slot = slot_text(chosen["slot"])
        if chosen["gate"] == nearest:
            reason = f"{names[nearest]} is the nearest gate and has a place at {slot}."
        else:
            more = here["distance"] - mine[nearest]["distance"]
            why = rows[nearest]
            problem = {"later": f"has no free place until {slot_text(why['slot'] or 0)}",
                       "crosses": "would mean crossing another group",
                       "full": "has no places"}.get(why["result"], "is no better for the group")
            reason = (f"The nearest gate, {names[nearest]}, {problem}. {names[chosen['gate']]}"
                      f" is {more:g} units farther but has a place at {slot}.")
        result.append({"id": student["id"], "gate": chosen["gate"], "slot": chosen["slot"],
                       "moved": chosen["gate"] != nearest, "reason": reason, "options": rows})
    return result


def main(student_id="S008", size="100"):
    from .umt_map import build_graph, load_campus
    campus = load_campus()
    students = make_students(int(size), len(campus["buildings"]))
    number = next((i for i, s in enumerate(students) if s["id"] == student_id.upper()), None)
    if number is None:
        raise SystemExit(f"There is no student {student_id} in a group of {size}.")
    options = find_options(build_graph(campus), campus)
    limits = {g: CAPACITY for g in range(len(campus["gates"]))}
    plan = plan_gates(students, options, limits)
    why = explain_plan(students, options, plan, limits, campus)[number]
    building = campus["buildings"][students[number]["building"]]["name"]
    print(f"{why['id']} starts at {building} and walks {students[number]['speed']} units per second.\n")
    for row in why["options"]:
        distance = "-" if row["distance"] is None else f"{row['distance']:g} units"
        print(f"   {row['name']:<8} {distance:>11}   {row['note']}")
    print(f"\n{why['reason']}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
