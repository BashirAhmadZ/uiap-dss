# Group 7 — Academic Rules and Logical Inference Engine: Technical Report

**Project:** University Intelligent Academic Planning and Decision Support
System (UIAP-DSS) · **Course:** AI Techniques (Master's in Artificial
Intelligence) · **University:** Afghan International Islamic University,
Faculty of Computer Science, Department of AI · **Lecturer:** Assistant
Professor Dr. Rohani Rohan · **Group:** 7 · **Date:** 9 December 2026 ·
**Deadline:** 18 December 2026

## Abstract

Group 7 built the logical reasoning engine of Agent B. It takes facts
about rooms, courses, lecturers and the timetable — the knowledge base
built by Group 6 — and a set of ten academic rules in a restricted
Horn-clause language, and answers questions such as "is room R101
eligible for course AI501?", "does lecturer L01 have a conflict in
slot MON_09?", and "which rooms can take AI501?". It implements both
forward chaining and backward chaining, with unification and a proof
trace for every conclusion. Crucially, it distinguishes three verdicts:
**true** (proved), **false** (disproved — the opposite was proved or an
explicit negative fact exists), and **unknown** (not provable from the
known facts). An unproven conclusion is never treated as false. All
25 tests pass, including the five mandatory tests T1–T5, and forward
and backward chaining agree on every ground query tested. A typical
query takes about 170 ms on the sample dataset (203 base facts, 11 rules).

## 1. Introduction and role in the system

The UIAP-DSS has two cooperating agents. Agent A (Groups 2–5) plans:
it searches routes, schedules timetables and plans for disruptions.
Agent B (Groups 6–10) knows and decides: Group 6 stores what is true,
Group 7 derives what follows from what is true, Groups 8–9 handle
uncertainty, and Group 10 ranks the options that survive.

Group 7 sits between Group 6 and Groups 4, 5 and 10. Group 4 cannot
safely schedule a course into a room without knowing whether the room
is eligible; Group 5 cannot plan a replacement without knowing why
the original room failed; Group 10 must not rank a high-utility
allocation that breaks a hard academic rule. Group 7 answers those
questions, and — just as importantly — says *why*: every conclusion
comes with the rule and the facts that produced it, so a lecturer can
check the reasoning instead of trusting a black box.

Our module is `modules/group07_inference.py` (about 1,060 lines,
Python 3.11+ standard library only, no paid services, no language
model). It was checked against Group 6's pushed work on 9 December
2026 (Appendix A) and adapted to Group 6's real predicates and
fact format; Group 6's code was read only, never run or imported. It exposes the shared interface from Section 6 of the project
document: one public function, `run(input_data)`, taking task
`infer_rules` and returning the common response wrapper
(`request_id`, `module`, `status`, `result`, `explanation`, `metrics`,
`error`).

## 2. Representation: facts and rules

### 2.1 Facts (from Group 6)

A fact is a predicate applied to constants, e.g.
`teaches(L01, AI501)`, `has_capacity(R101, 40)`, `has_equipment(R101, projector)`,
`room_status(R101, available)`, `scheduled(AI501, MON_09)`. Group 6
stores facts as `{"predicate": ..., "arguments": [...]}` with the
predicates `teaches`, `located_in`, `has_equipment`,
`requires_equipment`, `has_capacity`, `enrollment`,
`accessible(R, bool)`, `room_status(R, available|occupied|unavailable)`
and `available_at(R, Slot)`; our loader accepts them as strings, as
`{"predicate": ..., "arguments": [...]}`
dicts, as a Group 6 `run()` response, or — as a fallback while Group 6
is still being integrated — as the shared entity files
(`rooms.json`, `courses.json`, `lecturers.json`), which are converted
to exactly the same facts. If Group 6's module is present in
`modules/group06_knowledge.py`, `load_g6_facts()` uses it directly.
The sample dataset meets the Section 5 minimums: 12 rooms, 15 courses,
10 lecturers, 10 rules, plus 6 timetable facts.

### 2.2 Rules: restricted Horn clauses

A rule has one positive head and a conjunction of premises:

```
eligible_room(R, C) IF sufficient_capacity(R, C)
                     AND equipment_satisfied(R, C)
                     AND room_status(R, "available")
```

Variables are written `?R`, `?C`, `?Cap`. The ten rules (R1–R10, in
`data/rules.json`, mirrored in the module) cover room eligibility,
capacity, equipment, lecturer and room conflicts, lab eligibility,
accessibility, and the "needs an alternative room" trigger Group 5
uses. Three restricted extensions are used where pure Horn clauses
cannot express the rule, and each is documented in the code:

* **Numeric builtins** (`gte`, `lt`, `neq`, …) — capacity is a number,
  so R2 needs `has_capacity(R, Cap) >= enrollment(C, Enr)`.
* **A `forall` premise** — R3, equipment: *every* item the course
  requires must be present in the room (vacuously true if the course
  requires nothing). The `forall` is grouped by course, so equipment
  for different courses is never mixed into one impossible requirement
  — a bug of exactly that kind was found during testing and fixed.
* **Explicit negatives** — a premise `not P` is proved only by an
  explicit negative fact, never by the absence of a fact.

This is not unrestricted first-order theorem proving, and the report
does not claim it is. It is a deliberately small, explainable language
that covers the academic rules in the assignment.

### 2.3 True, false and unknown

This distinction is the most important design decision in the module.
`eligible_room(R102, AI501)` is **false** because R4/R5 *prove*
`ineligible_room(R102, AI501)`: R102 has 25 seats for 30 students and
no projector. But `eligible_room(R999, AI501)` — a room nobody has
told us about — is **unknown**: there is no capacity fact, no
equipment fact, and no proof of ineligibility either. Returning
"false" there would let Group 4 silently discard a room it simply
has not heard of, and returning "true" would be worse. The only
closed-world exception is equipment: `rooms.json` lists *all*
equipment a room has, so the loader materialises
`lacks_equipment(R, E)` for required items a room does not list.
The engine itself still reasons only from explicit facts, and
contradictory facts (`P` and `not_P` both present) are detected and
reported rather than ignored.

## 3. Algorithms

### 3.1 Unification

Unification matches a pattern containing variables against a ground
fact, returning the substitution that makes them equal, or nothing if
they cannot match — e.g. `eligible_room(?R, AI501)` against
`eligible_room(R101, AI501)` gives `{?R: R101}`, while the same
variable bound to two different values fails. All reasoning in the
module goes through this one function, so variable scope is handled
in exactly one place.

### 3.2 Forward chaining

Forward chaining starts from the known facts and repeatedly applies
every rule, adding each newly derived head fact, until no new fact
appears (fixpoint). On the sample dataset it derives about 440 facts
from 203 base facts in 4 iterations. Each derived fact records its proof:
rule id, premises (ground facts), and substitution. Forward chaining
is how variable queries are answered — `eligible_room(?R, AI501)`
is answered by matching the query against the saturated fact set —
and it is what Groups 4 and 5 use when they need *all* eligible
rooms, not just a yes/no for one pair.

### 3.3 Backward chaining

Backward chaining starts from the query and works backwards: to prove
`eligible_room(R101, AI501)` it tries R1, then proves each premise in
turn — `sufficient_capacity` by R2 (capacity 40 ≥ enrolment 30),
`equipment_satisfied` by R3 (projector present), `room_status(R101, available)`
as a known fact. It is implemented as a generator search *with
backtracking*: every matching fact and every applicable rule is tried
in turn, so proving one premise does not commit the search to a
binding that makes a later premise fail. This matters in practice:
the first version returned only the first matching fact, and
backward chaining then failed to prove `lecturer_conflict(L01,
MON_09)` whenever the first `teaches(L01, …)` fact was not part of
the conflicting pair. The demo caught the disagreement
(forward = true, backward = false); the backtracking version was
written, and both methods now agree on every tested query.
A visited-goal set and a depth limit of 50 prevent infinite recursion
on cyclic rules (test T4).

### 3.4 Comparing the two methods

Because forward chaining derives from facts and backward chaining
proves from the goal, they are independent checks of each other.
`run()` returns both verdicts and an `agree` flag. On every ground
query in the test suite and the demo, they agree. If they ever
disagreed in production, the disagreement itself would be reported
in the result rather than hidden — a disagreement is a bug signal,
not something to paper over.


## 4. Integration

**Input — Group 6.** `run()` accepts Group 6 facts in the formats
above. Predicate names are the contract — Group 6's real ones
(`has_capacity`, `room_status`, `accessible(R, bool)`, `available_at`,
`teaches`, `enrollment`, `has_equipment`, `requires_equipment`) —
not the draft names used in the first version of this module
(`capacity`, `room_available`), which Group 6 does not define.
`scheduled` / `scheduled_in` are Group 4 timetable facts, supplied
in the payload, never through Group 6's knowledge base. If Group 6
renames a predicate, only the loader and `rules.json` change; the
chaining code contains no hard-coded university fact.

**Output — Groups 4, 5, 10.** Two convenience helpers sit on top of
the same `run()` contract (they are not shortcuts around it):
`eligible_rooms_for_course(course_id)` returns the sorted list of
eligible rooms, and `check_assignment(course_id, room_id, slot_id)`
returns eligibility plus any lecturer conflict in that slot. Group 5
uses `needs_alternative(C)` (rule R10); Group 10 receives rule
evaluations *before* utility ranking, so a hard-rule failure is never
overridden by a high utility score, as Section 7 requires.

**Worked example (Scenario A).** "Schedule AI Techniques for 30
students in a classroom with a projector": Group 1 dispatches,
Group 6 retrieves the facts, Group 7 returns the eligible rooms
(LAB1, LAB3, R101, R103, R105, R107) with proof traces, Group 4
schedules from that list, Group 3 optimises, Group 10 ranks. LAB2
(unavailable) and R102 (25 seats, no projector) never reach the
scheduler. **Scenario B:** if AI501's room becomes unavailable,
`needs_alternative(AI501)` becomes true and Group 5 plans the
replacement. **Scenario C:** two courses in one lab, or one lecturer
in two places at once, are caught by R6/R7 before a timetable is
accepted.

## 5. Testing and verification

25 tests in `tests/test_group07.py`, **25 passed in ~5.0 s**
(full log: `reports/test_log.txt`). The five mandatory tests:

| Test | Input | Expected | Result |
|---|---|---|---|
| T1 | `eligible_room(R101, AI501)` | Eligible | **true**, proof via R1 |
| T2 | `eligible_room(R102, AI501)` | Ineligible | **false**, `ineligible_room` proved via R4 |
| T3 | `eligible_room(R101, AI501)` with capacity facts removed | Unknown | **unknown**, not false |
| T4 | Cyclic rules `p → q`, `q → p` | Terminates | terminates, only `q(a)` derived |
| T5 | `eligible_room(?R, AI501)` (Group 4 query) | Correct list | LAB1, LAB3, R101, R103, R105, R107 |

Further tests cover the response contract (unknown task / missing
query → `invalid_input`; unknown entity → `unknown`, not an error),
forward/backward agreement, unification (including the same variable
bound to two values failing), the capacity boundary (30 seats for 30
students is sufficient; 40 for 45 is not), lecturer and room
conflicts, lab eligibility, the Group 5 trigger, the Group 4 helpers,
Group 6 fact formats (dicts with `arguments`, `run()` responses with
`relationships`, duplicate removal), Group 6 predicates
(`has_capacity`, `room_status`, `accessible(R, bool)`, `available_at`
/ R11), the descriptive-rules fallback, and the dataset minimums.
The demo (`demo.py`, log in `reports/demo_log.txt`) runs seven live
scenarios, including the Scenario B and C triggers, with proof traces
printed.

**Measured performance** (Python 3.12, this machine): a typical query
takes ~170 ms — full forward saturation (203 base facts) plus a
backward proof. That is fast enough for the interactive demonstration
and for the controller's workflow, and the runtime is reported in
every response (`metrics.runtime_ms`).

## 6. Limitations and future work

1. **Restricted language.** No disjunction in rule heads, no
   functions, no full first-order proving. A rule such as "a room is
   eligible if it has a projector *or* a smart board" cannot be
   written as one Horn clause; it needs two rules. That is a
   deliberate trade-off for explainability.
2. **Worst-case search.** Backward chaining with backtracking is
   exponential in the worst case; the visited set and depth limit
   bound it, and the dataset is small. A larger university would
   need indexing or a RETE-style matcher — noted here, not built.
3. **No uncertainty.** This module returns true/false/unknown only.
   Probabilities belong to Groups 8 and 9; Group 7 must never invent
   a probability for a logical conclusion.
4. **Group 6 integration is read-only so far.** Group 6's work was
   checked on 9 December 2026 (Appendix A) by reading the
   `group06-knowledge` branch; its code was not run or imported, so
   the live end-to-end test (this module dropped into the repo,
   Group 6's dataset generated, Group 1 dispatching) still has to be
   run in the repo by the group. The remaining risk is the pushed
   branch itself: its data files are empty and
   `data/knowledge_facts.json` is missing, so the dataset must be
   generated first (`python data/generate_synthetic.py`).

The optional extension (a small propositional resolution
demonstration for comparison with chaining) was not implemented,
to keep the submitted module focused and fully tested.

## 7. Conclusion

Group 7 delivers a working, tested inference engine that fits the
shared contract and the three end-to-end scenarios. It proves what
follows from Group 6's facts, explains each proof, tells the truth
about what it does not know, and refuses to let a missing fact look
like a false one. Forward and backward chaining agree, the five
mandatory tests pass, and the module is ready for integration with
Groups 4, 5, 6 and 10.

## Appendix A — Group 6 compatibility check (9 December 2026)

*Appendix — not counted in the 3–5 page main report (about 2,100 words).*

Source: `group06-knowledge` branch of
https://github.com/Kamarkhil/uiap-dss, read only. Group 6's code was
not run, imported or tested (its download tripped an execution-risk
check, so verification here is by reading its text). Findings:

| # | Finding | Action taken in this module |
|---|---|---|
| 1 | Group 6 predicate is `has_capacity(R, N)`, not `capacity` | R2/R5 renamed; loader generates `has_capacity` |
| 2 | Group 6 predicate is `room_status(R, "available")`, not `room_available` | R1/R10 use `room_status` with a constant |
| 3 | Group 6 predicate is `accessible(R, bool)`, not bare `accessible(R)` | R9 uses `accessible(R, true)` |
| 4 | Group 6 has no lab flag; RULE07 is "courses requiring computers must use a room with computers" | R8 rewritten to computers-based lab eligibility |
| 5 | Group 6 has `available_at(R, Slot)` | New R11 `eligible_in_slot` (RULE08) |
| 6 | Facts/queries are `{"predicate", "arguments"}` dicts | Loader and query parsing accept `arguments`; `run()` responses with `relationships` accepted |
| 7 | `scheduled` / `scheduled_in` are not Group 6 predicates (`add_fact` would reject them) | They are documented as Group 4 payload facts, never sent through Group 6 |
| 8 | Repo's `data/rules.json` holds descriptive RULE01–RULE10 records, not Horn rules | Engine falls back to its own rules when `rules.json` is not Horn clauses; do not overwrite that file in the repo |
| 9 | Repo's `modules/group07_inference.py` is empty (0 bytes) | This module is the fill-in for that file |
| 10 | **Pushed branch data files are empty (`[]`) and `data/knowledge_facts.json` is missing** | Group 6's own `run()` cannot work as pushed; run `python data/generate_synthetic.py` in the repo first. This package's `data/` already mirrors the generated dataset |
| 11 | Shared `shared/contracts.py`, `shared/loader.py` are empty; Group 1 controller is a stub | The project document (§6) remains the contract; nothing else to integrate against yet |

Rule mapping (Group 6 descriptive → Group 7 executable): RULE01
Capacity → R2/R5; RULE02 Equipment → R3/R4; RULE03 Room
availability → R1/R10; RULE04 Room conflict → R7; RULE05 Lecturer
conflict → R6; RULE06 Accessibility → R9; RULE07 Laboratory → R8;
RULE08 Timeslot → R11; RULE09 Preference and RULE10 Movement are
soft rules for Groups 3/10, not Group 7.

## References

1. Project document: *Ten Interconnected Practical Group Assignments
   — UIAP-DSS*, Dr. Rohani Rohan, AI Techniques, AIIU, Nov 2026
   (Sections 4–8, Assignment 7, Sections 11–13).
2. Russell, S. & Norvig, P., *Artificial Intelligence: A Modern
   Approach*, 4th ed., ch. 7–9 (logical agents, first-order logic,
   inference in first-order logic).
3. Python documentation (3.11+); pytest documentation.
