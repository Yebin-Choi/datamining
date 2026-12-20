# -*- coding: utf-8 -*-
"""
60b: 60_cyp_interaction_magnitude.csv 의 AUC 비 행을 한 줄씩 손으로 검수한 결과를
     별도 표로 남긴다.

왜 별도 파일인가
    60 번 산출물 자체는 수집물이므로 조용히 고치지 않는다. 60 번은 자기 limitation
    칸에 "48 행 중 4 행이 틀렸다" 는 집계만 적어 두었는데, 어느 행이 틀렸는지가
    행에 붙어 있지 않다. 그래서 보고서를 쓰는 쪽이 개별 숫자를 인용할 수 없다.
    이 레이어는 48 행 각각에 판정을 붙여, 인용 가능한 행과 아닌 행을 가른다.

판정은 value_context (검색으로 받아 온 초록/라벨 문장) 를 읽어서 내린 것이고,
판정 근거 문장을 그대로 같이 적는다. 숫자를 새로 만들지 않는다.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
SRC = os.path.join(DATA, "60_cyp_interaction_magnitude.csv")
OUT = os.path.join(DATA, "60b_auc_row_audit.csv")

# (victim, perpetrator, value_raw, source_id 앞부분) -> (판정, 사유, 바른 값)
#   wrong      : 그 숫자는 이 약물의 AUC 비가 아니다. 인용 금지.
#   qualified  : 숫자는 맞지만 단서 없이 인용하면 안 된다.
# 사유는 value_context 에 실제로 적혀 있는 말로만 쓴다.
VERDICTS = {
    ("TRIAZOLAM", "grapefruit juice", "25%"): (
        "wrong",
        "25% 는 Cmax 증가분이다. 같은 문장이 AUC 는 48% 증가라고 따로 적고 있다 "
        "('increased the maximum plasma concentration of triazolam by 25%, "
        "increased the area under the concentration curve by 48%').",
        "1.48",
    ),
    ("METHADONE", "voriconazole", "37.7%"): (
        "wrong",
        "37.7% 는 47.2% 의 90% 신뢰구간 하한이다 ('47.2% (90% confidence "
        "intervals [CI]: 37.7%, 57.4%)'). 점추정값이 아니다.",
        "",
    ),
    ("BUPRENORPHINE", "voriconazole", "1.37-fold"): (
        "wrong",
        "1.37 은 Cmax 와 반감기 값이다. 같은 문장에서 AUC 증가분은 1.80 배로 "
        "따로 적혀 있다 ('AUC 0-inf of buprenorphine 1.80-fold ... Cmax 1.37-fold').",
        "",
    ),
    ("BUPRENORPHINE", "ritonavir", "80%"): (
        "wrong",
        "80% 감소는 부프레노르핀이 아니라 그 일차 대사체 norBUP 의 AUC 다 "
        "('an 80% reduction in the area under the curve AUC of the primary BUP "
        "metabolite, norBUP'). 모약물 노출은 이 문장에서 변하지 않았다고 적혀 있다.",
        "",
    ),
    ("PETHIDINE", "cimetidine", "23%"): (
        "wrong",
        "23% 감소는 페치딘이 아니라 대사체 노르페치딘의 AUC 다 ('a 23% reduction "
        "in norpethidine area under the curve'). 페치딘 자체의 AUC 비가 아니다.",
        "",
    ),
    ("DIAZEPAM", "erythromycin", "63%"): (
        "wrong",
        "63% 는 42 시간 시점의 혈장 농도 증가분이지 AUC 가 아니다 ('the "
        "concentration of diazepam in plasma at 42 hr by 63%'). 같은 문장의 "
        "AUC 증가분은 15% 이고 그쪽은 별도 행으로 이미 들어가 있다.",
        "",
    ),
    ("MIDAZOLAM", "fluoxetine", "13.4%"): (
        "qualified",
        "문장이 이 변화를 유의하지 않다고 명시한다 ('no significant change in "
        "midazolam AUC as a result of fluoxetine (13.4% decrease)'). 방향만 읽고 "
        "크기는 읽지 않는다.",
        "",
    ),
    ("MIDAZOLAM", "ritonavir", "ratio >2"): (
        "qualified",
        "'>2' 는 절단된 하한이다. 또한 가해 약물은 리토나비르 단독이 아니라 "
        "nirmatrelvir/ritonavir 합제다.",
        "",
    ),
    ("TRIAZOLAM", "ritonavir", "20-fold"): (
        "qualified",
        "'more than 20-fold' 이므로 20 은 절단된 하한이다. 20 배 그 자체가 "
        "측정값인 것처럼 쓰면 안 된다.",
        "",
    ),
}

# 같은 연구가 가해 약물 이름 표기만 달라 두 번 들어온 경우
ALIASES = {"rifampicin": "rifampin"}

COLUMNS = [
    "audit_row_key", "victim_drug", "perpetrator", "value_raw", "ratio",
    "source_db", "source_id",
    "audit_verdict", "audit_reason", "corrected_ratio",
    "duplicate_of", "duplicate_basis",
    "audited_by", "audited_date", "value_context", "limitation",
]

LIMIT = ("이 표는 60_cyp_interaction_magnitude.csv 의 AUC 비 행을 value_context 에 "
         "적힌 원문 문장과 대조해 한 행씩 검수한 결과다. verdict 가 wrong 인 행의 "
         "숫자는 그 약물의 AUC 비가 아니므로 보고서에 인용하면 안 되고, qualified 인 "
         "행은 적힌 단서를 같이 쓰지 않으면 인용하면 안 된다. 검수는 받아 온 문장만 "
         "근거로 한 것이고 원논문 본문을 열어 본 것이 아니다. 그래서 verdict 가 ok 인 "
         "행도 '문장 수준에서 귀속이 맞다' 는 뜻이지 그 연구 설계가 타당하다는 뜻은 "
         "아니다.")


def main():
    if not os.path.exists(SRC):
        sys.exit("없음: %s" % SRC)
    with open(SRC, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r.get("endpoint") == "AUC" and (r.get("ratio") or "").strip()]

    seen = {}
    out = []
    for i, r in enumerate(rows):
        victim = (r.get("victim_drug") or "").strip()
        perp = (r.get("perpetrator") or "").strip()
        raw = (r.get("value_raw") or "").strip()
        sid = (r.get("source_id") or "").strip()
        key = "%s|%s|%s" % (victim, perp, raw)

        verdict, reason, fixed = VERDICTS.get((victim, perp, raw),
                                              ("ok", "", ""))
        if verdict == "ok":
            reason = ("value_context 의 문장이 이 숫자를 이 약물의 AUC 변화로 "
                      "직접 귀속시킨다.")

        # 중복 판정: 같은 출처 + 같은 피해약물 + 같은 값, 가해약물 이름은 별칭 통일
        perp_norm = ALIASES.get(perp.lower(), perp.lower())
        dkey = (victim, perp_norm, raw, sid)
        dup_of, dup_basis = "", ""
        if dkey in seen:
            dup_of = seen[dkey]
            dup_basis = ("같은 출처(%s)에서 같은 값이 다시 들어왔다. "
                         "가해 약물 표기만 다른 경우를 포함한다." % (sid or "출처 미상"))
        else:
            seen[dkey] = "auc%02d" % i

        out.append({
            "audit_row_key": "auc%02d" % i,
            "victim_drug": victim,
            "perpetrator": perp,
            "value_raw": raw,
            "ratio": r.get("ratio", ""),
            "source_db": r.get("source_db", ""),
            "source_id": sid,
            "audit_verdict": verdict,
            "audit_reason": reason,
            "corrected_ratio": fixed,
            "duplicate_of": dup_of,
            "duplicate_basis": dup_basis,
            "audited_by": "this repository, by reading value_context",
            "audited_date": "2026-12-19",
            "value_context": r.get("value_context", ""),
            "limitation": LIMIT,
        })
        _ = key

    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(out)

    nw = sum(1 for r in out if r["audit_verdict"] == "wrong")
    nq = sum(1 for r in out if r["audit_verdict"] == "qualified")
    nd = sum(1 for r in out if r["duplicate_of"])
    print("AUC 비 행 %d 개 검수 -> %s" % (len(out), OUT))
    print("  wrong %d / qualified %d / ok %d" % (nw, nq, len(out) - nw - nq))
    print("  이 중 중복 행 %d (같은 연구가 두 번 들어온 것)" % nd)
    print("")
    for r in out:
        if r["audit_verdict"] != "ok":
            print("  [%s] %-14s x %-17s %-10s -> %s"
                  % (r["audit_row_key"], r["victim_drug"], r["perpetrator"],
                     r["value_raw"], r["audit_verdict"]))

    # 검수 후 남는 약물 수 (60 번이 말한 '12 / 32' 가 몇으로 바뀌는가)
    ok_victims = {r["victim_drug"] for r in out
                  if r["audit_verdict"] == "ok" and not r["duplicate_of"]}
    print("")
    print("== 검수를 통과한 AUC 비를 하나라도 가진 격자 약물: %d 종 ==" % len(ok_victims))
    print("  " + ", ".join(sorted(ok_victims)))
    lost = ({r["victim_drug"] for r in out} - ok_victims)
    if lost:
        print("  검수 후 근거 행이 하나도 남지 않은 약물: " + ", ".join(sorted(lost)))


if __name__ == "__main__":
    main()
