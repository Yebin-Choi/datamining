# -*- coding: utf-8 -*-
"""
PDBe 로 표적 단백질의 실험 구조가 있는지 확인한다 (강의 w3-1).

왜 필요한가
  w3-1 은 단백질 구조 데이터베이스를 다룬다. 이 프로젝트는 표적을 유전자
  기호와 친화도 수치로만 다뤄 왔고, 그 표적이 실제로 구조가 풀린 단백질인지
  한 번도 확인하지 않았다. 구조의 유무는 그 표적에 대한 증거가 얼마나
  단단한지를 보여 주는 독립된 지표다.

방법
  07_uniprot_proteins.csv 의 accession 마다 PDBe 의 best_structures 를 묻는다.
  UniProt 번호로 묻기 때문에 종이 섞이지 않는다. 기호로 물었다면 사람 구조와
  쥐 구조가 한 칸에 섞였을 것이다.

한계
  구조가 있다는 것은 그 단백질의 일부가 결정화되었다는 뜻이다. 약물이 결합한
  구조라는 뜻이 아니고, 생체 내 구조와 같다는 뜻도 아니다. 구조가 없다고
  표적이 아닌 것도 아니다. 막단백질은 구조를 풀기 어렵다.
"""
import csv
import json
import os
import sys
import time
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

API = "https://www.ebi.ac.uk/pdbe/api/mappings/best_structures/"
LIMIT = ("구조가 있다는 것은 결정화되었다는 뜻이지 약물 결합 구조라는 뜻이 아니다. "
         "구조 없음이 표적이 아님을 뜻하지 않는다; 막단백질은 구조를 풀기 어렵다.")


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            msg = str(e)
            if "404" in msg:
                return {}            # PDBe 는 구조가 없으면 404 를 준다
            if i == tries - 1:
                return {"__error__": msg}
            time.sleep(1.5 * (i + 1))
    return {"__error__": "unreachable"}


def main():
    accs = {}
    with open(os.path.join(DATA, "07_uniprot_proteins.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            a = (r.get("accession") or "").strip()
            if a:
                accs[a] = (r.get("symbol", ""), r.get("organism", ""))
    print("UniProt accession %d개" % len(accs))

    rows, gaps = [], []
    nostruct = []
    for n, (acc, (sym, org)) in enumerate(sorted(accs.items()), 1):
        res = get(API + acc)
        if isinstance(res, dict) and "__error__" in res:
            gaps.append({"accession": acc, "symbol": sym, "organism": org,
                         "reason": "request_failed", "detail": res["__error__"][:200]})
            continue
        structs = res.get(acc) or []
        if not structs:
            nostruct.append((sym, org, acc))
            gaps.append({"accession": acc, "symbol": sym, "organism": org,
                         "reason": "no_experimental_structure", "detail": ""})
        for s in structs[:10]:
            pdb = s.get("pdb_id", "")
            rows.append({
                "symbol": sym, "organism": org, "accession": acc,
                "pdb_id": pdb, "chain_id": s.get("chain_id", ""),
                "experimental_method": s.get("experimental_method", ""),
                "resolution": s.get("resolution", ""),
                "coverage": s.get("coverage", ""),
                "unp_start": s.get("unp_start", ""), "unp_end": s.get("unp_end", ""),
                "n_structures_for_protein": len(structs),
                "source_db": "PDBe (best_structures mapping)",
                "source_url": "https://www.ebi.ac.uk/pdbe/entry/pdb/%s" % pdb,
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        if n % 25 == 0:
            print("  %d/%d" % (n, len(accs)))
        time.sleep(0.2)

    cols = ["symbol", "organism", "accession", "pdb_id", "chain_id",
            "experimental_method", "resolution", "coverage", "unp_start",
            "unp_end", "n_structures_for_protein", "source_db", "source_url",
            "retrieved_date", "limitation"]
    p = os.path.join(DATA, "18_pdbe_structures.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    pg = os.path.join(DATA, "18_pdbe_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["accession", "symbol", "organism",
                                          "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    withs = len({r["accession"] for r in rows})
    print("구조가 있는 단백질 %d / %d, 없는 것 %d" % (withs, len(accs), len(nostruct)))
    print("기록한 구조-사슬 행 %d" % len(rows))
    print("\n구조가 없는 단백질:")
    for sym, org, acc in sorted(nostruct)[:25]:
        print("   %-10s %-22s %s" % (sym, org, acc))
    print("저장: %s / %s" % (p, pg))


if __name__ == "__main__":
    main()
