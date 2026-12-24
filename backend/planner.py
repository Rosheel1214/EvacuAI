"""Choose the nearest gate that is open and reachable. Run python -m backend.planner.

This is still a distance-only rule. It adds closed gates and blocked paths to the
Milestone 2 route function, so later AI choices have a fair rule to compare with.
"""
import networkx as nx

from .umt_map import build_graph, load_campus, route


def plan_route(graph, start, gates, closed_gates=(), blocked_paths=()):
    """Return the chosen gate and route, plus what happened to every gate.

    closed_gates holds gate IDs such as "north".
    blocked_paths holds pairs of neighbouring points such as ((820, 45), (820, 0)).
    The graph passed in is never changed.
    """
    closed = set(closed_gates)
    unknown = closed - {gate["id"] for gate in gates}
    if unknown:
        raise ValueError(f"Unknown gate: {sorted(unknown)}")

    blocked = [(tuple(a), tuple(b)) for a, b in blocked_paths]
    for a, b in blocked:
        if not graph.has_edge(a, b):
            raise ValueError(f"No path on the map between {a} and {b}")

    # A view hides the blocked paths without deleting them from the real map.
    usable = nx.restricted_view(graph, [], blocked)

    best = None
    considered = []
    for gate in gates:
        if gate["id"] in closed:
            considered.append({"gate": gate["id"], "result": "closed", "distance": None})
            continue
        try:
            path = route(usable, start, gate["point"])
        except nx.NetworkXNoPath:
            considered.append({"gate": gate["id"], "result": "unreachable", "distance": None})
            continue
        considered.append({"gate": gate["id"], "result": "available",
                           "distance": path["distance"]})
        # Only a strictly shorter walk wins, so a tie goes to the earlier gate.
        if best is None or path["distance"] < best["distance"]:
            best = {"gate": gate["id"], "gate_name": gate["name"], **path}

    if best is None:
        return {"status": "no_route", "gate": None, "gate_name": None,
                "points": [], "distance": None, "considered": considered}
    return {"status": "ok", **best, "considered": considered}


def demo():
    campus = load_campus()
    graph = build_graph(campus)
    main = next(b for b in campus["buildings"] if b["id"] == "main")
    every_gate = [gate["id"] for gate in campus["gates"]]

    for title, closed in (("All gates open", []), ("Gate N closed", ["north"]),
                          ("All gates closed", every_gate)):
        plan = plan_route(graph, main["door"], campus["gates"], closed_gates=closed)
        print(f"{main['name']} | {title}")
        for option in plan["considered"]:
            detail = option["result"]
            if option["distance"] is not None:
                detail = f"{option['distance']:g} units"
            print(f"   {option['gate']:<10} {detail}")
        if plan["status"] == "ok":
            print(f"   Choice: {plan['gate_name']}, {plan['distance']:g} units\n")
        else:
            print("   Choice: no route\n")


if __name__ == "__main__":
    demo()
