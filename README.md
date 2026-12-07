# University Intelligent Academic Planning and Decision Support System

## UIAP-DSS

**University:** Afghan International Islamic University  
**Faculty:** Computer Science  
**Department:** Artificial Intelligence  
**Course:** AI Techniques  
**Lecturer:** Assistant Professor Dr. Rohani Rohan  
**Group:** Group 1

## Project Overview

The University Intelligent Academic Planning and Decision Support System is an integrated AI application consisting of two cooperating intelligent agents and ten interconnected AI modules.

## Group 1 Responsibilities

- Goal-based intelligent agent controller
- Request validation and task identification
- Agent state management
- Dynamic module dispatch
- Multi-step workflow coordination
- Execution tracing and error handling
- System integration

## Technologies

- Python 3.11+
- JSON
- Pytest
- Git

## Installation

Create and activate a Python virtual environment, then install the required dependencies using:

`python -m pip install -r requirements.txt`

## Running the Application

`python main.py`

## Running Tests

`python -m pytest -v`

## Development Status

Phase 1: Development environment setup.

Phase 2: Project foundation and modular architecture.

The Group 4 scheduler is implemented and can run through the shared controller. The remaining
project modules and multi-module workflows are under development.

## Group 4 scheduler report

Group 4 implements the `schedule_class` task for Agent A. The controller dispatches it to
`modules.group04_scheduler.run`. The request and response examples are reproducible using the
offline fixture in `data/group04_demo.json`.

### CSP formulation

- Each variable is a required session identified by `(course_id, session_number)`. Session
  numbering starts at 1 and each course defaults to one weekly session.
- The domain is a set of eligible `(room_id, slot_id)` pairs. Domain construction checks capacity,
  equipment, availability, fixed values, and room exclusions supplied by academic rules.
- Two sessions in the same slot may share neither a room nor a lecturer. Basic backtracking uses
  input order and tests for these conflicts as it tries values. MRV chooses the unassigned session
  with the smallest remaining domain. Forward checking removes conflicting choices from other
  sessions and abandons a branch as soon as a domain is empty. Each branch holds its own domains,
  so backtracking restores the parent's choices.
- The independent timetable validator checks session coverage, duplicates, eligibility, and room
  and lecturer conflicts directly from the submitted assignments.

### Request and integration

Set `task` to `schedule_class` and include `courses`, `rooms`, `slots`, and
`fixed_assignments` in `payload`. Use an empty fixed-assignment list when there are no fixed values.
Slots can be IDs or objects with a `slot_id`. A fixed record can specify a room, a slot, or both.
Specify `session_number` for any fixed session of a multi-session course.

The payload accepts Group 6 course and room records and optional lecturer records. Rooms and
lecturers can specify `available_slots`. Group 7 can pass proven room exclusions as
`ineligible_room_pairs` records with `course_id` and `room_id`. This field contains explicit
exclusions only. Live Group 6 and Group 7 calls await those modules' implementations.

Groups 3 and 10 can consume `result.assignments`, whose rows carry `course_id`,
`session_number`, `room_id`, and `slot_id`. The response uses `no_solution` for valid
requests with no feasible timetable and `invalid_input` for malformed scheduling data.

### Demonstration and results

Run from the repository root.

```sh
python group04_demo.py
python -m unittest discover -s tests -p test_group04.py -v
```

The demonstration loads the same sample request into both algorithms, validates the results, and
prints their assignments and metrics. In the sample, AI503 is fixed to R101 at MON_09 and AI502
needs the computer lab for two sessions. AI501 shares AI502's lecturer and is assigned R101 at MON_11.

| Solver | Valid sessions | Values attempted | Backtracks | Values pruned | Example runtime |
| --- | ---: | ---: | ---: | ---: | ---: |
| Basic backtracking | 4 | 15 | 4 | 0 | 0.116 ms |
| MRV and forward checking | 4 | 6 | 2 | 5 | 0.065 ms |

A value attempt is one candidate considered by search. Backtracks count candidate branches
abandoned after propagation or deeper search. The enhanced solver tried 60% fewer values on this
fixture. Runtime is a single illustrative measurement and varies by machine and run. The eight
Group 4 tests cover all five assignment cases plus domain restoration, eligibility and availability,
and malformed fixed-session input.
