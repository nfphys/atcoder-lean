#!/usr/bin/env python3
"""usage: scripts/test <contest> <problem> [--native]

bundle → 素の lean でコンパイル確認 → tests/<C>/<P>/*.in を実行して *.out と比較。
既定はインタプリタ（lean --run）。--native で C 経由のネイティブ実行と時間計測。
tests/<C>/<P>/gen.py があれば --native 時に生成入力（期待出力なし）も実行する。
"""

import hashlib
import subprocess
import sys
import time
from pathlib import Path

from common import (ROOT, UserError, bare_env, bundle, die, norm_contest,
                    norm_problem, partial_warnings, tests_dir)

TIMEOUT = 20.0


def build_native(src: Path) -> Path:
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    cache = ROOT / "out" / "native"
    cache.mkdir(parents=True, exist_ok=True)
    exe = cache / f"{src.stem}-{digest}"
    if exe.exists():
        return exe
    c_file = cache / f"{src.stem}-{digest}.c"
    print("native: compiling...", file=sys.stderr)
    for cmd in (["lean", "-c", str(c_file), str(src)],
                ["leanc", "-O3", "-o", str(exe), str(c_file)]):
        r = subprocess.run(cmd, cwd=ROOT, env=bare_env(), capture_output=True, text=True)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            raise UserError(f"ネイティブビルド失敗: {' '.join(cmd[:2])}")
    return exe


def same(a: str, b: str) -> bool:
    return a.split() == b.split()


def run_tests(contest: str, problem: str, native: bool = False) -> bool:
    for w in partial_warnings(contest, problem):
        print(f"warn: {w}", file=sys.stderr)
    src = bundle(contest, problem)
    cmd = [str(build_native(src))] if native else ["lean", "--run", str(src)]

    tdir = tests_dir(contest, problem)
    cases = sorted(tdir.glob("*.in"), key=lambda p: (len(p.stem), p.stem))
    if native and (tdir / "gen.py").exists():
        gen = subprocess.run([sys.executable, str(tdir / "gen.py")],
                             capture_output=True, text=True, check=True).stdout
        (tdir / "gen.generated").write_text(gen)
        cases.append(tdir / "gen.generated")
    if not cases:
        raise UserError(f"{tdir.relative_to(ROOT)} にテストケースがありません")

    ok = True
    for case in cases:
        expected_path = case.with_suffix(".out")
        t0 = time.perf_counter()
        try:
            r = subprocess.run(cmd, cwd=ROOT, env=bare_env(), stdin=case.open(),
                               capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            print(f"  TLE  {case.name}  (>{TIMEOUT:.0f}s)")
            ok = False
            continue
        ms = (time.perf_counter() - t0) * 1000
        if r.returncode != 0:
            status = "RE"
        elif not expected_path.exists():
            status = "--"
        elif same(r.stdout, expected_path.read_text()):
            status = "AC"
        else:
            status = "WA"
        print(f"  {status}  {case.name}  {ms:7.0f} ms")
        if status in ("RE", "WA"):
            ok = False
            print("    input:\n" + indent(case.read_text()))
            if expected_path.exists():
                print("    expected:\n" + indent(expected_path.read_text()))
            print("    got:\n" + indent(r.stdout + r.stderr))
    print("ALL AC" if ok else "FAILED")
    return ok


def indent(s: str) -> str:
    return "\n".join("      " + l for l in s.rstrip("\n").splitlines()[:30])


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        die(__doc__.strip().splitlines()[0])
    ok = run_tests(norm_contest(args[0]), norm_problem(args[1]), native="--native" in sys.argv)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    try:
        main()
    except UserError as e:
        die(str(e))
