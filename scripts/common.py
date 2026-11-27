"""atcoder-lean スクリプト共通処理（標準ライブラリのみ）。"""

from __future__ import annotations

import html
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB_ROOTS = ("Lib",)
FORBIDDEN_IMPORTS = ("Mathlib",)
SESSION_FILE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "atcoder-lean" / "session"
USER_AGENT = "atcoder-lean-scripts/0.1"


class UserError(Exception):
    pass


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


# ---------- 名前の正規化 ----------

def norm_contest(c: str) -> str:
    """`abc086` → `ABC086`（ディレクトリと namespace に使う）。"""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", c):
        raise UserError(f"contest 名が不正です: {c}")
    return c.upper()


def norm_problem(p: str) -> str:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", p):
        raise UserError(f"problem 名が不正です: {p}")
    return p[0].upper() + p[1:].lower()


def submission_path(contest: str, problem: str) -> Path:
    return ROOT / "Submissions" / contest / f"{problem}.lean"


def tests_dir(contest: str, problem: str) -> Path:
    return ROOT / "tests" / contest / problem


def out_path(contest: str, problem: str) -> Path:
    return ROOT / "out" / f"{contest}_{problem}.lean"


def contest_url(contest: str) -> str:
    return f"https://atcoder.jp/contests/{contest.lower()}"


# ---------- HTTP ----------

def fetch(url: str) -> str:
    headers = {"User-Agent": USER_AGENT}
    if SESSION_FILE.exists():
        token = SESSION_FILE.read_text().strip()
        if token:
            headers["Cookie"] = f"REVEL_SESSION={token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as res:
        final = res.geturl()
        body = res.read().decode("utf-8")
    if "/login" in final:
        raise UserError(f"ログインが必要です（{url}）。{SESSION_FILE} に REVEL_SESSION を置いてください")
    return body


def task_screen_name(contest: str, problem: str) -> str:
    """問題一覧から `A` → `abc086_a` のような task id を引く。"""
    page = fetch(f"{contest_url(contest)}/tasks")
    pat = re.compile(
        r'<a href="/contests/[^/"]+/tasks/([^"]+)">\s*([^<]+?)\s*</a>'
    )
    for tid, label in pat.findall(page):
        if label.strip().lower() == problem.lower():
            return tid
    raise UserError(f"{contest} に問題 {problem} が見つかりません")


def parse_samples(page: str) -> list[tuple[str, str]]:
    """日本語セクションから (入力, 出力) の組を取り出す。"""
    m = re.search(r'<span class="lang-ja">(.*?)(<span class="lang-en">|$)', page, re.S)
    section = m.group(1) if m else page

    def grab(kind: str) -> dict[int, str]:
        pat = re.compile(
            rf"<h3>\s*{kind}\s*(\d+)\s*</h3>.*?<pre[^>]*>(.*?)</pre>", re.S
        )
        found: dict[int, str] = {}
        for num, body in pat.findall(section):
            body = re.sub(r"<[^>]+>", "", body)
            found.setdefault(int(num), html.unescape(body).replace("\r\n", "\n"))
        return found

    ins, outs = grab("入力例"), grab("出力例")
    return [(ins[k], outs[k]) for k in sorted(ins) if k in outs]


# ---------- bundle ----------

IMPORT_RE = re.compile(r"^\s*import\s+(.+?)\s*$")


def split_imports(text: str) -> tuple[list[str], str]:
    """ファイル先頭の import 群と本文に分ける。"""
    lines = text.splitlines(keepends=True)
    imports: list[str] = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        m = IMPORT_RE.match(lines[i])
        if m:
            imports.extend(m.group(1).split())
        elif s == "" or s.startswith("--"):
            pass
        else:
            break
        i += 1
    return imports, "".join(lines[i:])


def is_lib(mod: str) -> bool:
    return mod.split(".")[0] in LIB_ROOTS


def module_file(mod: str) -> Path:
    return ROOT / Path(*mod.split(".")).with_suffix(".lean")


def check_forbidden(path: Path, imports: list[str]) -> None:
    for mod in imports:
        if mod.split(".")[0] in FORBIDDEN_IMPORTS:
            raise UserError(f"{path.relative_to(ROOT)}: 提出側で {mod} は import できません")


def bundle_text(entry: Path) -> str:
    order: list[str] = []
    external: list[str] = []
    bodies: dict[str, str] = {}
    visiting: set[str] = set()

    def visit(mod: str) -> None:
        if mod in bodies:
            return
        if mod in visiting:
            raise UserError(f"import が循環しています: {mod}")
        path = module_file(mod)
        if not path.exists():
            raise UserError(f"{mod} のファイル {path} がありません")
        visiting.add(mod)
        imports, body = split_imports(path.read_text())
        check_forbidden(path, imports)
        for dep in imports:
            if is_lib(dep):
                visit(dep)
            elif dep not in external:
                external.append(dep)
        visiting.discard(mod)
        bodies[mod] = body
        order.append(mod)

    imports, body = split_imports(entry.read_text())
    check_forbidden(entry, imports)
    for dep in imports:
        if is_lib(dep):
            visit(dep)
        elif dep not in external:
            external.append(dep)

    parts: list[str] = []
    if external:
        parts.append("".join(f"import {m}\n" for m in external))
    parts.append(f"-- bundled by atcoder-lean from {entry.relative_to(ROOT)}\n")
    for mod in order:
        parts.append(f"\n-- ===== {mod} =====\n{bodies[mod].strip()}\n")
    parts.append(f"\n-- ===== main =====\n{body.strip()}\n")
    return "".join(parts)


def bare_env() -> dict[str, str]:
    """lake の LEAN_PATH を外した環境（ジャッジ同様 core のみ）。"""
    env = dict(os.environ)
    for k in ("LEAN_PATH", "LEAN_SRC_PATH"):
        env.pop(k, None)
    return env


def bundle(contest: str, problem: str, check: bool = True) -> Path:
    src = submission_path(contest, problem)
    if not src.exists():
        raise UserError(f"{src.relative_to(ROOT)} がありません（scripts/new {contest} {problem}）")
    out = out_path(contest, problem)
    out.parent.mkdir(exist_ok=True)
    text = bundle_text(src)
    if not out.exists() or out.read_text() != text:
        out.write_text(text)
    if check:
        r = subprocess.run(["lean", str(out)], cwd=ROOT, env=bare_env(),
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            raise UserError(f"bundle 結果 {out.relative_to(ROOT)} が素の lean でコンパイルできません")
    return out


# ---------- 静的チェック ----------

def partial_warnings(contest: str, problem: str) -> list[str]:
    """namespace <C>.<P> 内の `partial`（`-- allow partial` なし）を列挙。"""
    src = submission_path(contest, problem)
    ns = f"{contest}.{problem}"
    inside = False
    warns: list[str] = []
    for i, line in enumerate(src.read_text().splitlines(), 1):
        s = line.strip()
        if s == f"namespace {ns}":
            inside = True
        elif s == f"end {ns}":
            inside = False
        elif inside and re.search(r"\bpartial\b", line) and "allow partial" not in line:
            warns.append(f"{src.relative_to(ROOT)}:{i}: partial は証明できません（許可するなら `-- allow partial`）")
    return warns
