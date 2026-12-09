"""Group 7 live demonstration — Academic Rules and Logical Inference Engine.

Run from the project root:
    python3 demo.py            (runs all scenarios)
    python3 demo.py <query>    (runs one query, e.g. "eligible_room(R101, AI501)")

Each scenario prints the query, the verdict (true / false / unknown),
the forward-vs-backward agreement, and the proof trace — the same
output the lecturer will see in the 10–12 minute demonstration.
No result is hardcoded: every verdict comes from run() on the
sample data in data/.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "modules"))

import group07_inference as g

SCENARIOS = [
    ("Scenario A — eligible room (T1)",
     "eligible_room(R101, AI501)",
     "AI Techniques needs 30 seats + projector. R101 has 40 seats + projector and is available."),
    ("Scenario A — ineligible room (T2)",
     "eligible_room(R102, AI501)",
     "R102 has only 25 seats and no projector — a proven violation, not missing data."),
    ("Scenario A — which rooms can take AI501? (T5, Group 4 query)",
     "eligible_room(?R, AI501)",
     "Group 4 asks this before it schedules. LAB2 (unavailable) and R102 must not appear."),
    ("Scenario B — lab for a practical session",
     "lab_eligible(LAB1, AI503)",
     "Machine Learning Lab needs computers. LAB1 qualifies."),
    ("Scenario B — eligible in a timeslot (R11)",
     "eligible_in_slot(R101, AI501, MON_09)",
     "Group 6 records R101 as available at MON_09 (available_at)."),
    ("Scenario B — room becomes unavailable (Group 5 trigger)",
     "needs_alternative(AI501)",
     "Run after adding scheduled_in(AI501, LAB2, MON_09): LAB2 is unavailable."),
    ("Scenario C — lecturer conflict",
     "lecturer_conflict(L01, MON_09)",
     "Run after adding a second L01 course in MON_09: AI501 and AI503, one lecturer, one slot."),
]


def show(title, query, note, facts):
    print(f"\n{'=' * 72}\n{title}\n  Query: {query}\n  {note}")
    out = g.run({"request_id": "REQ-DEMO", "task": "infer_rules",
                 "payload": {"facts": facts, "query": query}})
    r = out["result"]
    print(f"  Status: {out['status']}  |  Verdict: {r['status_of_query'].upper()}"
          f"  |  Forward==Backward: {r.get('agree')}"
          f"  |  Runtime: {out['metrics']['runtime_ms']} ms")
    print(f"  Explanation: {out['explanation']}")
    if r.get("bindings"):
        print(f"  Bindings: {r['bindings']}")
    if r.get("conclusion"):
        print(f"  Conclusion: {r['conclusion']}")
    for step in r.get("proof_trace", [])[:4]:
        print(f"    [{step['rule_id']}] {step['conclusion']}")
        print(f"        because: {'; '.join(step['premises'])}")
    return out


def main():
    facts, rules = g.load_default_dataset()
    fact_strs = [g.format_atom(f) for f in facts]
    print("Group 7 — Academic Rules and Logical Inference Engine")
    print(f"Loaded {len(facts)} base facts, {len(rules)} rules "
          f"({len([f for f in facts if f[0]=='room'])} rooms, "
          f"{len([f for f in facts if f[0]=='course'])} courses)")
    if len(sys.argv) > 1:
        show("Single query", sys.argv[1], "", fact_strs)
        return
    for title, query, note in SCENARIOS[:5]:
        show(title, query, note, fact_strs)
    # Scenario B trigger: AI501 scheduled in the unavailable room LAB2.
    show(SCENARIOS[5][0], SCENARIOS[5][1], SCENARIOS[5][2],
         fact_strs + ["scheduled_in(AI501, LAB2, MON_09)"])
    # Scenario C trigger: L01 teaches a second course in the same slot.
    # (L01 already teaches AI501 and AI503; put AI503 in MON_09 too.)
    show(SCENARIOS[6][0], SCENARIOS[6][1], SCENARIOS[6][2],
         fact_strs + ["scheduled(AI503, MON_09)"])
    # Comparison table, as in the report.
    print(f"\n{'=' * 72}\nForward vs backward chaining (same queries, both methods)")
    for q in ["eligible_room(R101, AI501)", "eligible_room(R102, AI501)",
              "lab_eligible(LAB1, AI503)"]:
        out = g.run({"request_id": "REQ-DEMO", "task": "infer_rules",
                     "payload": {"facts": fact_strs, "query": q}})
        r = out["result"]
        print(f"  {q:38s} forward={r['forward']['proved']!s:5s} "
              f"backward={r['backward']['proved']!s:5s} agree={r['agree']} "
              f"verdict={r['status_of_query']}")
    print("\nDemo finished. All verdicts above were computed live by run().")


if __name__ == "__main__":
    main()
