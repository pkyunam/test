r"""스냅샷 비교기 — notes/TEST_STANDARD.md 8절 3번, 결정 D-04 · D-05.

  .\.venv-new\Scripts\python.exe harness\compare.py --expected harness\expected --actual harness\results

규칙
- 기대(레거시)에 있는 키가 실제(목표)에 없거나 값이 다르면 「실패」.
- 실제에만 있는 키는 「추가」로 보고하고 실패로 보지 않는다(D-05).
- 이름이 `_keys`로 끝나는 목록은 집합으로 본다: 레거시 키가 모두 있어야 하고 새 키는 「추가」.
- 그 밖의 목록은 길이와 순서까지 같아야 한다(순서가 기능인 곳: 트리 순서, 정렬 결과).
- URL은 원문 그대로 비교한다(사본의 Site 행이 같으므로 `:8000`까지 같아야 한다, D-04).
종료 코드: 실패가 있으면 1, 없으면 0.
"""
import argparse
import json
import os
import sys

KINDS = ("data", "api")


def _short(v, n=120):
    s = json.dumps(v, ensure_ascii=False, sort_keys=True)
    return s if len(s) <= n else s[: n - 3] + "..."


def compare(exp, act, path, fails, adds):
    if isinstance(exp, dict) and isinstance(act, dict):
        for k, v in exp.items():
            p = f"{path}.{k}" if path else k
            if k not in act:
                fails.append((p, "키 없음", _short(v), "—"))
            else:
                compare(v, act[k], p, fails, adds)
        for k in act.keys() - exp.keys():
            adds.append((f"{path}.{k}" if path else k, _short(act[k])))
        return
    if isinstance(exp, list) and isinstance(act, list):
        if path.endswith("_keys"):
            missing = [k for k in exp if k not in act]
            if missing:
                fails.append((path, "키 없음", _short(missing), _short(act)))
            extra = [k for k in act if k not in exp]
            if extra:
                adds.append((path, _short(extra)))
            return
        if len(exp) != len(act):
            fails.append((path, "개수 다름", f"{len(exp)}개", f"{len(act)}개"))
            return
        for i, (e, a) in enumerate(zip(exp, act)):
            compare(e, a, f"{path}[{i}]", fails, adds)
        return
    if exp != act:
        fails.append((path, "값 다름", _short(exp), _short(act)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--expected", required=True, help="레거시 결과 폴더(harness/expected)")
    ap.add_argument("--actual", required=True, help="목표 결과 폴더(harness/results)")
    ap.add_argument("--expected-label", default="legacy")
    ap.add_argument("--actual-label", default="target")
    ap.add_argument("--max-lines", type=int, default=60, help="종류마다 보여 줄 줄 수")
    a = ap.parse_args()

    total_fail = 0
    for kind in KINDS:
        with open(os.path.join(a.expected, f"{a.expected_label}_{kind}.json"), encoding="utf-8") as f:
            exp = json.load(f)
        with open(os.path.join(a.actual, f"{a.actual_label}_{kind}.json"), encoding="utf-8") as f:
            act = json.load(f)
        fails, adds = [], []
        compare(exp, act, "", fails, adds)
        total_fail += len(fails)
        print(f"## {kind}: 실패 {len(fails)} · 추가 {len(adds)}")
        if fails:
            print("| 경로 | 종류 | 레거시 | 목표 |\n|---|---|---|---|")
            for row in fails[: a.max_lines]:
                print("| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |")
            if len(fails) > a.max_lines:
                print(f"... 실패 {len(fails) - a.max_lines}줄 더")
        if adds:
            print("추가(실패 아님):")
            for p, v in adds[: a.max_lines]:
                print(f"- {p} = {v}")
            if len(adds) > a.max_lines:
                print(f"... 추가 {len(adds) - a.max_lines}줄 더")
    print("RESULT:", "FAIL" if total_fail else "OK", f"(실패 {total_fail})")
    sys.exit(1 if total_fail else 0)


if __name__ == "__main__":
    main()
