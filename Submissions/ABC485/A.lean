import Lib.IO

namespace ABC485.A

def solve (a b : Int) : String :=
  if a * b > 0 then "Yes" else "No"

end ABC485.A

open Lib.IO in
def main : IO Unit := do
  let sc ← Scanner.ofStdin
  -- let (n, _) := sc.nat
  let (a, sc) := sc.int
  let (b, _) := sc.int
  IO.println (ABC485.A.solve a b)
