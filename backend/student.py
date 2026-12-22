"""EvacuAI, Milestone 3. Run from The Project with python -m backend.student."""

from math import dist, isfinite

from .umt_map import build_graph, load_campus, route


class Student:
    """One virtual student following a path on the classroom map."""

    def __init__(self, student_id, points, speed):
        if not points:
            raise ValueError("The student needs a starting point.")
        if not isfinite(speed) or speed <= 0:
            raise ValueError("Speed must be positive and finite.")

        self.student_id = student_id
        self.points = tuple(tuple(point) for point in points)
        self.speed = speed  # Fictional map units per simulated second
        self.position = self.points[0]
        self.next_index = 1
        self.walked = 0.0

    @property
    def arrived(self):
        """The student stops when there are no more points to visit."""
        return self.next_index == len(self.points)

    def advance(self, seconds):
        """Walk for the given amount of simulated time, following every turn."""
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("Time must be finite and cannot go backwards.")

        remaining = self.speed * seconds
        while remaining > 0 and not self.arrived:
            target = self.points[self.next_index]
            gap = dist(self.position, target)

            if remaining >= gap:
                # We reached a corner. Use any leftover distance on the next path.
                self.position = target
                self.next_index += 1
                self.walked += gap
                remaining -= gap
            else:
                # We can only walk part of the way to this point.
                x, y = self.position
                end_x, end_y = target
                fraction = remaining / gap
                self.position = (x + fraction * (end_x - x), y + fraction * (end_y - y))
                self.walked += remaining
                break


def first_walk():
    # Step 1. Read the campus and calculate the path using Milestone 2.
    campus = load_campus()
    graph = build_graph(campus)
    start = next(b for b in campus["buildings"] if b["id"] == "sen")
    goal = next(p for p in campus["landmarks"] if p["id"] == "field")
    path = route(graph, start["door"], goal["point"])

    # Step 2. Create one student at the door. This speed is just for the demo.
    student = Student("S001", path["points"], speed=31)
    print(f"Student {student.student_id} | {start['name']} -> {goal['name']}")
    print(f"Route length = {path['distance']:g} map units")

    # Step 3. Show the starting point, then advance one simulated second at a time.
    second = 0
    while True:
        x, y = student.position
        print(f"{second:2d}s   Position ({x:g}, {y:g})   Walked {student.walked:g} units")
        if student.arrived:
            break
        student.advance(1)
        second += 1

    print(f"{student.student_id} arrived at {goal['name']} after {second} simulated seconds.")


if __name__ == "__main__":
    first_walk()
