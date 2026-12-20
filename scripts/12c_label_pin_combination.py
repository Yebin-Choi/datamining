# -*- coding: utf-8 -*-
"""
라벨 선택의 재현성과 복합제 표시, 출처 감사 중대-2,중대-3 대응.

중대-3 02c 는 `sort=effective_time:desc&limit=1` 로 **그때의 최신 라벨**을 골랐다.
        더 최근 라벨이 등록되면 채점자는 다른 문서를 받는다. set_id 가 기록돼 있어
        추적은 되지만 고정할 경로가 없었다.
        -> 선택된 set_id 27개를 핀 파일로 커밋하고, 02c 에 그 핀을 직접 조회하는
           경로를 만든다.

중대-2 토큰 매칭(`openfda.generic_name:"codeine"`)이라 복합제 라벨이 선택됐다.
        코데인,옥시코돈,하이드로코돈,디하이드로코데인 4건이 아세트아미노펜 복합제다.
        하필 CYP2D6,호흡억제 서사의 핵심 오피오이드들이다. 라벨 본문에서 CYP 를
        긁는 12번 스크립트가 아세트아미노펜 서술을 코데인에 귀속시킬 수 있다.
        -> set_id 로 다시 조회해 성분 목록을 받아 is_combination_product 를 세운다.
           숨기지 않고 표시하고, 근거표가 이 플래그를 들고 다닌다.

출력
  ../data/02_fda_label_pin.csv       set_id 핀 (커밋 대상)
  ../data/02_fda_label_manifest.csv  복합제 플래그,성분 목록 추가
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
BASE = "https://api.fda.gov/drug/label.json"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
CACHE = os.path.join(DATA, "_cache_label_pin.json")
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}


def by_setid(set_id):
    if set_id in cache:
        return cache[set_id]
    q = 'openfda.spl_set_id:"%s"' % set_id
    url = "%s?search=%s&limit=1" % (BASE, urllib.parse.quote(q, safe='":()[]+'))
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            res = (js.get("results") or [{}])[0]
            cache[set_id] = res.get("openfda", {})
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            time.sleep(0.3)
            return cache[set_id]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[set_id] = {}
                return {}
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            raise
    return None


def main():
    p = os.path.join(DATA, "02_fda_label_manifest.csv")
    man = pd.read_csv(p, encoding="utf-8-sig")
    have = man[man.set_id.notna()].copy()
    print("set_id 를 가진 라벨 %d건 재조회" % len(have))

    gen, sub, ncomp, iscomb = {}, {}, {}, {}
    for _, r in have.iterrows():
        of = by_setid(r.set_id) or {}
        g = sorted({str(x).upper() for x in (of.get("generic_name") or [])})
        s = sorted({str(x).upper() for x in (of.get("substance_name") or [])})
        gen[r.set_id] = ";".join(g)
        sub[r.set_id] = ";".join(s)
        # 복합제 판정은 성분 수로 한다. 라벨 제품명이 아니라 성분 배열이 근거다.
        n = len(s)
        ncomp[r.set_id] = n
        iscomb[r.set_id] = n > 1
        mark = "  <= 복합제" if n > 1 else ""
        print("   %-18s 성분 %d  %s%s" % (r.drug, n, ";".join(s)[:70], mark))

    man["openfda_generic_names"] = man.set_id.map(gen)
    man["openfda_substance_names"] = man.set_id.map(sub)
    man["n_active_substances"] = man.set_id.map(ncomp)
    man["is_combination_product"] = man.set_id.map(iscomb)
    man["combination_caveat"] = [
        ("This SPL is a FIXED-DOSE COMBINATION product. Its drug_interactions and "
         "clinical_pharmacology text describes every component, so a statement found "
         "in it must not be attributed to the grid substance without checking the "
         "subject of the sentence. 12_extract_label_cyp.py guards against this with a "
         "drug-name anchor, but the guard is not perfect.")
        if c is True else "" for c in man.is_combination_product]
    man["label_selection_rule"] = (
        "02c selected sort=effective_time:desc&limit=1, i.e. the most recent label at "
        "collection time. This is NOT reproducible as written: a newer label changes "
        "the result. Use 02_fda_label_pin.csv to query the exact set_id instead.")
    man["retrieved_date_pin_check"] = RETRIEVED
    man.to_csv(p, index=False, encoding="utf-8-sig")

    pin = have[["drug", "label_name_queried", "set_id", "effective_time"]].copy()
    pin["openfda_substance_names"] = pin.set_id.map(sub)
    pin["n_active_substances"] = pin.set_id.map(ncomp)
    pin["is_combination_product"] = pin.set_id.map(iscomb)
    pin["pin_query"] = ['openfda.spl_set_id:"%s"' % s for s in pin.set_id]
    pin["why_pinned"] = (
        "Committing the set_id makes the label selection reproducible. Without it, "
        "re-running 02c returns whatever label is newest on that day.")
    pin["retrieved_date"] = RETRIEVED
    pin.to_csv(os.path.join(DATA, "02_fda_label_pin.csv"),
               index=False, encoding="utf-8-sig")

    nc = int(man.is_combination_product.fillna(False).astype(bool).sum())
    print("\n핀 %d건 기록 | 복합제 %d건" % (len(pin), nc))
    if nc:
        print("복합제 라벨:")
        print(man.loc[man.is_combination_product == True,
                      ["drug", "n_active_substances", "openfda_substance_names"]]
              .to_string(index=False))


if __name__ == "__main__":
    main()
