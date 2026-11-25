import json

from modules.group01_controller import run


def main():
    print("=" * 55)
    print("University Intelligent Academic Planning System")
    print("Group 1 - Intelligent Agent Controller")
    print("=" * 55)

    request = {
        "request_id": "REQ001",
        "task": "find_route",
        "payload": {
            "start": "Gate",
            "goal": "Library",
            "algorithm": "astar",
            "blocked_edges": []
        },
        "context": {
            "dataset_version": "1.0",
            "simulation": True
        }
    }

    response = run(request)

    print("\nController response:")
    print(json.dumps(response, indent=4))


if __name__ == "__main__":
    main()