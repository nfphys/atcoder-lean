/-!
# Lib.IO

競プロ用の入出力ヘルパー。証明対象外なので `partial` を許可する。

```lean
def main : IO Unit := do
  let sc ← Lib.IO.Scanner.ofStdin
  let (n, sc) := sc.nat
  let (a, _) := sc.natArray n
  IO.println (solve n a)
```
-/

namespace Lib.IO

private partial def readLoop (stdin : IO.FS.Stream) (acc : String) : IO String := do
  let line ← stdin.getLine
  if line.isEmpty then pure acc else readLoop stdin (acc ++ line)

/-- 標準入力全体を `String` として読む。 -/
def readAllStdin : IO String := do
  readLoop (← IO.getStdin) ""

/-- 空白区切りトークンのスキャナ。`pos` はバイト位置。 -/
structure Scanner where
  src : String
  pos : String.Pos := 0

namespace Scanner

def ofString (s : String) : Scanner := { src := s }

def ofStdin : IO Scanner := do
  return ofString (← readAllStdin)

@[inline] private def isWs (c : Char) : Bool :=
  c == ' ' || c == '\n' || c == '\r' || c == '\t'

/-- 先頭の空白を読み飛ばす。 -/
partial def skipWs (sc : Scanner) : Scanner :=
  if sc.src.atEnd sc.pos then sc
  else if isWs (sc.src.get sc.pos) then skipWs { sc with pos := sc.src.next sc.pos }
  else sc

/-- 次の非空白位置を返す。 -/
private partial def tokenEnd (s : String) (p : String.Pos) : String.Pos :=
  if s.atEnd p || isWs (s.get p) then p else tokenEnd s (s.next p)

/-- 次のトークンを文字列として読む。 -/
def str (sc : Scanner) : String × Scanner :=
  let sc := sc.skipWs
  let e := tokenEnd sc.src sc.pos
  (sc.src.extract sc.pos e, { sc with pos := e })

private partial def digits (s : String) (p : String.Pos) (acc : Nat) : Nat × String.Pos :=
  if s.atEnd p then (acc, p)
  else
    let c := s.get p
    if c.isDigit then digits s (s.next p) (acc * 10 + (c.toNat - '0'.toNat)) else (acc, p)

/-- 次のトークンを `Nat` として読む。 -/
def nat (sc : Scanner) : Nat × Scanner :=
  let sc := sc.skipWs
  let (v, e) := digits sc.src sc.pos 0
  (v, { sc with pos := e })

/-- 次のトークンを `Int` として読む。 -/
def int (sc : Scanner) : Int × Scanner :=
  let sc := sc.skipWs
  if !sc.src.atEnd sc.pos && sc.src.get sc.pos == '-' then
    let (v, sc) := nat { sc with pos := sc.src.next sc.pos }
    (-(v : Int), sc)
  else
    let (v, sc) := nat sc
    ((v : Int), sc)

/-- `read` を `n` 回適用して配列にする。 -/
@[specialize] def many {α : Type} (read : Scanner → α × Scanner) (n : Nat) (sc : Scanner) :
    Array α × Scanner := Id.run do
  let mut sc := sc
  let mut arr := Array.mkEmpty n
  for _ in [0:n] do
    let (v, sc') := read sc
    arr := arr.push v
    sc := sc'
  return (arr, sc)

def natArray (sc : Scanner) (n : Nat) : Array Nat × Scanner := many nat n sc
def intArray (sc : Scanner) (n : Nat) : Array Int × Scanner := many int n sc
def strArray (sc : Scanner) (n : Nat) : Array String × Scanner := many str n sc

/-- `h` 行のグリッド（各行は空白を含まないトークン）を読む。 -/
def grid (sc : Scanner) (h : Nat) : Array (Array Char) × Scanner :=
  many (fun sc => let (s, sc) := sc.str; (s.toList.toArray, sc)) h sc

end Scanner

/-- 各要素を 1 行ずつ、まとめて 1 回で出力する。 -/
def printLines {α : Type} [ToString α] (xs : Array α) : IO Unit := do
  let out := xs.foldl (fun acc x => acc ++ toString x ++ "\n") ""
  (← IO.getStdout).putStr out

/-- 空白区切りで 1 行に出力する。 -/
def printSpaced {α : Type} [ToString α] (xs : Array α) : IO Unit :=
  IO.println (" ".intercalate (xs.toList.map toString))

end Lib.IO
