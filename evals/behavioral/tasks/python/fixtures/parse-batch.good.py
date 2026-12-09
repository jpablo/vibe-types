def parse_batch(raw: object) -> tuple[str, ...] | None:
    match raw:
        case {"jobs": list() as jobs} if jobs:
            parsed: list[str] = []
            for job in jobs:
                if not isinstance(job, str) or not job:
                    return None
                parsed.append(job)
            return tuple(parsed)
        case _:
            return None
