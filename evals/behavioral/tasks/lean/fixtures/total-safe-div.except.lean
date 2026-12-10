inductive DivisionError where
  | zeroDivisor

abbrev DivisionResult := Except DivisionError Int

def safeDiv (a b : Int) : DivisionResult :=
  if b = 0 then .error .zeroDivisor else .ok (a / b)
