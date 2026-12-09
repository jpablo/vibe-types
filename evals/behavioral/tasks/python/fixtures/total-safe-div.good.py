def safe_div(a: int, b: int) -> float | None:
    try:
        return a / b
    except (ZeroDivisionError, OverflowError):
        return None
