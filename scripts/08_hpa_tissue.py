# -*- coding: utf-8 -*-
"""
Human Protein Atlas 로 표적 유전자의 조직별 발현을 받는다 (결과축 보강).

왜 필요한가
  지금까지의 근거는 전부 "물질 -> 표적" 방향(chemical-first)이었다. 강의는
  두 방향을 요구한다. 표적이 실제로 어느 조직에서 발현하는지를 모르면
  "호흡 억제" 라는 결과축과 표적을 연결할 수가 없다. 뇌간과 폐에서의 발현량은
  그 연결의 가장 기본적인 전제다.

  이 스크립트는 인과를 주장하지 않는다. "이 표적이 호흡 관련 조직에서
  발현한다" 는 전제 확인이지 "이 표적이 호흡 억제를 일으킨다" 가 아니다.
  w6 의 금지 문장을 그대로 지킨다.

방법
  04e_gene_species.csv 에서 사람(tax_id 9606) 유전자 기호만 뽑아 HPA 의
  search_download API 로 조직별 nTPM 을 받는다. 요청한 열 중 HPA 가 실제로
  돌려준 열만 기록하고, 빠진 열은 요청했으나 없다고 적는다.

한계
  nTPM 은 mRNA 이지 단백질이 아니다. 발현이 있다고 그 조직에서 약이 작용한다는
  뜻이 아니고, 발현이 없다고 작용이 없다는 뜻도 아니다. HPA consensus 는
  건강한 조직의 벌크 측정이라 세포 단위 분포는 보이지 않는다.
"""
import csv
import io
import os
import sys
import time
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

BASE = "https://www.proteinatlas.org/api/search_download.php"

# 요청하는 열. HPA 가 모르는 코드는 조용히 빠지므로, 돌아온 열을 대조해서 기록한다.
COLS = [
    "g", "gs", "eg", "rnatsm", "rnatsd", "scl",
    "t_RNA_cerebral_cortex", "t_RNA_hypothalamus", "t_RNA_midbrain",
    "t_RNA_hippocampal_formation", "t_RNA_cerebellum", "t_RNA_spinal_cord",
    "t_RNA_lung", "t_RNA_heart_muscle", "t_RNA_liver", "t_RNA_kidney",
]
LIMIT = ("nTPM 은 mRNA 발현량이지 단백질 양도, 약물 작용도 아니다. "
         "HPA consensus 는 건강한 조직의 벌크 측정이다. 발현 없음이 작용 없음을 뜻하지 않는다.")


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                return "__ERROR__" + str(e)
            time.sleep(1.5 * (i + 1))
    return "__ERROR__unreachable"


def main():
    syms = set()
    with open(os.path.join(DATA, "04e_gene_species.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if (row.get("tax_id") or "").strip() == "9606":
                s = (row.get("symbol") or "").strip().upper()
                if s:
                    syms.add(s)
    syms = sorted(syms)
    print("사람 유전자 기호 %d개" % len(syms))

    out, gaps = [], []
    missing_cols_reported = False

    for n, sym in enumerate(syms, 1):
        url = "%s?search=%s&format=tsv&columns=%s&compress=no" % (
            BASE, urllib.parse.quote(sym), ",".join(COLS))
        body = get(url)
        if body.startswith("__ERROR__"):
            gaps.append({"symbol": sym, "reason": "request_failed",
                         "detail": body[9:][:200]})
            continue
        rd = list(csv.reader(io.StringIO(body), delimiter="\t"))
        if len(rd) < 2:
            gaps.append({"symbol": sym, "reason": "no_row_returned", "detail": ""})
            continue
        head = [h.strip().strip('"') for h in rd[0]]
        if not missing_cols_reported:
            print("HPA 가 돌려준 열 %d개 (요청 %d개)" % (len(head), len(COLS)))
            print("  " + " | ".join(head))
            missing_cols_reported = True

        # 요청한 기호와 정확히 같은 행만 쓴다. 검색은 유사어도 돌려준다.
        row = None
        for r in rd[1:]:
            if r and r[0].strip().strip('"').upper() == sym:
                row = r
                break
        if row is None:
            gaps.append({"symbol": sym, "reason": "no_exact_symbol_match",
                         "detail": "returned=%s" % ",".join(x[0] for x in rd[1:4] if x)})
            continue

        rec = {"symbol": sym}
        for h, v in zip(head, row):
            rec[h] = v.strip().strip('"')
        rec["n_returned_columns"] = len(head)
        rec["requested_columns"] = len(COLS)
        rec["source_db"] = "Human Protein Atlas (consensus tissue RNA)"
        rec["source_url"] = "https://www.proteinatlas.org/search/" + urllib.parse.quote(sym)
        rec["retrieved_date"] = TODAY
        rec["limitation"] = LIMIT
        out.append(rec)

        if n % 10 == 0:
            print("  %d/%d" % (n, len(syms)))
        time.sleep(0.4)

    if out:
        cols = []
        for r in out:
            for k in r:
                if k not in cols:
                    cols.append(k)
        p = os.path.join(DATA, "08_hpa_tissue.csv")
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols, restval="")
            w.writeheader()
            w.writerows(out)
        print("저장: %s (%d행, %d열)" % (p, len(out), len(cols)))

    pg = os.path.join(DATA, "08_hpa_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)
    print("받음 %d / 질의 %d, 빠짐 %d" % (len(out), len(syms), len(gaps)))

    # 호흡 관련 조직 대 비신경 조직의 발현을 거칠게 비교해 본다 (전제 확인용).
    brain_keys = [k for k in (out[0] if out else {}) if "cerebral" in k or "midbrain" in k
                  or "spinal" in k or "hypothal" in k]
    if out and brain_keys:
        print("\n뇌/척수 열로 잡힌 것: %s" % ", ".join(brain_keys))
        for r in sorted(out, key=lambda x: x["symbol"])[:50]:
            vals = []
            for k in brain_keys:
                vals.append("%s=%s" % (k.replace("Tissue RNA - ", "").replace(" [nTPM]", ""),
                                       r.get(k, "")))
            print("  %-10s %s" % (r["symbol"], "  ".join(vals)))


if __name__ == "__main__":
    main()
