import Mathlib
import Submissions.ABC086.A

namespace ABC086.A

/-- 仕様：積が偶数なら "Even"。 -/
def spec (a b : ℕ) : String := if Even (a * b) then "Even" else "Odd"

theorem solve_correct (a b : ℕ) : solve a b = spec a b := by
  unfold solve spec
  rcases Nat.mod_two_eq_zero_or_one a with ha | ha <;>
  rcases Nat.mod_two_eq_zero_or_one b with hb | hb <;>
    simp [Nat.even_iff, Nat.mul_mod, ha, hb]

end ABC086.A
