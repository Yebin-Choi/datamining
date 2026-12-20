# -*- coding: utf-8 -*-
"""
Open Targets Platform 으로 결과축에서 표적 방향으로 거슬러 올라간다 (endpoint-first).

왜 필요한가
  강의는 두 갈래 조사를 요구한다. 물질에서 출발해 표적을 찾는 길(chemical-first)과
  결과에서 출발해 표적을 찾는 길(endpoint-first). 이 프로젝트는 지금까지 전부
  앞쪽이었다. FAERS 에서 호흡 결과가 두드러졌는데, 그 결과어 자체를 질병/표현형
  식별자로 바꿔서 "이 표현형에 연관된 표적은 무엇인가" 를 독립적으로 묻는다.
  그래야 두 길이 같은 표적에서 만나는지 아닌지를 확인할 수 있다.

방법
  1. FAERS 결과어 20개를 Open Targets 의 질병/표현형 식별자로 검색한다.
     이름이 정확히 일치하는 것만 쓴다. 일치하지 않으면 매핑 실패로 적는다.
  2. 매핑된 식별자마다 associatedTargets 를 받는다.
  3. 그 표적 집합을 우리가 chemical-first 로 모은 표적 집합과 교차시킨다.

한계
  Open Targets 연관 점수는 여러 증거(유전학, 문헌, 동물모델 등)를 합성한 값이다.
  점수가 높다고 그 표적이 그 결과를 일으킨다는 뜻이 아니고, 우리 FAERS 신호와
  같은 것을 재는 것도 아니다. MedDRA 결과어와 EFO/HP/MONDO 는 서로 다른 어휘라
  이름이 같아도 범위가 다를 수 있다. 매핑은 이름 일치에 근거한 제안일 뿐이다.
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

GQL = "https://api.platform.opentargets.org/api/v4/graphql"
LIMIT = ("Open Targets 연관 점수는 여러 증거형을 합성한 값이다. 인과가 아니다. "
         "MedDRA 결과어와 EFO/HP/MONDO 는 다른 어휘라 이름 일치는 제안일 뿐 동치가 아니다.")


def gql(query, tries=4):
    data = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(GQL, data=data,
                                 headers={"Content-Type": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(2.0 * (i + 1))
    return {"__error__": "unreachable"}


def read_terms():
    for name, cols in (("03e_single_outcomes.csv", ("reaction_pt", "term", "outcome_term")),
                       ("03d_class_ao_grid.csv", ("reaction_pt", "term", "outcome_term"))):
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig") as f:
            rd = csv.DictReader(f)
            col = next((c for c in cols if c in (rd.fieldnames or [])), None)
            if not col:
                continue
            terms = sorted({(r[col] or "").strip() for r in rd if (r[col] or "").strip()})
            if terms:
                print("결과어 %d개를 %s 의 '%s' 열에서 읽었다" % (len(terms), name, col))
                return terms
    raise SystemExit("결과어를 찾지 못했다")


def read_our_targets():
    syms = set()
    p = os.path.join(DATA, "04e_gene_species.csv")
    with open(p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            s = (r.get("symbol") or "").strip().upper()
            if s:
                syms.add(s)
    return syms


def main():
    terms = read_terms()
    ours = read_our_targets()
    print("chemical-first 로 모은 표적 기호 %d개" % len(ours))

    mapped, unmapped = [], []
    for t in terms:
        q = ('{ search(queryString:"%s", entityNames:["disease"], page:{index:0,size:10})'
             ' { hits { id name } } }') % t.replace('"', " ")
        res = gql(q)
        if "__error__" in res:
            unmapped.append({"term": t, "reason": "request_failed",
                             "detail": res["__error__"][:200]})
            continue
        hits = (((res.get("data") or {}).get("search") or {}).get("hits") or [])
        exact = [h for h in hits if (h.get("name") or "").strip().lower() == t.strip().lower()]
        if exact:
            mapped.append({"term": t, "disease_id": exact[0]["id"],
                           "disease_name": exact[0]["name"], "match": "exact_name"})
        else:
            unmapped.append({"term": t, "reason": "no_exact_name_match",
                             "detail": "; ".join((h.get("name") or "") for h in hits[:5])})
        time.sleep(0.3)

    print("정확히 매핑된 결과어 %d / %d" % (len(mapped), len(terms)))
    for m in mapped:
        print("   %-28s -> %s  %s" % (m["term"], m["disease_id"], m["disease_name"]))
    for u in unmapped:
        print("   매핑 실패 %-28s (%s)" % (u["term"], u["reason"]))

    rows = []
    for m in mapped:
        q = ('{ disease(efoId:"%s") { id name associatedTargets(page:{index:0,size:200})'
             ' { count rows { score target { id approvedSymbol biotype } } } } }') % m["disease_id"]
        res = gql(q)
        if "__error__" in res:
            unmapped.append({"term": m["term"], "reason": "targets_request_failed",
                             "detail": res["__error__"][:200]})
            continue
        d = (res.get("data") or {}).get("disease") or {}
        at = d.get("associatedTargets") or {}
        total = at.get("count", 0)
        for r in at.get("rows") or []:
            tg = r.get("target") or {}
            sym = (tg.get("approvedSymbol") or "").upper()
            rows.append({
                "term": m["term"], "disease_id": m["disease_id"],
                "disease_name": m["disease_name"],
                "target_ensembl": tg.get("id", ""), "target_symbol": sym,
                "biotype": tg.get("biotype", ""),
                "association_score": r.get("score", ""),
                "n_targets_for_disease": total,
                "in_our_target_set": sym in ours,
                "source_db": "Open Targets Platform (GraphQL v4)",
                "source_url": "https://platform.opentargets.org/disease/%s/associations" % m["disease_id"],
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        time.sleep(0.3)

    cols = ["term", "disease_id", "disease_name", "target_ensembl", "target_symbol",
            "biotype", "association_score", "n_targets_for_disease",
            "in_our_target_set", "source_db", "source_url", "retrieved_date", "limitation"]
    p = os.path.join(DATA, "15_opentargets_endpoint.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    pg = os.path.join(DATA, "15_opentargets_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["term", "reason", "detail"])
        w.writeheader()
        w.writerows(unmapped)

    print("\n표적-결과 연관 %d행 저장: %s" % (len(rows), p))
    hit = sorted({r["target_symbol"] for r in rows if r["in_our_target_set"]})
    print("두 방향이 만난 표적 %d개: %s" % (len(hit), ", ".join(hit) if hit else "없음"))
    byterm = {}
    for r in rows:
        if r["in_our_target_set"]:
            byterm.setdefault(r["term"], []).append(r["target_symbol"])
    for t in sorted(byterm):
        print("   %-28s %s" % (t, ", ".join(sorted(set(byterm[t])))))


if __name__ == "__main__":
    main()
