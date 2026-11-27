import Lib.IO

namespace ABC086.A

/-- `a * b` が偶数なら `"Even"`、奇数なら `"Odd"`。 -/
def solve (a b : Nat) : String :=
  if a % 2 == 0 || b % 2 == 0 then "Even" else "Odd"

end ABC086.A

open Lib.IO in
def main : IO Unit := do
  let sc ← Scanner.ofStdin
  let (a, sc) := sc.nat
  let (b, _) := sc.nat
  IO.println (ABC086.A.solve a b)
