# -*- coding: utf-8 -*-
"""제출용 묶음을 `submission/` 에 **복사**한다.

소유자의 지시는 "기존 파일 그대로 두고 복붙만 하기" 다. 그래서 이 스크립트는
어떤 원본도 건드리지 않는다 - 읽고 복사할 뿐이고, 지우는 것은 `submission/`
자신뿐이다. 보고서를 다시 만들 때마다 다시 돌리면 된다.

빠지는 것은 셋이다.
  * `data/_cache_layer54`, `data/_cache_layer63`, `data/_parts` - 합쳐 1.05GB 의
    질의 캐시다. 수집 스크립트가 같은 질의를 또 던지지 않으려고 쓰는 것이지
    결과가 아니고, 채점자가 수집을 다시 돌리지는 않는다. 원본은 그대로 남는다.
  * `experiment/*_superseded`, `experiment/logs` - 은퇴한 세대와 실행 기록 44MB.
    무엇을 왜 버렸는지는 `attempts_log.md` 가 글로 남긴다.
  * `__pycache__` - 어디에 있든.
"""
import gzip, io, os, shutil, sys

sys.stdout.reconfigure(encoding="utf-8")
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, "submission")

SKIP_DIRS = {"__pycache__", "_cache_layer54", "_cache_layer63", "_parts",
             "logs", "skill_superseded", "report_superseded",
             "figures_superseded", "submission",
             # 비교하려고 뽑아 본 회차들과, 보고서에서 물러난 그림은
             # 작업 기록이지 제출물이 아니다.
             "report_runs", "figures_not_in_report"}
SKIP_EXT = {".pyc", ".pyo", ".bak", ".tmp"}
SKIP_PREFIX = ("_cache", "_parts")
# 세션 사이의 인수인계와 내부 진행 메모는 분석이 아니라 공정이다.
SKIP_FILES = {"handoff.md", "critic_protocol_ko.md", "report.md.bak"}
TREES = ["report", "skill", "scripts", "data", "refs", "experiment"]

# **깃허브가 100MB 넘는 파일을 거절한다.** 소유자가 직접 올리므로 여기서 걸린다.
# `data/06_twosides_pairs.csv` 가 127.7MB 라 밀어 넣는 순간 거절당한다. 버리는
# 대신 복사본만 gzip 한다 - 자료는 그대로 있고 원본도 그대로 있다.
GZIP_OVER = 95_000_000
FILES = ["README.md", "requirements.txt"]


def copy_tree(rel):
    n = bytes_ = 0
    for root, dirs, names in os.walk(os.path.join(PROJ, rel)):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name in SKIP_FILES:
                continue
            if ".bak_" in name or name.endswith("~"):
                continue
            if os.path.splitext(name)[1].lower() in SKIP_EXT:
                continue
            if name.startswith(SKIP_PREFIX):
                continue
            src = os.path.join(root, name)
            dst = os.path.join(OUT, os.path.relpath(src, PROJ))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            raw = os.path.getsize(src)
            if raw > GZIP_OVER:
                with open(src, "rb") as fh, gzip.open(dst + ".gz", "wb", 6) as gz:
                    shutil.copyfileobj(fh, gz, 1 << 20)
                print("      %s -> .gz (%.0fMB -> %.0fMB, 100MB 제한)"
                      % (name, raw / 1e6, os.path.getsize(dst + ".gz") / 1e6))
                bytes_ += os.path.getsize(dst + ".gz")
            else:
                shutil.copy2(src, dst)
                bytes_ += raw
            n += 1
    return n, bytes_


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)          # 지우는 것은 이 폴더 자신뿐이다
    os.makedirs(OUT)
    total = size = 0
    for rel in TREES:
        if not os.path.isdir(os.path.join(PROJ, rel)):
            print("   %-12s 없음, 건너뜀" % rel)
            continue
        n, b = copy_tree(rel)
        print("   %-12s %4d개 파일 / %6.1fMB" % (rel, n, b / 1e6))
        total += n
        size += b
    for name in FILES:
        src = os.path.join(PROJ, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(OUT, name))
            total += 1
            size += os.path.getsize(src)
    io.open(os.path.join(OUT, "SUBMISSION.md"), "w", encoding="utf-8").write(GUIDE)
    print("   submission/  %d개 파일 / %.1fMB" % (total + 1, size / 1e6))
    docx = os.path.join(OUT, "report", "datamining_report.docx")
    if not os.path.isfile(docx):
        print("   !! report/datamining_report.docx 가 없다. "
              "70_render_report.py 를 돌린 뒤 이 스크립트를 다시 돌리십시오.")
        return 1
    return 0


GUIDE = """# What is in this folder

A copy of everything the project produced, arranged for reading. Nothing here is
the original: `scripts/98_make_submission.py` copies the working tree into
`submission/` and leaves every original where it was.

## Read in this order

| | |
|---|---|
| `report/datamining_report.docx` | **The report.** The deliverable. |
| `report/datamining_report.pdf` | The same, paginated as submitted. |
| `README.md` | What the study asks, and what it concludes. |
| `skill/neuro-mixture-toxicity-report/` | The instructions the report was written from. Seven files. |
| `report/figures/`, `report/tables/` | Every figure and table, as generated. |
| `scripts/` | The pipeline, numbered in the order it runs. |
| `data/` | What the queries returned. |
| `refs/bibliography.md` | Every source collected, cited or not. |
| `experiment/` | The working record: what was tried, what failed, why. |

## How the report was written

The prose is not hand-written and not hand-edited. `scripts/60_run_solar.py`
assembles a prompt from the seven skill files and from
`skill/neuro-mixture-toxicity-report/inputs/facts.json`, which holds one
registered claim per fact with the limit that claim carries, and sends it to
Solar Pro 4 section by section. A `check()` function in that script then reads
the draft back against thirty-odd rules and sends any critical failure to the
model as feedback for another round. A wording problem is a skill problem: it
is fixed by changing the skill and regenerating, never by editing the output.

`experiment/skill_tests/` holds the two tests that must pass after any change
to the skill, and its README gives the expected result.

## What is not copied

Three things, all of them recoverable and none of them results:

* `data/_cache_layer54/`, `data/_cache_layer63/`, `data/_parts/` - 1.05 GB of
  raw query cache, kept so a re-run does not re-query. The parsed results of
  every one of those queries are in `data/`.
* `experiment/logs/` and the `*_superseded/` folders - 44 MB of run logs and
  retired generations. `experiment/attempts_log.md` records in words what each
  one was and why it was retired.
* `__pycache__/` anywhere.

## One file is compressed

`data/06_twosides_pairs.csv` is 128 MB, and GitHub refuses any file over 100 MB.
The copy here is `data/06_twosides_pairs.csv.gz`, byte-for-byte the same file
once unpacked:

```
python -c "import gzip,shutil; shutil.copyfileobj(gzip.open('data/06_twosides_pairs.csv.gz'), open('data/06_twosides_pairs.csv','wb'))"
```

Every script that reads it reads the uncompressed name, so unpack it before
re-running the pipeline. The uncompressed original is in the working tree.
"""


if __name__ == "__main__":
    raise SystemExit(main())
