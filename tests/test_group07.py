"""Tests for Group 7 — Academic Rules and Logical Inference Engine.

The five mandatory tests from Assignment 7 are T1–T5. The remaining
tests cover the shared contract, unification, the Group 4 / Group 5
integration helpers, and the true / false / unknown distinction.

Run from the project root:
    PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH \
        python3 -m pytest tests/test_group07.py -v
(or plain `pytest tests/test_group07.py -v` on a machine where pytest
is on PATH — see README.md)
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules"))

import group07_inference as g

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def dataset():
    facts, rules = g.load_default_dataset()
    return facts, rules


@pytest.fixture(scope="module")
def fact_strs(dataset):
    facts, _ = dataset
    return [g.format_atom(f) for f in facts]


def infer(fact_strs, query, method="both", facts=None, rules=None):
    payload = {"query": query, "method": method}
    if facts is not None:
        payload["facts"] = facts
    elif fact_strs is not None:
        payload["facts"] = fact_strs
    if rules is not None:
        payload["rules"] = rules
    return g.run({"request_id": "REQ-TEST", "task": "infer_rules",
                  "payload": payload})


# Group 6 predicates: has_capacity, room_status(R, "available"),
# accessible(R, true). See modules/group07_inference.py header.
SMALL_FACTS = [
    "has_capacity(R101, 40)", "enrollment(AI501, 30)",
    "has_equipment(R101, projector)", "requires_equipment(AI501, projector)",
    "room_status(R101, available)", "course(AI501)", "room(R101)",
    "teaches(L01, AI501)",
]

# ---------------------------------------------------------------------------
# Mandatory tests T1–T5 (Assignment 7, Section J)
# ---------------------------------------------------------------------------

def test_T1_room_satisfies_all_requirements_is_eligible(fact_strs):
    """T1: Room satisfies all requirements -> Eligible."""
    out = infer(fact_strs, "eligible_room(R101, AI501)")
    assert out["status"] == "success"
    assert out["result"]["status_of_query"] == "true"
    assert out["result"]["conclusion"] == "eligible_room(R101, AI501)"
    # A proof trace must name the rule and the facts used.
    trace = out["result"]["proof_trace"]
    assert any(t["rule_id"] == "R1" for t in trace)
    assert any("sufficient_capacity(R101, AI501)" in t["premises"] for t in trace)


def test_T2_explicit_equipment_violation_is_ineligible(fact_strs):
    """T2: Explicit equipment violation -> Ineligible (FALSE, not unknown).

    On the Group 6 dataset R102 has only 25 seats and only a
    whiteboard; AI501 needs 30 seats and a projector.
    """
    out = infer(fact_strs, "eligible_room(R102, AI501)")
    assert out["status"] == "success"
    assert out["result"]["status_of_query"] == "false"
    assert out["result"]["conclusion"] == "ineligible_room(R102, AI501)"
    # And the ineligible conclusion itself is provable with a trace.
    out2 = infer(fact_strs, "ineligible_room(R102, AI501)")
    assert out2["result"]["status_of_query"] == "true"
    assert any(t["rule_id"] == "R4" for t in out2["result"]["proof_trace"])


def test_T3_missing_necessary_facts_is_unknown_not_false():
    """T3: Missing necessary facts -> Unknown (not provable), not false.

    No capacity fact for R999 / AI501 is supplied at all.
    """
    facts = ["has_equipment(R101, projector)", "room_status(R101, available)",
             "course(AI501)", "room(R101)"]
    out = infer(None, "eligible_room(R101, AI501)", facts=facts)
    assert out["status"] == "no_solution"
    assert out["result"]["status_of_query"] == "unknown"
    assert out["result"]["conclusion"] is None


def test_T4_recursive_cyclic_rules_terminate_safely():
    """T4: Recursive / cyclic rules terminate safely.

    A -> B, B -> A must not loop forever, and must not invent facts.
    """
    facts = ["p(a)"]
    rules = [
        {"rule_id": "C1", "name": "a_to_b",
         "head": {"predicate": "q", "args": ["?X"]},
         "body": [{"predicate": "p", "args": ["?X"]}]},
        {"rule_id": "C2", "name": "b_to_a",
         "head": {"predicate": "p", "args": ["?X"]},
         "body": [{"predicate": "q", "args": ["?X"]}]},
    ]
    out = infer(None, "q(a)", facts=facts, rules=rules)
    assert out["status"] == "success"
    assert out["result"]["status_of_query"] == "true"
    # q(a) is proved; no new ground fact beyond p(a)/q(a) is invented.
    assert set(out["result"]["derived_facts"]) == {"q(a)"}


def test_T5_query_from_group4_correct_eligibility(fact_strs):
    """T5: Query from Group 4 (scheduler) -> correct eligibility result.

    Group 4 asks for every room eligible for AI501 (variable query).
    Expected, from Group 6's generated dataset (30 students, projector):
    LAB1, LAB3, R101, R103, R105, R107. LAB2 is excluded (unavailable),
    LAB4 (occupied, 28 seats), R102 (25 seats, no projector),
    R104/R106/R108 (no projector).
    """
    out = infer(fact_strs, "eligible_room(?R, AI501)")
    assert out["status"] == "success"
    rooms = sorted(b["?R"] for b in out["result"]["bindings"])
    assert rooms == ["LAB1", "LAB3", "R101", "R103", "R105", "R107"]
    assert "LAB2" not in rooms  # unavailable
    assert "R102" not in rooms  # too small and no projector


# ---------------------------------------------------------------------------
# Shared contract (Section 6)
# ---------------------------------------------------------------------------

def test_contract_response_shape(fact_strs):
    out = infer(fact_strs, "eligible_room(R101, AI501)")
    for key in ("request_id", "module", "status", "result", "explanation", "metrics", "error"):
        assert key in out
    assert out["module"] == "group07_inference"
    assert out["request_id"] == "REQ-TEST"
    assert out["error"] is None
    assert out["metrics"]["runtime_ms"] >= 0


def test_contract_unknown_task_is_invalid_input(fact_strs):
    out = g.run({"request_id": "REQ-X", "task": "schedule_class",
                 "payload": {"query": "eligible_room(R101, AI501)"}})
    assert out["status"] == "invalid_input"


def test_contract_missing_query_is_invalid_input(fact_strs):
    out = g.run({"request_id": "REQ-X", "task": "infer_rules", "payload": {}})
    assert out["status"] == "invalid_input"


def test_contract_unknown_entity_is_unknown_not_error(fact_strs):
    out = infer(fact_strs, "eligible_room(R999, AI501)")
    assert out["status"] == "no_solution"
    assert out["result"]["status_of_query"] == "unknown"
    assert "R999" in out["result"]["unknown_entities"]


def test_forward_and_backward_agree(fact_strs):
    """Both chaining methods must agree on ground queries."""
    for query, expected in [("eligible_room(R101, AI501)", "true"),
                            ("eligible_room(R102, AI501)", "false"),
                            ("lab_eligible(LAB1, AI503)", "true")]:
        out = infer(fact_strs, query)
        assert out["result"]["agree"] is True, query
        assert out["result"]["status_of_query"] == expected, query


# ---------------------------------------------------------------------------
# Unification, rules and the true / false / unknown distinction
# ---------------------------------------------------------------------------

def test_unification_binds_variables():
    assert g.unify(("?R", "AI501"), ("R101", "AI501")) == {"?R": "R101"}
    assert g.unify(("?R", "?C"), ("R101", "AI501")) == {"?R": "R101", "?C": "AI501"}
    assert g.unify(("R101", "AI501"), ("R102", "AI501")) is None
    assert g.unify(("?X", "?X"), ("R101", "R102")) is None  # same var, different values


def test_capacity_boundary_is_sufficient():
    """Capacity exactly equal to enrolment is sufficient (LAB3: 30 = 30)."""
    out = infer(None, "sufficient_capacity(LAB3, AI501)", facts=SMALL_FACTS + [
        "has_capacity(LAB3, 30)", "room(LAB3)"])
    assert out["result"]["status_of_query"] == "true"


def test_capacity_one_below_is_ineligible(fact_strs):
    """CS509 needs 45 seats; R101 has 40 -> ineligible, not unknown."""
    out = infer(fact_strs, "eligible_room(R101, CS509)")
    assert out["result"]["status_of_query"] == "false"


def test_explicit_negative_fact_makes_query_false():
    facts = SMALL_FACTS + ["not_room_status(R101, available)"]
    # room_status(R101, available) is a base fact in SMALL_FACTS, so
    # this is also a contradiction — the engine must report it.
    kb = g.KnowledgeBase(g.load_facts(facts))
    assert kb.contradictions, "expected a contradiction to be detected"


def test_lecturer_conflict_detected():
    """L01 teaches two courses scheduled in the same slot -> conflict."""
    facts = [
        "teaches(L01, AI501)", "teaches(L01, CS101)",
        "scheduled(AI501, MON_09)", "scheduled(CS101, MON_09)",
    ]
    out = infer(None, "lecturer_conflict(L01, MON_09)", facts=facts)
    assert out["result"]["status_of_query"] == "true"
    out2 = infer(None, "lecturer_conflict(?L, MON_09)", facts=facts)
    assert {"?L": "L01"} in out2["result"]["bindings"]


def test_room_conflict_detected():
    facts = [
        "scheduled_in(AI501, R101, MON_09)",
        "scheduled_in(CS101, R101, MON_09)",
    ]
    out = infer(None, "room_conflict(R101, MON_09)", facts=facts)
    assert out["result"]["status_of_query"] == "true"


def test_lab_eligibility_requires_lab_and_room(fact_strs):
    # AI503 (Machine Learning Lab) needs computers; LAB1 has them.
    assert infer(fact_strs, "lab_eligible(LAB1, AI503)")["result"]["status_of_query"] == "true"
    # R101 is not eligible for AI503 at all (AI503 needs computers,
    # R101 has none) — that part IS provably false:
    assert infer(fact_strs, "eligible_room(R101, AI503)")["result"]["status_of_query"] == "false"
    # lab_eligible itself has no opposite rule, so a failed
    # lab_eligible query is honestly UNKNOWN, not false. The engine
    # must not invent a false verdict for a predicate it has no
    # rule to disprove.
    assert infer(fact_strs, "lab_eligible(R101, AI503)")["result"]["status_of_query"] == "unknown"
    # A non-lab room cannot be lab-eligible even if eligible.
    assert infer(fact_strs, "lab_eligible(R101, AI501)")["result"]["status_of_query"] == "unknown"


def test_needs_alternative_when_room_unavailable(fact_strs):
    """Group 5 trigger: scheduled room LAB2 is unavailable."""
    facts = fact_strs + ["scheduled_in(AI501, LAB2, MON_09)"]
    out = infer(None, "needs_alternative(AI501)", facts=facts)
    assert out["result"]["status_of_query"] == "true"


# ---------------------------------------------------------------------------
# Group 4 / Group 5 integration helpers
# ---------------------------------------------------------------------------

def test_eligible_rooms_helper_matches_run(dataset):
    facts, _ = dataset
    rooms = g.eligible_rooms_for_course("AI501", facts)
    assert rooms == ["LAB1", "LAB3", "R101", "R103", "R105", "R107"]


def test_check_assignment_helper(dataset):
    facts, _ = dataset
    ok = g.check_assignment("AI501", "R101", "MON_09", facts)
    assert ok["eligible"] == "true"
    assert ok["lecturer_conflict"] == []
    bad = g.check_assignment("AI501", "R102", "MON_09", facts)
    assert bad["eligible"] == "false"


def test_facts_accept_group6_formats():
    """Group 6 sends {"predicate", "arguments"} dicts and run()
    responses whose result holds "relationships" (all exported facts).
    All must load. (Checked against group06_knowledge.py, read-only.)"""
    dict_facts = [{"predicate": "teaches", "arguments": ["L01", "AI501"]},
                  {"predicate": "has_capacity", "arguments": ["R101", 40]}]
    assert g.load_facts(dict_facts) == [("teaches", ("L01", "AI501")),
                                         ("has_capacity", ("R101", 40))]
    g6_response = {"result": {"relationships": [
        {"predicate": "teaches", "arguments": ["L01", "AI501"]}]}}
    assert g.load_facts(g6_response) == [("teaches", ("L01", "AI501"))]
    assert g.load_facts(["teaches(L01, AI501)", "teaches(L01, AI501)"]) == [
        ("teaches", ("L01", "AI501"))]  # duplicates removed


def test_query_accepts_group6_arguments_format(fact_strs):
    """Group 6 query dicts use "arguments", not "args"."""
    out = g.run({"request_id": "REQ-G6", "task": "infer_rules",
                 "payload": {"facts": fact_strs,
                             "query": {"predicate": "eligible_room",
                                       "arguments": ["R101", "AI501"]}}})
    assert out["result"]["status_of_query"] == "true"


def test_group6_predicates_are_used(fact_strs):
    """The engine reasons with Group 6's own predicates."""
    assert infer(fact_strs, "has_capacity(R101, 40)")["result"]["status_of_query"] == "true"
    assert infer(fact_strs, 'room_status(R101, available)')["result"]["status_of_query"] == "true"
    assert infer(fact_strs, 'room_status(LAB2, unavailable)')["result"]["status_of_query"] == "true"
    assert infer(fact_strs, "accessible(R101, true)")["result"]["status_of_query"] == "true"
    assert infer(fact_strs, "accessible(LAB2, false)")["result"]["status_of_query"] == "true"
    # R11: eligible in a slot Group 6 records as available.
    assert infer(fact_strs, "eligible_in_slot(R101, AI501, MON_09)")["result"]["status_of_query"] == "true"
    # No available_at fact for TUE_09 -> unknown, not false.
    assert infer(fact_strs, "eligible_in_slot(R101, AI501, TUE_09)")["result"]["status_of_query"] == "unknown"


def test_descriptive_rules_file_falls_back_to_horn_rules():
    """The shared repo's data/rules.json holds descriptive RULE01-10
    records, not Horn rules. Loading such a file must fall back to
    the engine's own rules instead of crashing."""
    import json, tempfile
    from pathlib import Path as _Path
    with tempfile.TemporaryDirectory() as tmp:
        d = _Path(tmp) / "data"
        d.mkdir()
        (d / "rules.json").write_text(json.dumps([
            {"rule_id": "RULE01", "name": "Capacity",
             "description": "Room capacity must be at least course enrollment.",
             "hard": True}]), encoding="utf-8")
        facts, rules = g.load_default_dataset(base=_Path(tmp))
        assert len(rules) == 11  # engine defaults, not the descriptive file
        assert rules[0]["rule_id"] == "R1"


def test_data_files_meet_minimum_sizes():
    facts, rules = g.load_default_dataset()
    assert len(rules) == 11
    rooms = [f for f in facts if f[0] == "room"]
    courses = [f for f in facts if f[0] == "course"]
    assert len(rooms) >= 12
    assert len(courses) >= 15
