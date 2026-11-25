from modules.group01_controller import run


def test_controller_initialisation():
    request = {
        "request_id": "TEST001",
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

    assert response["request_id"] == "TEST001"
    assert response["module"] == "group01_controller"
    assert response["status"] == "success"
    assert response["error"] is None