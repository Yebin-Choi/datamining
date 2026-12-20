# -*- coding: utf-8 -*-
"""표적 GeneID 를 기호와 **종** 으로 푼다.

왜 필요한가
  w8-2 강의자료: "Check species at every join. A shared symbol is not an
  orthology map." 와 "A human query ID does not make the retrieved CTD
  experiments human. Keep each record's original species."

  앞 판에서는 이 규칙을 지키지 않았다. 표적을 NCBI GeneID 숫자로만 세는
  바람에 같은 GABRA1 이 사람 2554, 쥐 29705, 생쥐 14394 로 각각 세어졌다.
  그래서 (1) 표적 개수가 서너 배로 부풀고 (2) Jaccard 의 분모가 같이
  부풀어 중첩이 실제보다 작게 나왔다. 계열끼리 "공유 표적이 없다" 는
  결론은 생물학이 아니라 **주석 탓** 일 수 있었다.

무엇을 하는가
  NCBI E-utilities esummary (db=gene) 로 GeneID -> 기호, 학명, 분류ID 를
  받아 둔다. 이 표가 있어야 분석 쪽에서 "사람만" 이나 "직교유전자 묶음"
  같은 선택을 **명시적으로** 할 수 있다.

요청 규칙
  NCBI 안내대로 키 없이 초당 3건을 넘기지 않는다. tool 이름은 일반명으로
  보내고 이메일은 보내지 않는다.

출처  https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=gene
출력  data/04e_gene_species.csv
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of

DATA = of.DATA
RETRIEVED = time.strftime("%Y-%m-%d")
UA = "datamining-coursework/1.0 (python-urllib)"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
GENEURL = "https://www.ncbi.nlm.nih.gov/gene/%s"
BATCH = 150
PAUSE = 0.4          # 초당 3건 한도 안쪽


def esummary(ids):
    q = urllib.parse.urlencode({"db": "gene", "retmode": "json",
                                "tool": "datamining-coursework",
                                "id": ",".join(ids)})
    for i in range(4):
        try:
            req = urllib.request.Request(EUTILS + "?" + q,
                                         headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            if i == 3:
                return None
            time.sleep(2 * (i + 1))
    return None


def main():
    src = os.path.join(DATA, "04d_tox21_neuro_assays.csv")
    d = pd.read_csv(src, encoding="utf-8-sig")
    ids = sorted({str(int(float(x))) for x in d.target_gene_id.dropna()
                  if str(x).strip() not in ("", "nan")})
    print("고유 표적 GeneID %d개" % len(ids))

    rows = []
    for i in range(0, len(ids), BATCH):
        chunk = ids[i:i + BATCH]
        js = esummary(chunk)
        got = (js or {}).get("result", {})
        for g in chunk:
            r = got.get(g)
            if not isinstance(r, dict):
                rows.append({"gene_id": g, "symbol": "", "scientific_name": "",
                             "tax_id": "", "resolved": False,
                             "note": "NCBI returned no record for this GeneID"})
                continue
            org = r.get("organism", {}) or {}
            rows.append({"gene_id": g,
                         "symbol": r.get("name", ""),
                         "description": str(r.get("description", ""))[:160],
                         "scientific_name": org.get("scientificname", ""),
                         "common_name": org.get("commonname", ""),
                         "tax_id": org.get("taxid", ""),
                         "resolved": True, "note": ""})
        print("   %d/%d" % (min(i + BATCH, len(ids)), len(ids)), flush=True)
        time.sleep(PAUSE)

    out = pd.DataFrame(rows)
    out["is_human"] = out.tax_id.astype(str) == "9606"
    out["source_db"] = "NCBI Gene (E-utilities esummary)"
    out["source_url"] = [GENEURL % g for g in out.gene_id]
    out["retrieved_date"] = RETRIEVED
    out["limitation"] = ("an orthologous gene in another species is a separate "
                         "GeneID; counting GeneIDs counts orthologs separately")
    out.to_csv(os.path.join(DATA, "04e_gene_species.csv"),
               index=False, encoding="utf-8-sig")

    print("\n해결 %d / %d" % (out.resolved.sum(), len(out)))
    print("\n종별 표적 수:")
    print(out[out.resolved].groupby(["scientific_name", "common_name"])
          .size().sort_values(ascending=False).head(12).to_string())
    print("\n사람 유전자 %d개 (%.0f%%)"
          % (out.is_human.sum(), 100.0 * out.is_human.mean()))
    # 같은 기호가 여러 종으로 나오는지. 중첩 부풀림의 크기를 그대로 보여준다.
    h = out[out.resolved & (out.symbol != "")].copy()
    h["sym_up"] = h.symbol.str.upper()
    dup = h.groupby("sym_up").scientific_name.nunique()
    print("\n같은 유전자 기호가 둘 이상의 종으로 들어온 경우: %d개" % (dup > 1).sum())
    print(dup[dup > 1].sort_values(ascending=False).head(10).to_string())


if __name__ == "__main__":
    main()
