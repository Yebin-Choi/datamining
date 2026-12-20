# -*- coding: utf-8 -*-
"""
UniProtKB 로 표적 단백질의 정체를 종과 함께 확정한다 (강의 w3-1).

왜 필요한가
  04e_gene_species.py 가 GeneID 를 종까지 풀어 주었지만, 그건 "유전자" 다.
  분석에서 실제로 측정한 것은 단백질(수용체)이다. 유전자 기호가 같아도 종이
  다르면 다른 단백질이고, 같은 종 안에서도 reviewed 항목이 없으면 그 기호가
  실제 단백질로 확정되지 않는다. w8-2 의 "조인할 때마다 종을 확인하라" 를
  유전자 수준에서 단백질 수준으로 한 칸 더 내린다.

방법
  04e_gene_species.csv 에서 관측된 (기호, tax_id) 조합마다 UniProtKB 를 질의한다.
  reviewed(Swiss-Prot) 항목만 받는다. 없으면 없다고 적는다 (unreviewed 로
  대체하지 않는다. 두 가지는 증거 등급이 다르다).

한계
  reviewed 항목이 없다고 단백질이 없는 것은 아니다. 큐레이션이 안 된 것뿐이다.
  resolved=False 는 "UniProt 에 reviewed 기록 없음" 이지 "존재하지 않음" 이 아니다.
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

BASE = "https://rest.uniprot.org/uniprotkb/search"
FIELDS = "accession,id,protein_name,gene_primary,organism_name,organism_id,length,cc_subcellular_location"
LIMIT = ("reviewed(Swiss-Prot) 항목만 받았다. resolved=False 는 UniProt 에 "
         "reviewed 기록이 없다는 뜻이지 단백질이 없다는 뜻이 아니다. "
         "종이 다르면 다른 단백질이다; 기호가 같다고 같은 분자가 아니다.")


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
    pairs = {}
    with open(os.path.join(DATA, "04e_gene_species.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sym = (row.get("symbol") or "").strip()
            tax = (row.get("tax_id") or "").strip()
            if sym and tax:
                pairs.setdefault((sym.upper(), tax), row.get("scientific_name", ""))

    print("질의할 (기호, 종) 조합 %d개" % len(pairs))
    out, gaps = [], []

    for n, ((sym, tax), sciname) in enumerate(sorted(pairs.items()), 1):
        q = "gene_exact:%s AND organism_id:%s AND reviewed:true" % (sym, tax)
        url = "%s?query=%s&format=json&fields=%s&size=5" % (
            BASE, urllib.parse.quote(q), FIELDS)
        body = get(url)
        if body.startswith("__ERROR__"):
            gaps.append({"symbol": sym, "tax_id": tax, "scientific_name": sciname,
                         "reason": "request_failed", "detail": body[9:][:200]})
            continue
        try:
            res = json.loads(body).get("results", [])
        except Exception as e:
            gaps.append({"symbol": sym, "tax_id": tax, "scientific_name": sciname,
                         "reason": "unparsable_response", "detail": str(e)[:200]})
            continue

        if not res:
            out.append({
                "symbol": sym, "tax_id": tax, "scientific_name": sciname,
                "accession": "", "entry_name": "", "protein_name": "",
                "gene_primary": "", "organism": "", "length": "",
                "subcellular_location": "", "n_reviewed_hits": 0, "resolved": False,
                "source_db": "UniProtKB (reviewed/Swiss-Prot)",
                "source_url": "https://www.uniprot.org/uniprotkb?query=" + urllib.parse.quote(q),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
            gaps.append({"symbol": sym, "tax_id": tax, "scientific_name": sciname,
                         "reason": "no_reviewed_entry", "detail": ""})
        else:
            top = res[0]
            prot = ((top.get("proteinDescription") or {}).get("recommendedName") or {})
            pname = ((prot.get("fullName") or {}).get("value") or "")
            genes = top.get("genes") or []
            gprim = ((genes[0].get("geneName") or {}).get("value") if genes else "") or ""
            locs = []
            for c in top.get("comments") or []:
                if c.get("commentType") == "SUBCELLULAR LOCATION":
                    for sl in c.get("subcellularLocations") or []:
                        v = ((sl.get("location") or {}).get("value") or "")
                        if v:
                            locs.append(v)
            acc = top.get("primaryAccession", "")
            out.append({
                "symbol": sym, "tax_id": tax, "scientific_name": sciname,
                "accession": acc, "entry_name": top.get("uniProtkbId", ""),
                "protein_name": pname, "gene_primary": gprim,
                "organism": ((top.get("organism") or {}).get("scientificName") or ""),
                "length": ((top.get("sequence") or {}).get("length") or ""),
                "subcellular_location": "; ".join(sorted(set(locs))),
                "n_reviewed_hits": len(res), "resolved": True,
                "source_db": "UniProtKB (reviewed/Swiss-Prot)",
                "source_url": "https://www.uniprot.org/uniprotkb/%s/entry" % acc,
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        if n % 25 == 0:
            print("  %d/%d" % (n, len(pairs)))
        time.sleep(0.25)

    cols = ["symbol", "tax_id", "scientific_name", "accession", "entry_name",
            "protein_name", "gene_primary", "organism", "length",
            "subcellular_location", "n_reviewed_hits", "resolved",
            "source_db", "source_url", "retrieved_date", "limitation"]
    p = os.path.join(DATA, "07_uniprot_proteins.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    pg = os.path.join(DATA, "07_uniprot_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["symbol", "tax_id", "scientific_name",
                                          "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    ok = sum(1 for r in out if r["resolved"])
    print("확정 %d / 질의 %d, 미확정 %d" % (ok, len(pairs), len(gaps)))
    syms = {r["symbol"] for r in out if r["resolved"]}
    print("reviewed 단백질이 확정된 서로 다른 기호 %d개" % len(syms))
    multi = {}
    for r in out:
        if r["resolved"]:
            multi.setdefault(r["symbol"], set()).add(r["organism"])
    many = {k: v for k, v in multi.items() if len(v) > 1}
    print("둘 이상 종에서 reviewed 단백질이 잡힌 기호 %d개" % len(many))
    for k in sorted(many)[:8]:
        print("   %-8s %s" % (k, ", ".join(sorted(many[k]))))
    print("저장: %s / %s" % (p, pg))


if __name__ == "__main__":
    main()
