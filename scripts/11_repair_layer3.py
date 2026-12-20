# -*- coding: utf-8 -*-
"""
S3.5 - 3층 수집물의 결함 보수와, 보수할 수 없는 것의 기록.

출처 감사에서 네 가지가 확인됐다. 고칠 수 있는 것은 고치고, 못 고치는 것은
파일 안에 적는다. 조용히 두는 쪽이 제일 나쁘다.

  (1) 03_faers_single_counts.csv 의 두 건수 열이 전부 0.
      attempts_log #1 의 "403 을 {} 로 삼킨" 버그 잔재.
      -> n_respiratory_depression 은 27회 명시 질의로 재계산한다.
      -> n_reaction_terms 는 무키로는 애초에 구할 수 없다(count= 가 상위 100항으로
         잘린다). 0 이 아니라 결측으로 바꾸고 사유를 적는다. 0 은 "없다"는 거짓
         주장이고 결측은 "모른다"는 참인 진술이다.

  (2) parquet 의 n_opioids/n_benzos 가 완전일치 분류라서 질의와 어긋난다.
      151,153행 중 둘 다 >=1 인 행이 49,260(32.6%)뿐. 원본 제품명이 캐시에도
      남아 있지 않아 **소급 수정이 불가능**하다(재수집 약 1,535회 > 무키 1,000/일).
      -> 03b 의 flatten() 은 토큰 매칭으로 고쳤다(다음 수집부터 맞는다).
      -> 현재 파일에 대해서는 영향 범위를 세어 메타에 적고, 이 네 열로 층화하지
         말라고 명시한다. 쌍 수준 분석은 API 토큰 질의에서 오므로 영향이 없다.

  (3) safetyreportid 기준 중복 제거는 FAERS 중복 보고를 해결하지 못한다.
      -> companynumb 기준 근사 중복을 세어 보고한다. 제거하지는 않는다
         (companynumb 는 사례 식별자가 아니라 제조사 보고번호다).

  (4) openFDA medicinalproduct 질의는 토큰 매칭이라 복합제를 포함한다.
      -> 3층 네 파일의 한계 문구에 넣는다.

출력
  ../data/03_faers_single_counts.csv   (두 열 보수, 사유 열 추가)
  ../data/03_faers_dedup_diagnostics.csv
  ../data/_manifest_limitation_patch.csv  (99 가 읽어 반영)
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
BASE = "https://api.fda.gov/drug/event.json"
AO = "RESPIRATORY DEPRESSION"
UA = "datamining-coursework/1.0 (python-urllib)"
RETRIEVED = time.strftime("%Y-%m-%d")
CACHE = os.path.join(DATA, "_cache_repair3.json")
cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
NREQ = [0]

TOKEN_LIMITATION = (
    "openFDA `patient.drug.medicinalproduct` queries are TOKEN matches, so a count "
    "for 'codeine' includes combination products (ACETAMINOPHEN AND CODEINE, "
    "TYLENOL WITH CODEINE, CODEINE PHOSPHATE). Numerator and denominator use the "
    "same matching, so the ROR arithmetic is consistent, but these counts are NOT "
    "single-ingredient counts.")


def total(q):
    """meta.results.total 만 받는다. limit=1 이라 403 을 맞지 않는다."""
    key = "t:" + q
    if key in cache:
        return cache[key]
    url = "%s?search=%s&limit=1" % (BASE, urllib.parse.quote(q, safe='":()[]+'))
    for i in range(3):
        NREQ[0] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                js = json.loads(r.read().decode("utf-8", "replace"))
            n = js.get("meta", {}).get("results", {}).get("total", 0)
            cache[key] = n
            json.dump(cache, open(CACHE, "w", encoding="utf-8"))
            time.sleep(0.3)
            return n
        except urllib.error.HTTPError as e:
            if e.code == 404:            # 404 = 해당 없음
                cache[key] = 0
                return 0
            if e.code in (429, 500, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            raise
    return None


def repair_single_counts():
    p = os.path.join(DATA, "03_faers_single_counts.csv")
    df = pd.read_csv(p, encoding="utf-8-sig")
    print("단일 물질 건수표 %d행 보수" % len(df))
    vals = []
    for _, r in df.iterrows():
        d = str(r[df.columns[0]])
        q = ('patient.drug.medicinalproduct:"%s" AND '
             'patient.reaction.reactionmeddrapt:"%s"' % (d, AO))
        n = total(q)
        vals.append(n)
        print("   %-18s %7s" % (d, n))
    df["n_respiratory_depression"] = vals
    df["n_reaction_terms"] = pd.NA
    df["n_reaction_terms_status"] = (
        "not_obtainable_without_api_key: the openFDA count= endpoint truncates to the "
        "top 100 terms for unkeyed clients, so a true distinct-term count cannot be "
        "computed. The earlier value 0 was an artefact of an HTTP 403 swallowed as {} "
        "(see experiment/attempts_log.md #1) and is a false claim, not a measurement.")
    df["n_respiratory_depression_method"] = (
        "recomputed %s by one explicit `drug AND reaction` query per substance "
        "(meta.results.total, limit=1)" % RETRIEVED)
    df["key_limitation"] = TOKEN_LIMITATION
    df["retrieved_date"] = RETRIEVED
    df.to_csv(p, index=False, encoding="utf-8-sig")
    print("   -> 호흡억제 합계 %s / 요청 %d회" % (f"{sum(v or 0 for v in vals):,}", NREQ[0]))
    return df


def dedup_diagnostics():
    pq = os.path.join(DATA, "03_faers_reports.parquet")
    df = pd.read_parquet(pq, columns=["safetyreportid", "companynumb", "receivedate",
                                      "patientsex", "age_years", "reactions_all",
                                      "n_opioids", "n_benzos"])
    rows = []

    def rec(name, value, meaning):
        rows.append({"diagnostic": name, "value": value, "what_it_means": meaning})

    rec("n_rows", len(df), "rows after drop_duplicates('safetyreportid')")

    g = df[df.companynumb.notna() & (df.companynumb != "")]
    grp = g.groupby("companynumb").safetyreportid.nunique()
    multi = grp[grp > 1]
    rec("companynumb_groups_spanning_multiple_report_ids", int(len(multi)),
        "A manufacturer report number shared by more than one safetyreportid. These "
        "are candidate same-case resubmissions that `drop_duplicates(safetyreportid)` "
        "does NOT remove. companynumb is a manufacturer report number, not a case id, "
        "so this is an upper bound on duplication, not a count of duplicates.")
    rec("reports_inside_those_groups",
        int(g[g.companynumb.isin(multi.index)].shape[0]),
        "How many rows sit inside those groups.")

    # safetyreportid 가 '사례번호-개정번호' 형태인 경우
    sid = df.safetyreportid.astype(str)
    rev = sid.str.contains("-", regex=False)
    base = sid.str.split("-").str[0]
    rec("report_ids_with_revision_suffix", int(rev.sum()),
        "safetyreportid values of the form caseid-revision. Two revisions of one case "
        "differ only in the suffix, so BOTH survive id-based dedup.")
    rec("distinct_case_ids_before_suffix", int(base.nunique()),
        "Distinct ids once the revision suffix is dropped. The gap against n_rows is "
        "how many rows are extra revisions of a case already present.")

    # 근사 중복
    key = ["companynumb", "receivedate", "patientsex", "age_years", "reactions_all"]
    approx = int(df.duplicated(subset=key, keep=False).sum())
    rec("approximate_duplicate_rows", approx,
        "Rows sharing (companynumb, receivedate, sex, age, full reaction list). Counted "
        "and reported, NOT removed: without a case identifier removal could delete "
        "genuinely distinct reports.")

    # 완전일치 분류 영향 범위
    rec("rows_with_n_opioids_zero", int((df.n_opioids == 0).sum()),
        "Every row was selected by a TOKEN query naming an opioid, so this is not a "
        "collection error: the n_opioids column was filled by EXACT string matching "
        "on medicinalproduct and therefore misses salts and combination products "
        "(CODEINE PHOSPHATE, ACETAMINOPHEN AND CODEINE). Do NOT stratify by "
        "n_opioids / n_benzos / opioids_present / benzos_present. Drug-level "
        "stratification must come from the API token queries in 03a3.")
    rec("rows_with_both_present_under_exact_match",
        int(((df.n_opioids > 0) & (df.n_benzos > 0)).sum()),
        "What a reader would wrongly treat as the census if they filtered on these "
        "columns. The census itself is the full row count above.")

    out = pd.DataFrame(rows)
    out["source_file"] = "03_faers_reports.parquet"
    out["retrieved_date"] = RETRIEVED
    out.to_csv(os.path.join(DATA, "03_faers_dedup_diagnostics.csv"),
               index=False, encoding="utf-8-sig")
    print("\n중복,분류 진단")
    print(out[["diagnostic", "value"]].to_string(index=False))
    return out


def limitation_patch():
    """99 가 manifest 를 다시 쓸 때 덧붙일 한계 문구."""
    rows = [
        {"file": "03_faers_global.csv", "append_limitation": TOKEN_LIMITATION},
        {"file": "03_faers_single_counts.csv", "append_limitation": TOKEN_LIMITATION},
        {"file": "03_faers_ao_global.csv", "append_limitation": TOKEN_LIMITATION},
        {"file": "03_faers_ao_grid.csv", "append_limitation": TOKEN_LIMITATION},
        {"file": "03_faers_ao_grid_coverage.csv",
         "append_limitation": "complete=False rows are cells that were never queried "
                              "because n_pair_reports was 0 (MIN_PAIR=1), not cells "
                              "whose terms were partially fetched."},
        {"file": "03_faers_reports.parquet",
         "append_limitation":
             "record_unit is one report SELECTED BY A TOKEN QUERY naming at least one "
             "grid opioid and one grid benzodiazepine. The n_opioids / n_benzos / "
             "opioids_present / benzos_present columns were filled by EXACT string "
             "matching and are a subset only: 70,331 rows show n_opioids=0 although "
             "the query matched. Do not stratify by them. Deduplication is by "
             "safetyreportid only; FAERS same-case resubmissions under different "
             "report ids are NOT removed (see 03_faers_dedup_diagnostics.csv). " +
             TOKEN_LIMITATION},
        {"file": "01_incb_targets.csv",
         "append_limitation":
             "record_unit is one substance (27 unique INN; no substance holds two grid "
             "roles). The 27 were chosen by the analyst to give a full opioid x "
             "benzodiazepine/z-drug grid of co-prescribed, internationally controlled "
             "substances with US labels; selection was manual, but every lookup after "
             "selection is mechanical and misses are recorded in 01_incb_missing.csv."},
    ]
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA, "_manifest_limitation_patch.csv"),
              index=False, encoding="utf-8-sig")
    print("\n한계 문구 패치 %d건 기록 (99 가 반영)" % len(df))


if __name__ == "__main__":
    repair_single_counts()
    dedup_diagnostics()
    limitation_patch()
    print("\n요청 %d회" % NREQ[0])
