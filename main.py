import json

from shared.loader import (
    load_environment,
    get_course,
    get_available_rooms,
    DataLoadingError
)

from shared.validation import validate_environment
from modules.group01_controller import run


def display_environment_summary(environment):
    print("\nUniversity Environment Summary")
    print("-" * 50)

    print(f"Classrooms: {len(environment['rooms'])}")
    print(f"Courses: {len(environment['courses'])}")
    print(f"Lecturers: {len(environment['lecturers'])}")
    print(f"Requests: {len(environment['requests'])}")
    print(f"Timeslots: {len(environment['timeslots'])}")
    print(f"Academic rules: {len(environment['rules'])}")

    print(
        f"Campus locations: "
        f"{len(environment['campus_graph']['nodes'])}"
    )

    print(
        f"Room observations: "
        f"{len(environment['observations'])}"
    )

    print(
        f"Dataset version: "
        f"{environment['metadata']['dataset_version']}"
    )

    available_rooms = get_available_rooms(environment)

    print(f"Available rooms: {len(available_rooms)}")


def main():
    print("=" * 55)
    print("University Intelligent Academic Planning System")
    print("Group 1 - Intelligent Agent Controller")
    print("=" * 55)

    # Load university environment.
    try:
        environment = load_environment()

    except DataLoadingError as error:
        print(f"Data loading failed: {error}")
        return

    print("\nUniversity dataset loaded.")

    # Validate university environment.
    errors = validate_environment(environment)

    if errors:
        print("\nDataset validation failed:")

        for error in errors:
            print(f"- {error}")

        return

    print("Dataset validation successful.")

    # Display statistics.
    display_environment_summary(environment)

    # Demonstrate course retrieval.
    course = get_course("AI501", environment)

    print("\nExample course:")
    print(json.dumps(course, indent=4))

    # Test controller connectivity.
    request = {
        "request_id": "REQ_DEMO_001",
        "task": "find_route",
        "payload": {
            "start": "Gate",
            "goal": "Library",
            "algorithm": "astar",
            "blocked_edges": []
        },
        "context": {
            "dataset_version": environment["metadata"][
                "dataset_version"
            ],
            "simulation": True
        }
    }

    response = run(request)

    print("\nController connectivity test:")
    print(json.dumps(response, indent=4))


if __name__ == "__main__":
    main()