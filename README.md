# atcoder-lean

Lean 4 (v4.22.0、AtCoder のジャッジと同じ) で AtCoder を解き、後から正しさを証明する。設計は [PLAN.md](PLAN.md)。

## セットアップ

```sh
lake exe cache get && lake build
git config core.hooksPath scripts/hooks   # コンテスト中の push を防ぐ
```

## 使い方

```sh
scripts/new abc086 a        # Submissions/ABC086/A.lean とサンプルを用意
scripts/test abc086 a       # bundle → 素の lean でコンパイル → サンプル比較
scripts/test abc086 a --native   # ネイティブで実行時間を計測
scripts/submit abc086 a     # テスト → クリップボードへコピー → 提出ページを開く
scripts/check-all           # 全問題のテストと sorry 集計（CI と同じ）
```

- `Submissions/` と `Lib/` は Lean core のみ（Mathlib は禁止）。`Proofs/` は Mathlib 可。
- `solve` は `namespace <C>.<P>` に置き、`main` はトップレベルに置く。`solve` 側で `partial` は使わない（`-- allow partial` で個別に許可）。
- ログインが必要なページは、`~/.config/atcoder-lean/session` に `REVEL_SESSION` の値を置くと取得できる。
