# -*- coding: utf-8 -*-
"""
openFDA 의 남은 두 엔드포인트를 채운다: NDC 제품 목록과 Drugs@FDA 승인 이력.

왜 필요한가
  FDA 쪽에서 이미 쓴 것은 FAERS(부작용 보고), 라벨(SPL), 약물유전체 표,
  약물상호작용 지표 표다. 그런데 두 가지가 비어 있었다.

  1. /drug/ndc.json : 지금 실제로 유통되는 제품이 무엇인가. 제형과 투여경로가
     들어 있다. 이게 있어야 "미다졸람은 주사제라 Part D 처방량이 낮다" 같은
     해석을 추측이 아니라 자료로 말할 수 있다. 26 의 한계를 메우는 자료다.

  2. /drug/drugsfda.json : 언제 승인되었나. 37 과 21 에서 "라벨 경고의 유무는
     위험이 아니라 규제가 주목한 시점을 반영한다" 고 했는데, 그 '시점' 을
     승인 연도로 직접 재야 그 말이 근거를 얻는다. 2016년 병용 박스경고보다
     한참 전에 승인된 약과 그 뒤에 라벨이 갱신된 약은 다르다.

한계
  NDC 는 등재된 포장 단위라 제품 수가 많다고 처방이 많은 것이 아니다.
  Drugs@FDA 는 미국 승인만 담는다. 미국 미등재 물질(티리딘, 플루니트라제팜 등)은
  두 엔드포인트 모두에 없고, 없음은 '미국에 없음' 이지 '존재하지 않음' 이 아니다.
  최초 승인 연도는 신청(application) 단위라 성분의 최초 시판 연도와 다를 수 있다.
"""
import csv
import json
import os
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

NDC = "https://api.fda.gov/drug/ndc.json"
DFDA = "https://api.fda.gov/drug/drugsfda.json"
LIMIT = ("NDC 는 등재 포장 단위라 제품 수가 처방량이 아니다. Drugs@FDA 는 미국 승인만 담는다. "
         "없음은 '미국에 없음'이지 '존재하지 않음'이 아니다. 최초 승인 연도는 신청 단위다.")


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


def main():
    subs = []
    with open(os.path.join(DATA, "03d_class_singles.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            subs.append((r["substance"].strip(), r.get("grid_class", "").strip()))

    prod, appr, gaps = [], [], []
    for i, (sub, klass) in enumerate(subs, 1):
        names = of.names_for(sub) if hasattr(of, "names_for") else [sub]

        # ── NDC: 유통 제품 ───────────────────────────────────────────────
        routes, forms, marketing = set(), set(), set()
        nprod = 0
        used = ""
        for nm in names:
            q = '(generic_name:"%s"+OR+active_ingredients.name:"%s")' % (nm, nm)
            res = get("%s?search=%s&limit=200" % (NDC, urllib.parse.quote(q, safe='():"+')))
            if "__error__" in res:
                gaps.append({"substance": sub, "endpoint": "ndc", "queried_name": nm,
                             "reason": "request_failed", "detail": res["__error__"][:200]})
                continue
            if res.get("__notfound__") or not res.get("results"):
                continue
            used = nm
            for d in res["results"]:
                nprod += 1
                for rt in (d.get("route") or []):
                    routes.add(rt)
                if d.get("dosage_form"):
                    forms.add(d["dosage_form"])
                if d.get("marketing_category"):
                    marketing.add(d["marketing_category"])
            break
        if nprod == 0:
            gaps.append({"substance": sub, "endpoint": "ndc",
                         "queried_name": "|".join(names),
                         "reason": "no_marketed_product", "detail": ""})
        else:
            prod.append({
                "substance": sub, "grid_class": klass, "queried_name": used,
                "n_products_listed": nprod,
                "routes": "; ".join(sorted(routes)),
                "dosage_forms": "; ".join(sorted(forms)[:10]),
                "marketing_categories": "; ".join(sorted(marketing)),
                "is_injectable_only": bool(routes) and routes.issubset(
                    {"INTRAVENOUS", "INTRAMUSCULAR", "SUBCUTANEOUS",
                     "INTRAVENOUS; INTRAMUSCULAR", "PARENTERAL"}),
                "has_oral": any("ORAL" in r for r in routes),
                "source_db": "openFDA /drug/ndc.json",
                "source_url": "https://api.fda.gov/drug/ndc.json?search=generic_name:"
                              + urllib.parse.quote('"%s"' % (used or sub)),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })

        # ── Drugs@FDA: 승인 이력 ─────────────────────────────────────────
        years, apps, sponsors = [], set(), set()
        used2 = ""
        for nm in names:
            q = '(openfda.generic_name:"%s"+OR+openfda.substance_name:"%s")' % (nm, nm)
            res = get("%s?search=%s&limit=100" % (DFDA, urllib.parse.quote(q, safe='():"+')))
            if "__error__" in res:
                gaps.append({"substance": sub, "endpoint": "drugsfda",
                             "queried_name": nm, "reason": "request_failed",
                             "detail": res["__error__"][:200]})
                continue
            if res.get("__notfound__") or not res.get("results"):
                continue
            used2 = nm
            for d in res["results"]:
                apps.add(d.get("application_number", ""))
                if d.get("sponsor_name"):
                    sponsors.add(d["sponsor_name"])
                for s in (d.get("submissions") or []):
                    dt = (s.get("submission_status_date") or "")
                    if (s.get("submission_type") == "ORIG"
                            and s.get("submission_status") == "AP" and len(dt) >= 4):
                        years.append(int(dt[:4]))
            break
        if not years and not apps:
            gaps.append({"substance": sub, "endpoint": "drugsfda",
                         "queried_name": "|".join(names),
                         "reason": "no_us_approval_record", "detail": ""})
        else:
            appr.append({
                "substance": sub, "grid_class": klass, "queried_name": used2,
                "n_applications": len(apps),
                "first_original_approval_year": min(years) if years else "",
                "last_original_approval_year": max(years) if years else "",
                "approved_before_2016_boxed_warning":
                    (min(years) < 2016) if years else "",
                "n_sponsors": len(sponsors),
                "source_db": "openFDA /drug/drugsfda.json",
                "source_url": "https://api.fda.gov/drug/drugsfda.json?search="
                              "openfda.generic_name:"
                              + urllib.parse.quote('"%s"' % (used2 or sub)),
                "retrieved_date": TODAY, "limitation": LIMIT,
            })
        print("  %2d/%d %-28s 제품 %-4d 승인신청 %-3d 최초승인 %s"
              % (i, len(subs), sub, nprod, len(apps),
                 min(years) if years else "없음"))
        time.sleep(0.3)

    def dump(name, data, cols=None):
        p = os.path.join(DATA, name)
        c = cols or (list(data[0].keys()) if data else [])
        with open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=c, restval="")
            w.writeheader()
            w.writerows(data)
        return p

    p1 = dump("28_fda_marketed_products.csv", prod)
    p2 = dump("28_fda_approvals.csv", appr)
    p3 = dump("28_fda_products_gaps.csv", gaps,
              ["substance", "endpoint", "queried_name", "reason", "detail"])

    print("\n유통 제품이 확인된 물질 %d, 승인 이력이 확인된 물질 %d / %d"
          % (len(prod), len(appr), len(subs)))
    inj = [r["substance"] for r in prod if r["is_injectable_only"]]
    print("주사제만 있는 물질 %d개: %s" % (len(inj), ", ".join(inj) or "없음"))
    noor = [r["substance"] for r in prod if not r["has_oral"]]
    print("경구제가 없는 물질 %d개: %s" % (len(noor), ", ".join(noor) or "없음"))
    pre = [r["substance"] for r in appr
           if r["approved_before_2016_boxed_warning"] is True]
    print("2016년 병용 박스경고보다 먼저 승인된 물질 %d / %d"
          % (len(pre), len([r for r in appr if r["first_original_approval_year"]])))
    print("저장: %s / %s / %s" % (p1, p2, p3))


if __name__ == "__main__":
    main()
