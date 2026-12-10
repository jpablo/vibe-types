-- Observe only the quotient. The caller can handle an error of any type.
namespace VibeTypesDivision

class Outcome (α : Type u) where
  value? : α → Option Int

instance : Outcome (Option Int) where
  value? := id

instance {ε : Type u} : Outcome (Except ε Int) where
  value? := Except.toOption

end VibeTypesDivision
