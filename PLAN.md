# atcoder-lean 計画

Lean 4 で AtCoder を解く。**提出して AC が主軸、正しさの証明は後付け。**

## 決定事項

| # | 論点 | 決定 |
|---|---|---|
| Q1 | 目的 | 提出して AC を主軸にし、証明は後付け |
| Q2 | Mathlib | 提出用（`Submissions/`, `Lib/`）は Lean core のみ。証明用（`Proofs/`）は Mathlib 可 |
| Q3 | 構成 | 1 lake プロジェクト、`~/ghq/github.com/nfphys/atcoder-lean` |
| Q4/Q5 | 提出物 | `Lib/*` を import → `scripts/bundle` で 1 ファイルに展開 |
| Q6/Q7 | 提出 | 自動提出なし。`scripts/submit` は bundle 済みを `pbcopy` し、提出ページを開く（提出ボタンにも Turnstile がある） |
| Q8/Q9 | バージョン | プロジェクト全体を **Lean v4.22.0**（ジャッジと同じ）に固定。Mathlib もそれに合わせたタグ |
| Q10 | 証明可能性 | `solve` 系では `partial` を原則禁止（警告。`-- allow partial` で個別に許可）。`main` と `Lib/IO` は許可 |
| Q10 | 証明の形 | `Proofs/<C>/<P>.lean` に素朴な `spec` を書き、`solve_correct : ∀ x, Valid x → solve x = spec x` を示す。`sorry` は許可し、集計する |
| Q11 | 入力 | `Lib.IO.Scanner`：stdin を一括で読み、`String.Pos` を進める。値を手で受け渡す（`let (n, sc) := sc.nat`） |
| Q12 | 実行 | `scripts/test` の既定はインタプリタ（`lean --run`）。`--native` で `lean -c` → `leanc` を使い、時間を計測（ハッシュでキャッシュ） |
| Q13 | サンプル取得 | 標準ライブラリのみの自前 Python スクレイパー。`~/.config/atcoder-lean/session`（`REVEL_SESSION`）があれば付けて GET。失敗したら手で貼るようにフォールバック |
| Q14 | 公開 | GitHub に public。`pre-push` フックでコンテスト終了前の push を拒否。CI では build・Mathlib 禁止チェック・bundle とサンプルのテストを行う（`sorry` の数は表示のみ） |

## ディレクトリ構成

```
atcoder-lean/
├── lakefile.toml        # require mathlib @ v4.22.0
├── lean-toolchain       # leanprover/lean4:v4.22.0
├── Lib/                 # 自作ライブラリ（core のみ。namespace Lib.Xxx で包む）
├── Submissions/<C>/<P>.lean
│     namespace <C>.<P> … solve … end   +   トップレベルの def main
├── Proofs/<C>/<P>.lean  # import Submissions.<C>.<P> と Mathlib
├── tests/<C>/<P>/{n.in,n.out,gen.py?}
├── out/                 # bundle 結果（gitignore）
└── scripts/             # new / bundle / test / submit（Python）
```

- 全問題を import するルートモジュール（`Submissions.lean`）は作らない（`main` が衝突するため）。lakefile では `globs` を使う。

## フェーズ1（最小の流れを通す）
1. [x] lake プロジェクトを作り、v4.22.0 + Mathlib を入れて `cache get` と `build` が通ることを確認
2. [x] `Lib/IO.lean`（Scanner）
3. [x] `scripts/new`（テンプレート生成とサンプル取得）
4. [x] `scripts/bundle`（import 展開と素の `lean` でのコンパイル確認）
5. [x] `scripts/test`（インタプリタ）と `scripts/submit`（pbcopy してページを開く）
6. [x] ABC086 A で実際に提出して AC を取る（提出 #81108532、2〜3 ms）
7. [x] その問題の `solve_correct` を `sorry` なしで証明

## フェーズ2
- [x] `scripts/test --native`
- [x] `partial` の警告と `sorry` の集計（`scripts/check-all`）
- [x] `pre-push` フックと GitHub Actions（ワークフローは作成済み、GitHub リポジトリは未作成）
- `Lib/` の拡充（必要になってから）

## 未確認事項
- ジャッジのコンパイルコマンドと最適化フラグ
- ~~Mathlib に `v4.22.0` タグがあるか~~ → あり
- コンテスト中の問題ページにログインが必要か
