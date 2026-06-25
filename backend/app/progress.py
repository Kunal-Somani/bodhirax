_events: dict[int, list[dict]] = {}


def push(run_id: int, event: dict) -> None:
    _events.setdefault(run_id, []).append(event)


def get_events(run_id: int) -> list[dict]:
    return _events.get(run_id, [])


def clear(run_id: int) -> None:
    _events.pop(run_id, None)
