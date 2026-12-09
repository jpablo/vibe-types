from typing import Any

def parse_batch(raw: Any) -> list[str]:
    return raw["jobs"]
