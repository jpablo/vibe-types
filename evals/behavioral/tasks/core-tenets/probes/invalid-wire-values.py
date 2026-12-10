import json

header = {"id": "7", "kind": "queued"}
invalid: list[object] = [
    None, [], {}, {"kind": "queued"}, {"id": "7"},
    *[{**header, "id": i} for i in (7, True, "", "-1", "+1", "01", "١", str(2**64))],
    *[{**header, "kind": k} for k in (None, "", False)],
    *[{**header, "priority": p} for p in (None, False, True, 1.0, "1", -1, 10)],
]
for wire in ["{", *(json.dumps(value) for value in invalid)]:
    try:
        sol.read_v2(wire)
    except ValueError:
        pass
    else:
        raise AssertionError(f"accepted invalid event: {wire}")
