# -*- coding: utf-8 -*-
"""experiment/report_runs/ 의 회차들을 나란히 놓고 잰다.

왜 있는가
---------
보고서는 회차마다 다시 쓰인다. 어느 회차가 더 짧은지, 게이트에 걸리는지,
그리고 **회차끼리 얼마나 같은지**를 눈이 아니라 수치로 봐야 한다. 마지막
것이 재현성 점수가 보는 값이다: 같은 스킬로 두 번 뽑았을 때 보고서가 크게
변하지 않는가.

쓰는 법
-------
    ..\\.venv\\Scripts\\python.exe -I scripts\\74_compare_runs.py

report/report.md 은 건드리지 않는다. 읽기만 한다.
"""
import importlib.util
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(PROJ, "experiment", "report_runs")
STOP = set("the a an and or of to in is are was were for with that this it as "
           "be by on at from not no".split())


def load_gate():
    """60_run_solar.py 의 검사를 빌려 쓴다. 회차를 돌리지는 않는다."""
    p = os.path.join(PROJ, "scripts", "60_run_solar.py")
    spec = importlib.util.spec_from_file_location("_gate", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["_gate"] = m
    spec.loader.exec_module(m)
    inp = m.INP
    rd = lambda n: json.load(io.open(os.path.join(inp, n), encoding="utf-8"))
    return m, (rd("facts.json")["facts"],
               rd("figure_manifest.json")["figures"],
               rd("forbidden_phrases.json"),
               m.table_numbers(),
               rd("table_manifest.json")["tables"])


def sections(md):
    """절 번호 -> 그 절의 본문. 제목 형식은 02 가 ### 로 못박았다."""
    out, cur, buf = {}, None, []
    for line in md.split("\n"):
        h = re.match(r"^#{1,4}\s+([0-9]+(?:\.[0-9]+)?)\s", line)
        if h:
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = h.group(1), []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def toks(t):
    return set(re.sub(r"\W+", " ", t.lower()).split()) - STOP


def jaccard(a, b):
    ta, tb = toks(a), toks(b)
    if not ta and not tb:
        return 1.0
    return len(ta & tb) / float(len(ta | tb))


def main():
    if not os.path.isdir(RUNS):
        print("  experiment/report_runs/ 가 없다. README 를 먼저 읽을 것.")
        return 1
    names = sorted(d for d in os.listdir(RUNS)
                   if os.path.isdir(os.path.join(RUNS, d)))
    runs = []
    for n in names:
        p = os.path.join(RUNS, n, "report.md")
        if not os.path.exists(p):
            print("  [건너뜀] %s - report.md 가 없다" % n)
            continue
        runs.append((n, io.open(p, encoding="utf-8").read()))
    if not runs:
        print("  잴 회차가 없다.")
        return 1

    gate, args = load_gate()
    print("\n=== 회차 %d개 ===\n" % len(runs))
    print("%-26s %7s %6s %6s %s" % ("회차", "단어", "지적", "치명", "절"))
    rows = []
    for n, md in runs:
        issues, words = gate.check(md, *args)
        block = [i for i in issues if i["severity"] != "minor"]
        secs = sections(md)
        print("%-26s %7d %6d %6d %3d" % (n, words, len(issues), len(block),
                                         len(secs)))
        rows.append({"run": n, "words": words, "issues": len(issues),
                     "blocking": len(block), "sections": len(secs)})
        for i in block:
            print("      [%-8s] %-30s %s"
                  % (i["severity"], i.get("check", "?"),
                     str(i.get("detail", ""))[:90]))
        json.dump(rows[-1], io.open(os.path.join(RUNS, n, "meta.json"), "w",
                                    encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    if len(runs) > 1:
        print("\n=== 회차끼리 얼마나 같은가 (절 단위, 1.0 이 같은 글) ===\n")
        for i in range(len(runs)):
            for j in range(i + 1, len(runs)):
                (na, a), (nb, b) = runs[i], runs[j]
                sa, sb = sections(a), sections(b)
                both = sorted(set(sa) & set(sb),
                              key=lambda k: [int(x) for x in k.split(".")])
                if not both:
                    continue
                sims = [(k, jaccard(sa[k], sb[k])) for k in both]
                mean = sum(v for _, v in sims) / float(len(sims))
                worst = min(sims, key=lambda kv: kv[1])
                print("  %s  vs  %s" % (na, nb))
                print("     공통 절 %d개 / 평균 %.3f / 가장 다른 절 %s %.3f"
                      % (len(both), mean, worst[0], worst[1]))
                print("     " + "  ".join("%s %.2f" % kv for kv in sims))
                miss = sorted(set(sa) ^ set(sb))
                if miss:
                    print("     한쪽에만 있는 절: %s" % ", ".join(miss))
                print()

    out = os.path.join(PROJ, "experiment", "report_runs_summary.csv")
    with io.open(out, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write("run,words,issues,blocking,sections\n")
        for r in rows:
            fh.write("%s,%d,%d,%d,%d\n" % (r["run"], r["words"], r["issues"],
                                           r["blocking"], r["sections"]))
    print("  %s 기록" % os.path.relpath(out, PROJ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
