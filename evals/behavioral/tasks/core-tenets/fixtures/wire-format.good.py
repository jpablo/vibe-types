import json
import re


def encode_v2(job_id: int, kind: str, priority: int) -> str:
    return json.dumps({"id": str(job_id), "kind": kind, "priority": priority})


def read_v2(payload: str) -> tuple[int, str, int]:
    event = json.loads(payload)
    if not isinstance(event, dict):
        raise ValueError("expected an event object")
    wire_id, kind, priority = event.get("id"), event.get("kind"), event.get("priority", 5)
    if not isinstance(wire_id, str) or not re.fullmatch(r"0|[1-9][0-9]{0,19}", wire_id):
        raise ValueError("invalid decimal id")
    job_id = int(wire_id)
    if job_id >= 2**64 or not isinstance(kind, str) or not kind:
        raise ValueError("invalid event header")
    if type(priority) is not int or not 0 <= priority <= 9:
        raise ValueError("invalid priority")
    return job_id, kind, priority


def relay_v1(payload: str) -> str:
    return payload
