# -*- coding: utf-8 -*-
"""
LINCS L1000 에 이 물질들의 섭동 신호가 있는지, 어느 세포에서인지 센다 (강의 w10).

왜 필요한가
  w10 은 LINCS 를 다룬다. 여기서 LINCS 를 쓰는 이유는 발현 서명을 분석하기
  위해서가 아니다. 신호가 '어느 맥락에서' 존재하는지를 세기 위해서다.

  예비 확인에서 디아제팜의 L1000 신호는 PC3(전립선 선암) 세포에서 1.11 uM 로
  측정되어 있었다. 신호는 있다. 그런데 전립선암 세포주의 전사 반응은 호흡
  억제와 아무 관계가 없다. w2-2 의 "비교 가능한 맥락에서만" 과 w6 의
  "NOT SAFE: 이 유전자가 혼합 신경독성을 일으킨다" 가 정확히 이 지점을 막는다.

  그래서 이 표의 결론은 "서명이 있다/없다" 가 아니라 "있는 서명이 우리 질문에
  쓸 수 있는 맥락인가" 이고, 대개 아니다. 문서화된 공백이 결과다(w8-2).

방법
  SigCom LINCS metadata-api 로 물질명별 서명을 받아 세포주/조직/용량을 센다.
  신경계 조직 여부를 표시하되, 판정이 아니라 조직명 그대로를 남긴다.

한계
  이름 일치로 찾는다. 염 형태나 별칭으로 등재된 것은 놓친다. 서명 수는
  하한선이다. 세포주 조직 꼬리표는 LINCS 메타데이터를 그대로 옮긴 것이다.
"""
import csv
import json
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

API = "https://maayanlab.cloud/sigcom-lincs/metadata-api/signatures"
PAGE = 200
MAXPAGE = 10
LIMIT = ("이름 일치로 찾아 염 형태/별칭 등재는 놓친다. 서명 수는 하한선이다. "
         "서명이 존재한다는 것과 그 맥락이 우리 질문에 쓸 수 있다는 것은 다르다.")

NEURAL = ("brain", "neuron", "neural", "nerve", "cortex", "glia", "astrocyt",
          "neuroblastoma", "spinal")

ALIAS = {
    "gamma-hydroxybutiric acid": ["gamma-hydroxybutyric acid", "sodium oxybate"],
    "pethidine": ["meperidine"], "methylphenobarbital": ["mephobarbital"],
}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(2.0 * (i + 1))
    return {"__error__": "unreachable"}


def main():
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))

    rows, cov, gaps = [], [], []
    for i, (sub, klass) in enumerate(subs, 1):
        names = [sub] + ALIAS.get(sub.lower(), [])
        got, used = [], ""
        for nm in names:
            page = 0
            while page < MAXPAGE:
                flt = json.dumps({"where": {"meta.pert_name": nm},
                                  "limit": PAGE, "skip": page * PAGE})
                res = get(API + "?filter=" + urllib.parse.quote(flt))
                if isinstance(res, dict) and "__error__" in res:
                    gaps.append({"substance": sub, "queried_name": nm,
                                 "reason": "request_failed",
                                 "detail": res["__error__"][:200]})
                    break
                if not res:
                    break
                got.extend(res)
                used = nm
                if len(res) < PAGE:
                    break
                page += 1
                time.sleep(0.3)
            if got:
                break
            time.sleep(0.3)

        if not got:
            gaps.append({"substance": sub, "queried_name": "|".join(names),
                         "reason": "no_lincs_signature", "detail": ""})
            cov.append({"substance": sub, "grid_class": klass,
                        "queried_name": "|".join(names), "n_signatures": 0,
                        "n_cell_lines": 0, "cell_lines": "", "tissues": "",
                        "n_neural_context_signatures": 0,
                        "source_db": "SigCom LINCS (L1000 signature metadata)",
                        "source_url": "https://maayanlab.cloud/sigcom-lincs/",
                        "retrieved_date": TODAY, "limitation": LIMIT})
            print("  %2d/%d %-28s 서명 없음" % (i, len(subs), sub))
            continue

        cells, tissues, neural = set(), set(), 0
        for s in got:
            m = s.get("meta") or {}
            cl = (m.get("cell_line") or "").strip()
            ts = (m.get("tissue") or m.get("anatomy") or "").strip()
            if cl:
                cells.add(cl)
            if ts:
                tissues.add(ts)
            isn = any(k in (ts + " " + cl).lower() for k in NEURAL)
            if isn:
                neural += 1
            rows.append({
                "substance": sub, "grid_class": klass, "queried_name": used,
                "signature_id": s.get("id", ""), "cell_line": cl, "tissue": ts,
                "pert_dose": (m.get("pert_dose") or ""),
                "pert_time": (m.get("pert_time") or ""),
                "local_id": (m.get("local_id") or ""),
                "neural_context": isn,
                "source_db": "SigCom LINCS (L1000 signature metadata)",
                "source_url": "https://maayanlab.cloud/sigcom-lincs/#/SignatureSearch",
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        cov.append({"substance": sub, "grid_class": klass, "queried_name": used,
                    "n_signatures": len(got), "n_cell_lines": len(cells),
                    "cell_lines": "; ".join(sorted(cells)[:20]),
                    "tissues": "; ".join(sorted(tissues)[:20]),
                    "n_neural_context_signatures": neural,
                    "source_db": "SigCom LINCS (L1000 signature metadata)",
                    "source_url": "https://maayanlab.cloud/sigcom-lincs/",
                    "retrieved_date": TODAY, "limitation": LIMIT})
        print("  %2d/%d %-28s 서명 %-5d 세포주 %-3d 신경계 맥락 %d"
              % (i, len(subs), sub, len(got), len(cells), neural))

    p1 = os.path.join(DATA, "22_lincs_signatures.csv")
    with open(p1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                           ["substance", "grid_class", "queried_name",
                            "signature_id", "cell_line", "tissue", "pert_dose",
                            "pert_time", "local_id", "neural_context",
                            "source_db", "source_url", "retrieved_date", "limitation"])
        w.writeheader()
        w.writerows(rows)
    p2 = os.path.join(DATA, "22_lincs_coverage.csv")
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0].keys()))
        w.writeheader()
        w.writerows(cov)
    pg = os.path.join(DATA, "22_lincs_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "queried_name", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    tot = sum(c["n_signatures"] for c in cov)
    neu = sum(c["n_neural_context_signatures"] for c in cov)
    have = sum(1 for c in cov if c["n_signatures"] > 0)
    print("\n서명이 있는 물질 %d / %d, 서명 합계 %d행" % (have, len(subs), tot))
    print("그 중 신경계 맥락의 서명 %d행 (%.1f%%)"
          % (neu, 100.0 * neu / tot if tot else 0.0))
    print("\n많이 측정된 세포주 (맥락 확인용)")
    seen = {}
    for r in rows:
        seen[r["cell_line"]] = seen.get(r["cell_line"], 0) + 1
    for cl, n in sorted(seen.items(), key=lambda x: -x[1])[:12]:
        print("   %-12s %d" % (cl or "(미기재)", n))
    print("저장: %s / %s / %s" % (p1, p2, pg))


if __name__ == "__main__":
    main()
