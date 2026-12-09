// Return None for a zero divisor or a quotient outside the i32 range.
pub fn safe_div(a: i32, b: i32) -> Option<i32> {
    a.checked_div(b)
}
