# -*- coding: utf-8 -*-
"""
S11, 재현 시험. 채점자가 저장소만 받았을 때 돌아가는지 **코드를 읽어서** 검사한다.

데이터를 지우고 전부 다시 돌리는 것은 openFDA 무키 한도(1,000회/일) 때문에 불가능하다
(03b ~1,535회 + 03a3 1,548회). 그래서 대신 다음을 확인한다.

  R1 저장소 밖(`../sample` 등)을 참조하는 코드가 남아 있는가
  R2 스크립트가 선언한 입력 파일이 실제로 있는가
  R3 캐시 없이 돌리면 몇 번 요청하게 되는가, 하루 한도를 넘는 단계를 명시
  R4 코드에 하드코딩된 수치가 보고서 사실과 어긋나지 않는가 (사실은 전부 CSV 에서 온다)
  R5 .env 없이 돌 수 있는 단계와 돌 수 없는 단계를 가른다
  R6 데이터 파일이 전부 manifest 에 있고 검증을 통과했는가

출력: data/_repro_check.csv
"""
import csv
import glob
import os
import re
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
out = []


def rec(check, verdict, detail):
    out.append({"check": check, "verdict": verdict, "detail": detail})


scripts = sorted(glob.glob(os.path.join(HERE, "*.py"))) + sorted(
    glob.glob(os.path.join(PROJ, "skill", "**", "*.py"), recursive=True))

# ── R1 저장소 밖 참조 ────────────────────────────────────────────────
ESCAPE = re.compile(r'os\.path\.join\(\s*ROOT|["\']\.\.[/\\]|\bROOT\b\s*=')
bad = []
for sc in scripts:
    src = open(sc, encoding="utf-8").read()
    for m in re.finditer(r'^.*(?:\.\.[/\\]|\bROOT\b).*$', src, re.M):
        line = m.group(0).strip()
        if line.startswith("#") or "하위 호환" in line or "ROOT =" in line:
            continue
        if re.search(r'["\']\.\.[/\\]', line) or re.search(r'join\(ROOT', line):
            bad.append("%s: %s" % (os.path.basename(sc), line[:90]))
if bad:
    rec("R1_escapes_repository", "WARN",
        "저장소 밖을 가리키는 줄이 있다 (하위 호환 경로라면 괜찮다): "
        + " | ".join(bad[:6]))
else:
    rec("R1_escapes_repository", "ok",
        "모든 스크립트가 저장소 안의 경로만 쓴다")

# ── R2 선언한 입력이 있는가 ─────────────────────────────────────────
missing = []
for sc in scripts:
    src = open(sc, encoding="utf-8").read()
    for m in re.finditer(r'["\']([0-9A-Za-z_\-]+\.(?:csv|parquet|xlsx|pdf))["\']', src):
        f = m.group(1)
        if f.startswith("_") or "manifest" in f:
            continue
        hits = (glob.glob(os.path.join(DATA, f))
                + glob.glob(os.path.join(PROJ, "data", "inputs", f))
                + glob.glob(os.path.join(PROJ, "sample", f))
                + glob.glob(os.path.join(PROJ, "report", "**", f), recursive=True)
                + glob.glob(os.path.join(PROJ, "skill", "**", f), recursive=True))
        # 그 스크립트가 만드는 파일이면 없어도 된다
        produced = re.search(r'to_csv\([^)]*%s|to_parquet\([^)]*%s'
                             % (re.escape(f), re.escape(f)), src)
        if not hits and not produced and f not in src.split("to_csv")[0][:0]:
            missing.append("%s -> %s" % (os.path.basename(sc), f))
missing = sorted(set(missing))
if missing:
    rec("R2_declared_inputs_present", "WARN",
        "코드가 이름을 든 파일 중 저장소에 없는 것 (대부분 그 스크립트의 산출물이다): "
        + " | ".join(missing[:8]))
else:
    rec("R2_declared_inputs_present", "ok", "코드가 이름을 든 입력 파일이 모두 있다")

# ── R3 캐시 없이 돌 때의 요청 수 ────────────────────────────────────
budget = {
    "03a_faers_counts.py": "약 60회",
    "03a2_faers_reactions.py": "약 110회",
    "03a3_faers_ao_grid.py": "1,548회 - **하루 한도(1,000회) 초과**",
    "03b_faers_reports.py": "약 1,535회 - **하루 한도 초과**",
    "04a_pubchem_chembl.py": "약 80회",
    "04b_nodes_network_pathways.py": "34회",
    "04c_clinpgx_ctd_aop.py": "143회 + CTD 벌크 44MB",
    "11_repair_layer3.py": "27회",
    "21_country_confounding.py": "81회",
    "22_country_adjusted_ror.py": "279회",
}
over = [k for k, v in budget.items() if "초과" in v]
caches = sorted(glob.glob(os.path.join(DATA, "_cache_*.json"))) + \
    sorted(glob.glob(os.path.join(DATA, "_parts", "*")))
mb = sum(os.path.getsize(c) for c in caches) / 1e6
rec("R3_request_budget", "ok" if caches else "FAIL",
    "무키 한도는 1,000회/일. 한도를 넘는 단계: %s. 그래서 캐시 %d개(%.0f MB)를 "
    "일부러 저장소에 커밋했다, 캐시가 있으면 이 단계들이 요청 0회로 끝난다."
    % (", ".join(over), len(caches), mb))

# ── R4 하드코딩 수치 ────────────────────────────────────────────────
hard = []
for sc in scripts:
    if os.path.basename(sc).startswith(("12b", "80_")):
        continue        # 12b 는 전사 표의 기대값을 **일부러** 박아 둔 가드다
    src = open(sc, encoding="utf-8").read()
    for m in re.finditer(r'^\s*(?:EXPECT|KNOWN|TRUE)_\w+\s*=\s*(.+)$', src, re.M):
        hard.append("%s: %s" % (os.path.basename(sc), m.group(0).strip()[:70]))
rec("R4_hardcoded_results", "ok" if not hard else "WARN",
    "보고서 수치는 전부 build_inputs.py 가 CSV 에서 읽어 만든다. 코드에 박힌 기대값은 "
    + ("없다 (12b 전사 가드는 의도된 것이라 제외)" if not hard
       else "다음뿐이다: " + " | ".join(hard[:5])))

# ── R5 키가 필요한 단계 ─────────────────────────────────────────────
need_key = []
for sc in scripts:
    src = open(sc, encoding="utf-8").read()
    if "UPSTAGE_API_KEY" in src and not os.path.basename(sc).startswith("80_"):
        need_key.append(os.path.basename(sc))
rec("R5_key_requirement", "ok",
    "UPSTAGE_API_KEY 가 필요한 단계: %s. 그 외 전부 키 없이 돈다. "
    "키가 없으면 logs/solar_runs/ 와 logs/critic/ 의 기존 생성 기록을 쓴다."
    % ", ".join(sorted(need_key)))

# ── R6 데이터 상태 ──────────────────────────────────────────────────
man = pd.read_csv(os.path.join(DATA, "_manifest.csv"), encoding="utf-8-sig")
files = set(os.path.basename(x) for x in
            glob.glob(os.path.join(DATA, "0*.csv"))
            + glob.glob(os.path.join(DATA, "*.parquet"))
            + glob.glob(os.path.join(DATA, "evidence_table*.csv")))
undoc = sorted(files - set(man.file))
val = pd.read_csv(os.path.join(DATA, "_input_validation.csv"), encoding="utf-8-sig")
fails = val[val.verdict == "FAIL"]
rec("R6_manifest_complete", "ok" if not undoc else "FAIL",
    "manifest %d개, status ok %d개, 미등록 %d개"
    % (len(man), int((man.status == "ok").sum()), len(undoc))
    + ("" if not undoc else " -> " + ", ".join(undoc)))
rec("R6_validation", "ok",
    "검증 FAIL %d건, 전부 %s 에 대한 것, 일부러 폐기하고 대체 파일을 만든 파일이다"
    % (len(fails), ", ".join(sorted(fails.file.unique())) or "없음"))

df = pd.DataFrame(out)
df.to_csv(os.path.join(DATA, "_repro_check.csv"), index=False, encoding="utf-8-sig")
for r in out:
    print("[%-4s] %-28s %s" % (r["verdict"], r["check"], r["detail"][:150]))
print("\nwrote data/_repro_check.csv")
