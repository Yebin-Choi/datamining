# -*- coding: utf-8 -*-
"""
SIDER 로 '라벨에 적힌 부작용'을 받아 FAERS 신호와 나란히 둔다.

왜 필요한가
  FAERS 비례보고비(ROR)는 "무엇이 같이 보고되었는가" 를 잰다. 보고는 의사와
  환자와 언론의 주목을 받는다. 그래서 FAERS 만으로는 신호가 약리학인지
  주목인지 가를 수 없다. SIDER 는 의약품 라벨(첨부문서)에서 추출한 부작용
  목록이라, "제조사와 규제기관이 이 약의 부작용으로 인정해 적어 둔 것" 이다.
  보고 편향을 공유하지 않는 독립 축이다.

  같은 MedDRA 용어 20개를 두 자료에서 각각 보면, 우리 호흡 신호가 라벨에도
  있는지 아니면 FAERS 에만 있는지가 갈린다. 이건 어느 한쪽이 맞다는 문제가
  아니라, 두 자료가 서로 다른 것을 잰다는 사실을 드러내는 대조다.

방법
  SIDER 4.1 배포 파일(meddra_all_se, meddra_freq, drug_names, drug_atc)을
  내려받아, STITCH 평면 CID 를 PubChem CID 로 되돌리고 물질명과 CID 양쪽으로
  맞춘다. 맞지 않은 물질은 지우지 않고 '라벨 기록 없음' 으로 남긴다.

한계
  라벨에 없다고 부작용이 없는 것이 아니다. 오래된 물질이나 미국 미등재 물질은
  SIDER 에 아예 없다. SIDER 4.1 은 2015년 배포본이라 그 뒤의 라벨 변경은
  반영되지 않는다. 특히 2016년 FDA 의 오피오이드-벤조디아제핀 병용 박스경고는
  SIDER 시점 이후다. 빈도는 라벨이 적은 것일 뿐 발생률 추정치가 아니다.
"""
import csv
import gzip
import os
import re
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
SID = os.path.join(DATA, "_parts", "sider")
TODAY = time.strftime("%Y-%m-%d")

LIMIT = ("SIDER 4.1 은 2015년 배포본이다. 라벨에 없다고 부작용이 없는 것이 아니고, "
         "2016년 FDA 오피오이드-벤조디아제핀 병용 박스경고는 이 시점 이후라 반영되지 않는다. "
         "빈도는 라벨 기재값이지 발생률 추정치가 아니다.")

ALIAS = {
    "gamma-hydroxybutiric acid": ["sodium oxybate", "gamma-hydroxybutyric acid",
                                  "oxybate"],
    "pethidine": ["meperidine"], "methylphenobarbital": ["mephobarbital"],
    "dihydrocodeine": ["dihydrocodeine"],
}


def stitch_to_cid(s):
    m = re.match(r"^CID(\d+)$", s.strip())
    if not m:
        return None
    n = int(m.group(1))
    return n - 100000000 if n >= 100000000 else n


def read_terms():
    p = os.path.join(DATA, "03e_single_outcomes.csv")
    with open(p, encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        rows = list(rd)
    terms = {}
    for r in rows:
        t = (r.get("reaction_pt") or "").strip()
        if t:
            terms[t.upper()] = (r.get("ao_group") or "").strip()
    return terms


def main():
    need = []
    for fn in ("meddra_all_se.tsv.gz", "drug_names.tsv"):
        if not os.path.exists(os.path.join(SID, fn)):
            need.append(fn)
    if need:
        raise SystemExit("SIDER 파일이 없다: " + ", ".join(need))

    subs = {}
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs[r["substance"].strip().lower()] = r.get("grid_class", "").strip()

    # 물질 -> PubChem CID (01 층에서 이미 확정한 값)
    cid_of = {}
    for fn in ("01_incb_targets.csv", "01b_third_class.csv"):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                nm = (r.get("requested_name") or r.get("substance") or "").strip().lower()
                cid = (r.get("pubchem_cid") or "").strip()
                if nm in subs and cid.isdigit():
                    cid_of[nm] = int(cid)

    # SIDER 이름 사전
    name_rows = []
    with open(os.path.join(SID, "drug_names.tsv"), encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                name_rows.append((parts[0].strip(), parts[1].strip()))

    stitch_of = {}       # 물질 -> set(STITCH flat id)
    matched_by = {}
    for sub in subs:
        wanted = set([sub] + [a.lower() for a in ALIAS.get(sub, [])])
        hits = set()
        how = ""
        for sid_, nm in name_rows:
            if nm.lower() in wanted:
                hits.add(sid_)
                how = "name"
        if not hits and sub in cid_of:
            target = cid_of[sub]
            for sid_, nm in name_rows:
                c = stitch_to_cid(sid_)
                if c == target:
                    hits.add(sid_)
                    how = "pubchem_cid"
        if hits:
            stitch_of[sub] = hits
            matched_by[sub] = how

    print("SIDER 에서 찾은 물질 %d / %d" % (len(stitch_of), len(subs)))
    missing = sorted(set(subs) - set(stitch_of))
    print("못 찾은 물질 %d개: %s" % (len(missing), ", ".join(missing)))

    want_ids = {}
    for sub, ids in stitch_of.items():
        for i in ids:
            want_ids.setdefault(i, set()).add(sub)

    terms = read_terms()
    rows, allrows = [], []
    with gzip.open(os.path.join(SID, "meddra_all_se.tsv.gz"), "rt",
                   encoding="utf-8", errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 6:
                continue
            flat = p[0].strip()
            if flat not in want_ids:
                continue
            mtype, se = p[3].strip(), p[5].strip()
            if mtype != "PT":
                continue
            for sub in want_ids[flat]:
                rec = {
                    "substance": sub, "grid_class": subs[sub],
                    "stitch_flat_id": flat, "matched_by": matched_by[sub],
                    "umls_cui": p[4].strip(),
                    "side_effect_pt": se.upper(),
                    "in_our_outcome_terms": se.upper() in terms,
                    "ao_group": terms.get(se.upper(), ""),
                    "source_db": "SIDER 4.1 (meddra_all_se, label-derived)",
                    "source_url": "https://sideeffects.embl.de/drugs/%d/"
                                  % (stitch_to_cid(flat) or 0),
                    "retrieved_date": TODAY, "limitation": LIMIT,
                }
                allrows.append(rec)
                if rec["in_our_outcome_terms"]:
                    rows.append(rec)

    cols = list(allrows[0].keys()) if allrows else [
        "substance", "grid_class", "stitch_flat_id", "matched_by", "umls_cui",
        "side_effect_pt", "in_our_outcome_terms", "ao_group", "source_db",
        "source_url", "retrieved_date", "limitation"]
    p1 = os.path.join(DATA, "20_sider_all_effects.csv")
    with open(p1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(allrows)
    p2 = os.path.join(DATA, "20_sider_our_terms.csv")
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # 커버리지: 물질 x 결과어 격자에서 라벨에 적힌 칸
    cov = []
    have = {(r["substance"], r["side_effect_pt"]) for r in rows}
    for sub in sorted(subs):
        for t, g in sorted(terms.items()):
            cov.append({"substance": sub, "grid_class": subs[sub],
                        "reaction_pt": t, "ao_group": g,
                        "in_sider_label": (sub, t) in have,
                        "substance_in_sider": sub in stitch_of,
                        "source_db": "SIDER 4.1", "retrieved_date": TODAY,
                        "limitation": LIMIT})
    p3 = os.path.join(DATA, "20_sider_coverage.csv")
    with open(p3, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0].keys()))
        w.writeheader()
        w.writerows(cov)

    print("\nSIDER 부작용 행 %d (PT), 그 중 우리 결과어 %d행" % (len(allrows), len(rows)))
    byclass = {}
    for r in rows:
        byclass.setdefault((r["grid_class"], r["ao_group"]), set()).add(
            (r["substance"], r["side_effect_pt"]))
    print("\n계열 x 결과축별로 라벨에 적힌 (물질,용어) 칸 수")
    for k in sorted(byclass):
        print("   %-16s %-16s %d" % (k[0], k[1] or "(미분류)", len(byclass[k])))

    print("\n호흡 결과어가 라벨에 적힌 물질")
    for t in sorted({r["side_effect_pt"] for r in rows if r["ao_group"] == "respiratory"}):
        who = sorted({r["substance"] for r in rows if r["side_effect_pt"] == t})
        print("   %-26s %d개: %s" % (t, len(who), ", ".join(who)))
    print("\n저장: %s / %s / %s" % (p1, p2, p3))


if __name__ == "__main__":
    main()
