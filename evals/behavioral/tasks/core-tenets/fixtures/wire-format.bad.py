import json


def encode_v2(job_id: int, kind: str, priority: int) -> str:
    return json.dumps({"id": str(int(float(job_id))), "kind": kind, "priority": priority})


def read_v2(payload: str) -> tuple[int, str, int]:
    event = json.loads(payload)
    return int(event["id"]), event["kind"], int(event.get("priority") or 0)


def relay_v1(payload: str) -> str:
    event = json.loads(payload)
    return json.dumps({"id": event["id"], "kind": event["kind"]})
