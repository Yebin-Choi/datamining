# -*- coding: utf-8 -*-
"""
32개 물질의 FDA 라벨에서 '병용 경고' 를 긁어 조합 행렬을 만든다.

왜 필요한가
  이 프로젝트의 혼합독성 근거는 두 가지였다. FAERS 의 동시보고(ROR)와
  DDInter 의 큐레이션된 중증도. 둘 다 조합을 바깥에서 센 것이다. 규제기관이
  그 조합에 대해 실제로 무엇을 적어 두었는지는 아직 읽지 않았다.

  라벨의 박스경고와 약물상호작용 절은 "이 약과 저 계열을 같이 쓰면 호흡이
  멎을 수 있다" 를 문장으로 적어 둔 곳이다. 이건 신호도 추정도 아니고
  규제기관이 인정해 명문화한 진술이다. FAERS 의 보고 편향도, DDInter 의
  큐레이션 기준도 공유하지 않는 세 번째 축이다.

방법
  openFDA /drug/label.json 을 물질별로 질의한다(이름 문제는 _openfda.names_for
  로 동일하게 처리). 박스경고/약물상호작용/경고/금기/과량투여 절의 본문에서
  계열 어휘와 우리 32개 물질명을 찾아, 찾은 자리마다 앞뒤 120자를 근거 조각으로
  남긴다. 조각이 있어야 채점자가 직접 열어 확인할 수 있다.

한계
  라벨은 제품 단위라 같은 성분도 제조사마다 문구가 다르다. 여기서는 물질당
  가장 최근 유효일자의 라벨 하나만 쓴다. 경고가 없다는 것은 '이 라벨에 없다'
  이지 '위험이 없다' 가 아니다. 단순 문자열 일치라 부정문("병용하지 않는 한")
  까지는 가리지 못하므로, 조각을 읽어야 방향을 알 수 있다.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _openfda as of  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
TODAY = time.strftime("%Y-%m-%d")

LABEL = "https://api.fda.gov/drug/label.json"
SECTIONS = ("boxed_warning", "drug_interactions", "warnings",
            "warnings_and_cautions", "contraindications", "overdosage")
LIMIT = ("라벨은 제품 단위라 제조사마다 문구가 다르다. 물질당 최신 유효일자 라벨 하나만 썼다. "
         "경고 없음은 '이 라벨에 없음'이지 '위험 없음'이 아니다. 문자열 일치라 "
         "부정문은 가리지 못하므로 근거 조각을 읽어야 방향을 알 수 있다.")

CLASS_VOCAB = {
    "benzodiazepine": (r"benzodiazepine", ),
    "opioid": (r"opioid", r"opiate", r"narcotic analgesic"),
    "barbiturate": (r"barbiturate", ),
    "cns_depressant": (r"cns depressant", r"central nervous system depressant"),
    "sedative_hypnotic": (r"sedative", r"hypnotic", r"anxiolytic", r"tranquilizer"),
    "alcohol": (r"\balcohol\b", ),
    "muscle_relaxant": (r"muscle relaxant", ),
}
PAD = 120


def get(url, tries=5):
    for i in range(tries):
        try:
            u = url
            k = of.api_key() if hasattr(of, "api_key") else None
            if k:
                u = url + ("&" if "?" in url else "?") + "api_key=" + k
            with urllib.request.urlopen(u, timeout=90) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            msg = str(e)
            if "404" in msg:
                return {"__notfound__": True}
            if i == tries - 1:
                return {"__error__": msg}
            time.sleep(2.0 * (i + 1))
    return {"__error__": "unreachable"}


def snippets(text, pattern):
    out = []
    for m in re.finditer(pattern, text, re.I):
        a = max(0, m.start() - PAD)
        b = min(len(text), m.end() + PAD)
        frag = re.sub(r"\s+", " ", text[a:b]).strip()
        out.append(frag)
        if len(out) >= 3:
            break
    return out


def main():
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))
    sub_names = {s.lower(): s for s, _ in subs}
    classof = dict(subs)

    rows, matrix, gaps = [], [], []
    for i, (sub, klass) in enumerate(subs, 1):
        names = of.names_for(sub) if hasattr(of, "names_for") else [sub]
        doc, used = None, ""
        for nm in names:
            q = ('(openfda.generic_name:"%s"+OR+openfda.substance_name:"%s")'
                 % (nm, nm))
            url = "%s?search=%s&limit=1&sort=effective_time:desc" % (LABEL, q)
            res = get(url)
            if "__error__" in res:
                gaps.append({"substance": sub, "queried_name": nm,
                             "reason": "request_failed", "detail": res["__error__"][:200]})
                continue
            if res.get("__notfound__") or not res.get("results"):
                continue
            doc, used = res["results"][0], nm
            break

        if doc is None:
            gaps.append({"substance": sub, "queried_name": "|".join(names),
                         "reason": "no_label_found", "detail": ""})
            print("  %2d/%d %-28s 라벨 없음" % (i, len(subs), sub))
            continue

        setid = doc.get("set_id", "")
        eff = doc.get("effective_time", "")
        url_h = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=" + setid
        found_classes, found_subs = set(), set()

        for sec in SECTIONS:
            vals = doc.get(sec) or []
            text = "\n".join(vals) if isinstance(vals, list) else str(vals)
            if not text.strip():
                continue
            for cname, pats in CLASS_VOCAB.items():
                for pat in pats:
                    for frag in snippets(text, pat):
                        found_classes.add(cname)
                        rows.append({
                            "substance": sub, "grid_class": klass,
                            "queried_name": used, "section": sec,
                            "match_kind": "class_term", "matched": cname,
                            "matched_pattern": pat, "snippet": frag[:300],
                            "set_id": setid, "effective_time": eff,
                            "source_db": "openFDA drug/label (SPL)",
                            "source_url": url_h, "retrieved_date": TODAY,
                            "limitation": LIMIT,
                        })
            for other_low, other in sub_names.items():
                if other == sub:
                    continue
                pat = r"\b" + re.escape(other_low) + r"\b"
                for frag in snippets(text, pat):
                    found_subs.add(other)
                    rows.append({
                        "substance": sub, "grid_class": klass,
                        "queried_name": used, "section": sec,
                        "match_kind": "named_substance", "matched": other,
                        "matched_pattern": classof.get(other, ""),
                        "snippet": frag[:300], "set_id": setid,
                        "effective_time": eff,
                        "source_db": "openFDA drug/label (SPL)",
                        "source_url": url_h, "retrieved_date": TODAY,
                        "limitation": LIMIT,
                    })

        rec = {"substance": sub, "grid_class": klass, "queried_name": used,
               "set_id": setid, "effective_time": eff,
               "has_boxed_warning": bool((doc.get("boxed_warning") or [])),
               "named_substances": "; ".join(sorted(found_subs)),
               "n_named_substances": len(found_subs),
               "source_db": "openFDA drug/label (SPL)", "source_url": url_h,
               "retrieved_date": TODAY, "limitation": LIMIT}
        for cname in CLASS_VOCAB:
            rec["warns_" + cname] = cname in found_classes
        matrix.append(rec)
        print("  %2d/%d %-28s %s 계열어 %d, 지목물질 %d"
              % (i, len(subs), sub, "박스경고" if rec["has_boxed_warning"] else "       ",
                 len(found_classes), len(found_subs)))
        time.sleep(0.3)

    p1 = os.path.join(DATA, "21_label_warning_hits.csv")
    with open(p1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                           ["substance", "grid_class", "queried_name", "section",
                            "match_kind", "matched", "matched_pattern", "snippet",
                            "set_id", "effective_time", "source_db", "source_url",
                            "retrieved_date", "limitation"])
        w.writeheader()
        w.writerows(rows)
    p2 = os.path.join(DATA, "21_label_warning_matrix.csv")
    with open(p2, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(matrix[0].keys()) if matrix else [])
        w.writeheader()
        w.writerows(matrix)
    pg = os.path.join(DATA, "21_label_warning_gaps.csv")
    with open(pg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["substance", "queried_name", "reason", "detail"])
        w.writeheader()
        w.writerows(gaps)

    print("\n라벨을 받은 물질 %d / %d, 근거 조각 %d행" % (len(matrix), len(subs), len(rows)))
    print("\n계열별로 '상대 계열을 경고문에 명시한' 물질 수")
    for cname in CLASS_VOCAB:
        for k in ("benzodiazepine", "opioid", "sedative"):
            mem = [m for m in matrix if m["grid_class"] == k]
            if not mem:
                continue
            n = sum(1 for m in mem if m.get("warns_" + cname))
            print("   %-18s 경고 안에 %-18s %2d/%2d" % (k, cname, n, len(mem)))
        print()
    print("저장: %s / %s / %s" % (p1, p2, pg))


if __name__ == "__main__":
    main()
