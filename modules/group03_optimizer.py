"""
Group 3: Academic Resource Allocation Optimizer
Implements Hill Climbing and Simulated Annealing to optimize room allocations
while preserving all hard scheduling constraints.
"""

from __future__ import annotations

import copy
import json
import math
import random
import time
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load_json_if_exists(filename: str) -> list[dict[str, Any]]:
    path = DATA_DIR / filename
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _build_lookup_maps(
    rooms_list: list[dict[str, Any]],
    courses_list: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    rooms = {r["room_id"]: r for r in rooms_list if "room_id" in r}
    courses = {c["course_id"]: c for c in courses_list if "course_id" in c}
    return rooms, courses


def is_feasible(
    assignments: list[dict[str, Any]],
    rooms: dict[str, dict[str, Any]],
    courses: dict[str, dict[str, Any]],
) -> tuple[bool, str]:
    """
    Validates all hard constraints:
    1. Room and course exist.
    2. Room status is not explicitly 'unavailable'.
    3. Room capacity >= course enrollment.
    4. Room contains all required_equipment for the course.
    5. No room double-booking in the same slot_id.
    6. No lecturer double-booking in the same slot_id.
    """
    if not assignments:
        return False, "No assignments provided."

    used_room_slots: set[tuple[str, str]] = set()
    used_lecturer_slots: set[tuple[str, str]] = set()

    for idx, item in enumerate(assignments):
        course_id = item.get("course_id")
        room_id = item.get("room_id")
        slot_id = item.get("slot_id")

        if not course_id or not room_id or not slot_id:
            return False, f"Assignment at index {idx} is missing course_id, room_id, or slot_id."

        if room_id not in rooms:
            return False, f"Unknown room_id '{room_id}'."

        room = rooms[room_id]
        if str(room.get("status", "available")).lower() == "unavailable":
            return False, f"Room '{room_id}' is unavailable."

        course = courses.get(course_id, {})
        enrollment = int(item.get("enrollment", course.get("enrollment", 0)))
        capacity = int(room.get("capacity", 0))

        if capacity < enrollment:
            return (
                False,
                f"Room '{room_id}' capacity ({capacity}) < course '{course_id}' enrollment ({enrollment}).",
            )

        req_eq = set(item.get("required_equipment", course.get("required_equipment", [])))
        avail_eq = set(room.get("equipment", []))
        if not req_eq.issubset(avail_eq):
            missing = sorted(req_eq - avail_eq)
            return False, f"Room '{room_id}' missing required equipment {missing} for '{course_id}'."

        room_slot = (room_id, slot_id)
        if room_slot in used_room_slots:
            return False, f"Room conflict: '{room_id}' double-booked in slot '{slot_id}'."
        used_room_slots.add(room_slot)

        lecturer_id = item.get("lecturer_id", course.get("lecturer_id"))
        if lecturer_id:
            lec_slot = (lecturer_id, slot_id)
            if lec_slot in used_lecturer_slots:
                return False, f"Lecturer conflict: '{lecturer_id}' double-booked in slot '{slot_id}'."
            used_lecturer_slots.add(lec_slot)

    return True, "All hard constraints satisfied."


def compute_objective(
    assignments: list[dict[str, Any]],
    rooms: dict[str, dict[str, Any]],
    courses: dict[str, dict[str, Any]],
    preferences: dict[str, Any] | None = None,
    weights: tuple[float, float, float] = (0.5, 0.3, 0.2),
) -> float:
    """
    Computes normalized soft cost in [0, 1] (lower is better):
      C = w_cap * C_capacity + w_pref * C_preference + w_mov * C_movement
    """
    preferences = preferences or {}
    preferred_rooms: dict[str, str] = preferences.get("preferred_rooms", {})
    preferred_buildings: dict[str, str] = preferences.get("preferred_buildings", {})
    preferred_slots: dict[str, str] = preferences.get("preferred_slots", {})

    w_cap, w_pref, w_mov = weights
    n = len(assignments)
    if n == 0:
        return 1.0

    cap_costs: list[float] = []
    pref_costs: list[float] = []

    # Group sessions by lecturer to measure building transitions
    lecturer_sessions: dict[str, list[tuple[str, str]]] = {}

    for item in assignments:
        course_id = item["course_id"]
        room_id = item["room_id"]
        slot_id = item["slot_id"]

        room = rooms[room_id]
        course = courses.get(course_id, {})

        enrollment = int(item.get("enrollment", course.get("enrollment", 0)))
        capacity = max(int(room.get("capacity", 1)), 1)

        # 1. Normalized wasted capacity ratio: (capacity - enrollment) / capacity in [0, 1]
        wasted_ratio = max(0.0, (capacity - enrollment) / capacity)
        cap_costs.append(wasted_ratio)

        # 2. Normalized preference penalty in [0, 1]
        penalty = 0.0
        checks = 0
        if course_id in preferred_rooms:
            checks += 1
            if preferred_rooms[course_id] != room_id:
                penalty += 1.0
        if course_id in preferred_buildings:
            checks += 1
            if preferred_buildings[course_id] != room.get("building"):
                penalty += 1.0
        if course_id in preferred_slots:
            checks += 1
            if preferred_slots[course_id] != slot_id:
                penalty += 1.0

        pref_costs.append((penalty / checks) if checks > 0 else 0.0)

        lecturer_id = item.get("lecturer_id", course.get("lecturer_id"))
        if lecturer_id:
            lecturer_sessions.setdefault(lecturer_id, []).append((slot_id, str(room.get("building", ""))))

    # 3. Normalized lecturer building-movement cost in [0, 1]
    transitions = 0
    building_changes = 0
    for sessions in lecturer_sessions.values():
        if len(sessions) > 1:
            ordered = sorted(sessions, key=lambda x: x[0])
            for i in range(1, len(ordered)):
                transitions += 1
                if ordered[i][1] != ordered[i - 1][1]:
                    building_changes += 1

    c_capacity = sum(cap_costs) / n
    c_preference = sum(pref_costs) / n
    c_movement = (building_changes / transitions) if transitions > 0 else 0.0

    total_cost = w_cap * c_capacity + w_pref * c_preference + w_mov * c_movement
    return round(total_cost, 6)


def generate_neighbors(
    assignments: list[dict[str, Any]],
    rooms: dict[str, dict[str, Any]],
    courses: dict[str, dict[str, Any]],
) -> list[list[dict[str, Any]]]:
    """
    Generates all valid neighboring timetables via:
    1. Reassigning a movable session to another feasible room in the same slot.
    2. Swapping rooms between two movable sessions scheduled in the same slot.
    """
    neighbors: list[list[dict[str, Any]]] = []
    room_ids = list(rooms.keys())

    # Move 1: Single-session room reassignment
    for i, item in enumerate(assignments):
        if item.get("fixed", False):
            continue
        current_room = item["room_id"]
        for candidate_room in room_ids:
            if candidate_room == current_room:
                continue
            candidate = copy.deepcopy(assignments)
            candidate[i]["room_id"] = candidate_room
            valid, _ = is_feasible(candidate, rooms, courses)
            if valid:
                neighbors.append(candidate)

    # Move 2: Pairwise room swap within the same timeslot
    n = len(assignments)
    for i in range(n):
        if assignments[i].get("fixed", False):
            continue
        for j in range(i + 1, n):
            if assignments[j].get("fixed", False):
                continue
            if assignments[i]["slot_id"] == assignments[j]["slot_id"]:
                if assignments[i]["room_id"] == assignments[j]["room_id"]:
                    continue
                candidate = copy.deepcopy(assignments)
                candidate[i]["room_id"], candidate[j]["room_id"] = (
                    candidate[j]["room_id"],
                    candidate[i]["room_id"],
                )
                valid, _ = is_feasible(candidate, rooms, courses)
                if valid:
                    neighbors.append(candidate)

    return neighbors


def hill_climbing(
    initial_assignments: list[dict[str, Any]],
    rooms: dict[str, dict[str, Any]],
    courses: dict[str, dict[str, Any]],
    preferences: dict[str, Any] | None = None,
    max_iterations: int = 200,
) -> tuple[list[dict[str, Any]], float, int]:
    """Steepest-descent Hill Climbing (minimizing soft cost)."""
    current = copy.deepcopy(initial_assignments)
    current_cost = compute_objective(current, rooms, courses, preferences)
    iterations = 0

    for step in range(1, max_iterations + 1):
        iterations = step
        neighbors = generate_neighbors(current, rooms, courses)
        if not neighbors:
            break

        best_neighbor = None
        best_cost = current_cost

        for nb in neighbors:
            cost = compute_objective(nb, rooms, courses, preferences)
            if cost < best_cost:
                best_cost = cost
                best_neighbor = nb

        if best_neighbor is None:
            break

        current = best_neighbor
        current_cost = best_cost

    return current, current_cost, iterations


def simulated_annealing(
    initial_assignments: list[dict[str, Any]],
    rooms: dict[str, dict[str, Any]],
    courses: dict[str, dict[str, Any]],
    preferences: dict[str, Any] | None = None,
    seed: int = 42,
    initial_temp: float = 1.0,
    cooling_rate: float = 0.95,
    min_temp: float = 1e-4,
    max_iterations: int = 500,
) -> tuple[list[dict[str, Any]], float, int]:
    """Simulated Annealing with geometric cooling and reproducible seed."""
    rng = random.Random(seed)
    current = copy.deepcopy(initial_assignments)
    current_cost = compute_objective(current, rooms, courses, preferences)

    best = copy.deepcopy(current)
    best_cost = current_cost

    temp = initial_temp
    iterations = 0

    for step in range(1, max_iterations + 1):
        if temp < min_temp:
            break
        iterations = step

        neighbors = generate_neighbors(current, rooms, courses)
        if not neighbors:
            break

        candidate = rng.choice(neighbors)
        candidate_cost = compute_objective(candidate, rooms, courses, preferences)
        delta = candidate_cost - current_cost

        if delta <= 0 or rng.random() < math.exp(-delta / temp):
            current = candidate
            current_cost = candidate_cost
            if current_cost < best_cost:
                best = copy.deepcopy(current)
                best_cost = current_cost

        temp *= cooling_rate

    return best, best_cost, iterations


def run(input_data: dict[str, Any]) -> dict[str, Any]:
    """
    Standard UIAP-DSS module entry point for Group 3.
    Expected payload keys:
      - assignments (required): list of feasible assignment dicts
      - preferences (optional): dict of preferred_rooms / preferred_buildings / preferred_slots
      - seed (optional, default=42): int random seed
      - algorithm (optional, default='simulated_annealing'): 'hill_climbing' | 'simulated_annealing' | 'both'
      - rooms (optional): list of room dicts (falls back to data/rooms.json)
      - courses (optional): list of course dicts (falls back to data/courses.json)
    """
    start_time = time.perf_counter()
    request_id = input_data.get("request_id", "REQ_UNKNOWN")

    if not isinstance(input_data, dict) or "payload" not in input_data:
        return {
            "request_id": request_id,
            "module": "group03_optimizer",
            "status": "invalid_input",
            "result": {},
            "explanation": "Request must be a dictionary containing a 'payload' object.",
            "metrics": {"runtime_ms": round((time.perf_counter() - start_time) * 1000, 3)},
            "error": "Missing 'payload' field.",
        }

    payload = input_data.get("payload") or {}
    assignments = payload.get("assignments")

    if not isinstance(assignments, list) or len(assignments) == 0:
        return {
            "request_id": request_id,
            "module": "group03_optimizer",
            "status": "invalid_input",
            "result": {},
            "explanation": "Payload must include a non-empty 'assignments' list.",
            "metrics": {"runtime_ms": round((time.perf_counter() - start_time) * 1000, 3)},
            "error": "Invalid or empty 'assignments'.",
        }

    rooms_list = payload.get("rooms") if payload.get("rooms") is not None else _load_json_if_exists("rooms.json")
    courses_list = payload.get("courses") if payload.get("courses") is not None else _load_json_if_exists("courses.json")
    rooms, courses = _build_lookup_maps(rooms_list, courses_list)

    if not rooms:
        return {
            "request_id": request_id,
            "module": "group03_optimizer",
            "status": "invalid_input",
            "result": {},
            "explanation": "No room definitions provided in payload or data/rooms.json.",
            "metrics": {"runtime_ms": round((time.perf_counter() - start_time) * 1000, 3)},
            "error": "Missing room definitions.",
        }

    valid, reason = is_feasible(assignments, rooms, courses)
    if not valid:
        return {
            "request_id": request_id,
            "module": "group03_optimizer",
            "status": "no_solution",
            "result": {},
            "explanation": f"Initial timetable violates hard constraints: {reason}",
            "metrics": {"runtime_ms": round((time.perf_counter() - start_time) * 1000, 3)},
            "error": reason,
        }

    preferences = payload.get("preferences", {})
    seed = int(payload.get("seed", 42))
    algorithm = str(payload.get("algorithm", "simulated_annealing")).lower()

    initial_cost = compute_objective(assignments, rooms, courses, preferences)

    if algorithm == "hill_climbing":
        best_assignments, final_cost, iterations = hill_climbing(
            assignments, rooms, courses, preferences
        )
        algo_used = "hill_climbing"
    elif algorithm == "both":
        hc_assign, hc_cost, hc_iter = hill_climbing(assignments, rooms, courses, preferences)
        sa_assign, sa_cost, sa_iter = simulated_annealing(
            assignments, rooms, courses, preferences, seed=seed
        )
        if sa_cost <= hc_cost:
            best_assignments, final_cost, iterations = sa_assign, sa_cost, sa_iter
            algo_used = "simulated_annealing"
        else:
            best_assignments, final_cost, iterations = hc_assign, hc_cost, hc_iter
            algo_used = "hill_climbing"
    else:
        best_assignments, final_cost, iterations = simulated_annealing(
            assignments, rooms, courses, preferences, seed=seed
        )
        algo_used = "simulated_annealing"

    runtime_ms = round((time.perf_counter() - start_time) * 1000, 3)
    improvement = round(initial_cost - final_cost, 6)

    return {
        "request_id": request_id,
        "module": "group03_optimizer",
        "status": "success",
        "result": {
            "assignments": best_assignments,
            "objective_before": initial_cost,
            "objective_after": final_cost,
            "improvement": improvement,
            "algorithm": algo_used,
            "seed": seed,
            "iterations": iterations,
        },
        "explanation": (
            f"Optimized {len(best_assignments)} assignments using {algo_used} (seed={seed}). "
            f"Soft cost changed from {initial_cost} to {final_cost} while preserving all hard constraints."
        ),
        "metrics": {
            "runtime_ms": runtime_ms,
            "iterations": iterations,
        },
        "error": None,
    }