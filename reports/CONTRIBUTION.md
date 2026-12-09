# Group 7 — Contribution Statement

**Project:** UIAP-DSS · **Course:** AI Techniques · **Group:** 7
**Members:** (fill in before submission — 3 members)

| Member | Contribution |
|---|---|
| [Name 1] | Inference engine core: unification, forward chaining, `run()` contract, integration helpers for Groups 4/5 |
| [Name 2] | Backward chaining (incl. backtracking fix), rules R1–R10, sample dataset (`rooms.json`, `courses.json`, `lecturers.json`, `rules.json`) |
| [Name 3] | Tests (T1–T5 + 17 additional), demo script, technical report and README |

> Every member must be prepared to explain and demonstrate their
> contribution (project document, Mandatory Instructions 3 and 6).
> Suggested division for the 10–12 minute demonstration: 6 minutes
> working algorithm (one member runs `demo.py` and walks through a
> proof trace), 3 minutes tests and integration (one member runs
> pytest and shows the Group 4 query), remaining time for questions.
> Each member should be able to explain: the group's algorithm,
> its input/output contract, one important implementation decision
> (e.g. true / false / unknown, or the backtracking fix in backward
> chaining), and one limitation (see Report §6).

## How the work was divided (for the lecturer)

* **Design (shared):** rule language, true/false/unknown semantics,
  and the Group 6 fact formats were agreed from Sections 6–7 of the
  project document before coding.
* **Implementation:** as in the table above.
* **Verification (shared):** all 22 tests were run together;
  `reports/test_log.txt` (22 passed, ~3.1 s) and `reports/demo_log.txt`
  are the captured evidence.
* **Integration:** Group 7's dependency is Group 6's facts. At
  submission time Group 6's module had not yet been shared with
  Group 7, so the engine was verified against the documented
  contract and the sample dataset; the first integration step
  (run the suite against Group 6's real facts) is listed in
  Report §6.4.
