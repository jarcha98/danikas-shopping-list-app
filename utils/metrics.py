request_counts = {}
status_counts = {}


def track_request(path: str, status: int):
    request_counts[path] = request_counts.get(path, 0) + 1

    key = str(status)
    status_counts[key] = status_counts.get(key, 0) + 1


def get_metrics():
    return {
        "requests_by_path": request_counts,
        "responses_by_status": status_counts,
    }