import copy
from modules.group03_optimizer import is_feasible, run


SAMPLE_ROOMS = [
    {
        "room_id": "R_SMALL",
        "building": "B1",
        "capacity": 30,
        "equipment": ["projector", "whiteboard"],
        "status": "available",
    },
    {
        "room_id": "R_LARGE",
        "building": "B2",
        "capacity": 100,
        "equipment": ["projector", "whiteboard"],
        "status": "available",
    },
    {
        "room_id": "R_TINY",
        "building": "B1",
        "capacity": 15,
        "equipment": ["whiteboard"],
        "status": "available",
    },
]

SAMPLE_COURSES = [
    {
        "course_id": "AI501",
        "lecturer_id": "L01",
        "enrollment": 28,
        "required_equipment": ["projector"],
    },
    {
        "course_id": "CS502",
        "lecturer_id": "L02",
        "enrollment": 25,
        "required_equipment": ["projector"],
    },
]


def test_t1_feasible_inefficient_timetable_improves():
    """T1: Feasible but inefficient timetable -> improved or equal objective."""
    inefficient = [
        {"course_id": "AI501", "room_id": "R_LARGE", "slot_id": "MON_09"},
    ]
    response = run(
        {
            "request_id": "T1",
            "task": "optimize_allocation",
            "payload": {
                "assignments": inefficient,
                "preferences": {"preferred_rooms": {"AI501": "R_SMALL"}},
                "seed": 42,
                "algorithm": "both",
                "rooms": SAMPLE_ROOMS,
                "courses": SAMPLE_COURSES,
            },
        }
    )
    assert response["status"] == "success"
    res = response["result"]
    assert res["objective_after"] <= res["objective_before"]
    assert res["assignments"][0]["room_id"] == "R_SMALL"


def test_t2_already_optimized_timetable_no_degradation():
    """T2: Already optimized timetable -> no unnecessary degradation."""
    optimal = [
        {"course_id": "AI501", "room_id": "R_SMALL", "slot_id": "MON_09"},
    ]
    response = run(
        {
            "request_id": "T2",
            "task": "optimize_allocation",
            "payload": {
                "assignments": optimal,
                "preferences": {"preferred_rooms": {"AI501": "R_SMALL"}},
                "seed": 42,
                "algorithm": "simulated_annealing",
                "rooms": SAMPLE_ROOMS,
                "courses": SAMPLE_COURSES,
            },
        }
    )
    assert response["status"] == "success"
    res = response["result"]
    assert res["objective_after"] == res["objective_before"]
    assert res["assignments"][0]["room_id"] == "R_SMALL"


def test_t3_invalid_room_assignment_rejected():
    """T3: Proposed invalid room swap/assignment -> rejected."""
    rooms_map = {r["room_id"]: r for r in SAMPLE_ROOMS}
    courses_map = {c["course_id"]: c for c in SAMPLE_COURSES}

    # R_TINY has capacity 15 (< 28) and lacks projector
    invalid_swap = [
        {"course_id": "AI501", "room_id": "R_TINY", "slot_id": "MON_09"},
    ]
    valid, _ = is_feasible(invalid_swap, rooms_map, courses_map)
    assert valid is False

    response = run(
        {
            "request_id": "T3",
            "task": "optimize_allocation",
            "payload": {
                "assignments": invalid_swap,
                "rooms": SAMPLE_ROOMS,
                "courses": SAMPLE_COURSES,
            },
        }
    )
    assert response["status"] == "no_solution"


def test_t4_fixed_random_seed_reproducible():
    """T4: Fixed random seed -> reproducible output."""
    start = [
        {"course_id": "AI501", "room_id": "R_LARGE", "slot_id": "MON_09"},
        {"course_id": "CS502", "room_id": "R_SMALL", "slot_id": "MON_09"},
    ]
    req = {
        "request_id": "T4",
        "task": "optimize_allocation",
        "payload": {
            "assignments": copy.deepcopy(start),
            "preferences": {"preferred_rooms": {"AI501": "R_SMALL"}},
            "seed": 123,
            "algorithm": "simulated_annealing",
            "rooms": SAMPLE_ROOMS,
            "courses": SAMPLE_COURSES,
        },
    }
    res1 = run(copy.deepcopy(req))["result"]
    res2 = run(copy.deepcopy(req))["result"]
    assert res1["assignments"] == res2["assignments"]
    assert res1["objective_after"] == res2["objective_after"]


def test_t5_group4_timetable_compatible_format():
    """T5: Group 4 timetable -> compatible output format."""
    g4_output = [
        {"course_id": "AI501", "room_id": "R_LARGE", "slot_id": "MON_09"},
        {"course_id": "CS502", "room_id": "R_SMALL", "slot_id": "TUE_11"},
    ]
    response = run(
        {
            "request_id": "REQ004",
            "task": "optimize_allocation",
            "payload": {
                "assignments": g4_output,
                "preferences": {},
                "seed": 7,
                "rooms": SAMPLE_ROOMS,
                "courses": SAMPLE_COURSES,
            },
        }
    )
    for key in ("request_id", "module", "status", "result", "explanation", "metrics", "error"):
        assert key in response
    assert response["status"] == "success"
    for item in response["result"]["assignments"]:
        assert {"course_id", "room_id", "slot_id"}.issubset(item.keys())