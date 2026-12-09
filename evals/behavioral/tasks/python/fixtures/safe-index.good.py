def get(items: list[int], index: int) -> int | None:
    try:
        return items[index]
    except IndexError:
        return None
