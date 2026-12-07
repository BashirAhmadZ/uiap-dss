"""
Group 1 - Intelligent Agent Controller

Responsible for goal-based task selection,
request validation, state management,
and coordination of AI modules.
"""


def run(input_data: dict) -> dict:
    if input_data.get("task") == "schedule_class":
        from modules.group04_scheduler import run as schedule_class

        return schedule_class(input_data)

    request_id = input_data.get("request_id")

    return {
        "request_id": request_id,
        "module": "group01_controller",
        "status": "success",
        "result": {
            "message": "Controller initialised successfully."
        },
        "explanation": "Controller connectivity test only.",
        "metrics": {},
        "error": None
    }
