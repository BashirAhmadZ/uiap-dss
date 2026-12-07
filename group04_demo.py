"""Compare both Group 4 solvers through the shared controller."""

import json
from pathlib import Path

from modules.group01_controller import run
from modules.group04_scheduler import validate_timetable


def main():
    dataset = Path(__file__).resolve().parent / "data" / "group04_demo.json"
    request = json.loads(dataset.read_text(encoding="utf-8"))
    results = []
    for algorithm in ("basic", "mrv_forward_checking"):
        request["payload"]["algorithm"] = algorithm
        result = run(request)
        if result["status"] != "success":
            raise SystemExit(json.dumps(result, indent=2))
        violations = validate_timetable(request["payload"], result["result"]["assignments"])
        if violations:
            raise SystemExit("\n".join(violations))
        results.append(result)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
