# -*- coding: utf-8 -*-
"""53 의 `interpretation` 방향이 **결과 문장**에서 왔는지 손으로 대조한다.

왜 있는가
---------
`53_measured_synergy.csv` 는 각 논문의 상호작용 방향을 `interpretation` 에
적는다. 그런데 PMID 2826762 을 다시 읽다가, 저장된 근거(`metric_value_context`)가
초록의 **설계 문장**이라는 것을 알았다.

    저장된 것 : "...were used to test for dose-addition of ... deltamethrin ...
                 with compounds active at the GABA-A receptor complex"
    실제 결과 : "Results from the interaction studies indicate dose-addition of
                 the effects of picrotoxin and deltamethrin ...
                 **Additivity of dose was not seen with any other combination.**"

가설을 결과로 읽은 것이다. 델타메트린 x 클로르디아제폭시드는 "any other
combination" 쪽이므로 저장된 `additivity` 는 틀렸다. 이 한 행이 보고서의
농도가산 논증 전체를 떠받치고 있었기 때문에(attempts_log #159 ·#162 ·#185)
그냥 고치고 넘어갈 수 없고, **같은 유형이 몇 행이나 더 있는지**를 세야 한다.

어떻게 골랐는가
---------------
방향이 적힌 109 행 중, 저장된 근거 문장에 가설 동사("were used to test",
"this study was designed to", "the aim")가 있으면서 결과 동사("results
indicate", "was observed", "showed")가 **없는** 행을 뽑았다 -> 10 행.
그 10 행의 초록을 Europe PMC 에서 다시 받아 눈으로 읽고 판정했다.

나머지 99 행은 근거 문장에 결과 동사가 적어도 하나는 있다. 그것이 옳다는
보장은 아니지만 이 감사는 거기까지 가지 않았다. **한계로 적는다.**

규칙
----
수집 파일인 `53_measured_synergy.csv` 는 고치지 않는다. 판정을 옆 파일로 내고
근거표가 그것을 게이트로 쓴다(10 레이어). #6 에서 정한 규칙이다.
"""
import os
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")

# (pmid, substance_a, substance_b) -> (verdict, 사유, 초록의 결과 문장)
# verdict: ok | refuted | unsupported | qualified
VERDICTS = {
    ("2826762", "Deltamethrin", "Chlordiazepoxide"): (
        "refuted",
        "저장된 근거가 초록의 설계 문장이다. 가산이 관찰된 조합은 델타메트린 x "
        "피크로톡신이고, 클로르디아제폭시드는 초록이 명시적으로 배제하는 "
        "'any other combination' 에 들어간다. 더구나 초록은 클로르디아제폭시드가 "
        "ASR 의 어떤 지표에도 효과가 없었다고 적으므로, 그 종점에서는 등효 용량 "
        "자체가 없어 네 팔이 성립하지 않는다",
        "Results from the interaction studies indicate dose-addition of the "
        "effects of picrotoxin and deltamethrin on motor activity and the ASR. "
        "Additivity of dose was not seen with any other combination."),
    ("2919767", "Midazolam", "Morphine"): (
        "refuted",
        "저장값은 synergy 인데 초록은 정반대를 말한다. 같은 조합의 쥐 실험"
        "(PMID 2375515)이 최면 종점에서 상호작용계수 3.70 으로 상승작용을 "
        "보고하는 것과 혼동하면 안 된다. 이 행은 사람 진정 종점이고 합산이다",
        "Interactions between midazolam and morphine when used to produce "
        "sedation represent summation, not synergism."),
    ("15842550", "Morphine", "Oxycodone"): (
        "refuted",
        "저장값 synergy 의 출처는 초록 Aims 절의 **설치류 선행연구 배경**과 "
        "연구 목적 문장이다. 이 논문 자신의 사람 대상 결과는 환기 종점에서 "
        "상승작용을 찾지 못했다",
        "Results ... There were no systematic differences between active drug "
        "treatments on either the slopes or intercepts of the hypoxaemic and "
        "hypercapnia ventilation responses."),
    ("25630500", "Lambda-cyhalothrin", "Permethrin"): (
        "unsupported",
        "초록에서 방향 단어가 나오는 문장이 '혼합물의 화학물질은 상승·길항·가산을 "
        "낳을 수 있다' 는 일반 배경 문장 하나뿐이다. 이 쌍에 대한 결과 진술이 "
        "아니다. 방향을 적을 근거가 초록에 없다",
        "Chemicals within mixtures can effectively interact, resulting in "
        "synergism, antagonism or additivity."),
    ("12552187", "Remifentanil", "Propofol"): (
        "ok", "결과 문장이 직접 상승작용을 말한다",
        "When given in combination, their effect on respiration was synergistic."),
    ("16871060", "Remifentanil", "Sevoflurane"): (
        "ok", "Results 절이 직접 상승작용을 말한다",
        "Remifentanil synergistically decreased the amount of sevoflurane "
        "necessary to produce sedation and analgesia."),
    ("22222473", "Sevoflurane", "Remifentanil"): (
        "ok", "Results 절이 직접 상승작용을 말한다",
        "The pharmacodynamic interaction between sevoflurane and remifentanil "
        "was strongly synergistic."),
    ("22931975", "Sevoflurane", "Remifentanil"): (
        "ok", "Results 절이 직접 상승작용을 말한다. 다만 같은 문장이 BIS "
        "종점에서는 상호작용이 없었다고 적는다",
        "Sevoflurane and remifentanil acted synergistically on OAA/S ... but "
        "had no interactive effect on BIS."),
    ("26831450", "Midazolam", "Alfentanil"): (
        "ok", "Conclusion 절이 직접 상승작용을 말한다",
        "The model showed significant synergy between midazolam and alfentanil."),
    ("27192475", "Midazolam", "Alfentanil"): (
        "qualified",
        "상승작용이 모든 조건에서 나온 것이 아니다. 조건을 빼고 인용하면 과장이다",
        "Midazolam and alfentanil had synergistic effects in colonoscopy and "
        "EGD, but additivity was observed in the intersession group."),
}


def main():
    src = os.path.join(DATA, "53_measured_synergy.csv")
    d = pd.read_csv(src, encoding="utf-8-sig")

    rows, unmatched = [], []
    for k, (verdict, why, sentence) in VERDICTS.items():
        pmid, a, b = k
        m = d[(d.pmid.astype(str).str.split(".").str[0] == pmid)
              & (d.substance_a.astype(str) == a)
              & (d.substance_b.astype(str) == b)]
        if m.empty:
            unmatched.append(k)
            continue
        for _, r in m.iterrows():
            rows.append({
                "pmid": pmid,
                "substance_a": a,
                "substance_b": b,
                "stored_interpretation": r.interpretation,
                "audit_verdict": verdict,
                "audit_reason_ko": why,
                "result_sentence_from_abstract": sentence,
                "usable_for_direction": verdict in ("ok", "qualified"),
                "audited_on": "2026-12-19",
                "audit_method": "Europe PMC EXT_ID 조회로 초록을 다시 받아 "
                                "손으로 읽고 결과 문장과 대조",
            })

    if unmatched:
        raise SystemExit("53 에서 찾지 못한 감사 대상: %s" % unmatched)

    out = pd.DataFrame(rows)
    p = os.path.join(DATA, "53b_interpretation_audit.csv")
    out.to_csv(p, index=False, encoding="utf-8-sig")

    print("감사한 행 %d" % len(out))
    print(out.audit_verdict.value_counts().to_string())
    print()
    for _, r in out[~out.usable_for_direction].iterrows():
        print("  %-9s %-20s x %-20s  %s -> %s"
              % (r.pmid, r.substance_a[:19], r.substance_b[:19],
                 r.stored_interpretation, r.audit_verdict))

    # 감사 범위 자체를 파일로 남긴다. 감사하지 않은 행을 감사한 것처럼
    # 쓰지 않게 하기 위해서다.
    tot_dir = int(d.interpretation.isin(
        ["synergy", "additivity", "antagonism"]).sum())
    scope = pd.DataFrame([{
        "rows_in_53": len(d),
        "rows_with_a_direction": tot_dir,
        "rows_flagged_by_heuristic": len(VERDICTS),
        "rows_hand_audited": len(out),
        "rows_refuted_or_unsupported": int((~out.usable_for_direction).sum()),
        "rows_not_audited": tot_dir - len(out),
        "selection_rule": "근거 문장에 가설 동사가 있고 결과 동사가 없는 행",
        "limitation": "감사하지 않은 %d 행은 근거 문장에 결과 동사가 적어도 "
                      "하나 있다는 것뿐이고, 방향이 옳다는 확인은 받지 "
                      "않았다. 이 감사는 전수가 아니다."
                      % (tot_dir - len(out)),
    }])
    scope.to_csv(os.path.join(DATA, "53b_audit_scope.csv"),
                 index=False, encoding="utf-8-sig")
    print("\n방향이 적힌 %d 행 중 %d 행 감사, %d 행 미감사"
          % (tot_dir, len(out), tot_dir - len(out)))


if __name__ == "__main__":
    main()
