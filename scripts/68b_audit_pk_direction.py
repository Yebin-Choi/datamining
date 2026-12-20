# -*- coding: utf-8 -*-
"""S6b. 레이어 68 의 약동학 문장 **전수** 손 대조.

왜 손으로 보는가
----------------
68 의 `sentence_role` 은 정규식이 매긴 것이다. 정규식은 #197 의 덫(설계 문장을
결과로 읽기)을 막는 데는 쓸모가 있지만, 그 자체로 인용 가부를 정할 수는 없다.
53 레이어가 틀린 이유가 바로 기계 판정을 그대로 믿은 것이었다.

53b 는 109 행 중 10 행만 감사했다. 68 은 7 행뿐이므로 **전수 감사**한다.

이 감사가 실제로 찾아낸 것
--------------------------
정규식이 #197 의 덫은 정확히 잡았다 - PMID 26566193 의 "To test the hypothesis
that ... the present study was undertaken to" 를 design 으로 걸렀다. 53 이
2826762 에서 놓쳤던 바로 그 유형이다.

그런데 **반대 방향 오류**가 둘 나왔다. 진짜 결과 문장을 결과가 아니라고
판정했다:
  - PMID 8866343 "caused a greater than three-fold increase in the relative
    bioavailability" -> 변화가 **명사형**이라 RESULT 정규식이 못 잡았다
  - PMID 24251546 "increased the half-life in mice ... and markedly elevated
    brain levels" -> "previously determined" 가 있어 설계 표지로 오인됐는데,
    그 구절은 **사람 기준값**을 가리키지 이 연구의 소견을 가리키지 않는다

보수적 오류라 인용을 막는 쪽이므로 거짓 주장을 만들지는 않았지만, 가장 좋은
증거 두 개를 버릴 뻔했다. 정규식은 고쳤고(68 참조) 이 파일이 최종 판정이다.

판정 어휘는 53b 와 같다: ok | refuted | unsupported | qualified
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
TODAY = "2026-12-19"

# (pmid, 문장 앞머리 40자) -> (판정, 사유, 이 행을 무엇으로 쓸 수 있는가)
VERDICTS = {
    ("24251546", "Inhibition of oxidation by piperonyl butoxi"): (
        "unsupported",
        "배경 문장이다. 'has previously been reported to increase' 는 이 "
        "연구가 잰 것이 아니라 선행 보고를 가리킨다. 같은 논문의 다른 행이 "
        "이 연구 자신의 측정을 담고 있으므로 그쪽을 쓴다",
        "인용하지 않는다"),
    ("24251546", "Pretreatment with PBO increased the half-l"): (
        "ok",
        "이 연구 자신의 결과다. 'increased the half-life in mice' 와 "
        "'markedly elevated brain levels' 가 둘 다 이 연구의 소견이다. "
        "문장 안의 'previously determined' 는 비교 기준이 된 **사람 반감기 "
        "값**을 가리키지 소견의 출처가 아니다 - 기계가 이것을 설계 표지로 "
        "오인해 ambiguous 로 뒀다",
        "PBO 가 포유류에서 동반 약물의 반감기와 **뇌 농도**를 올린 측정으로 "
        "인용한다. 이 프로젝트에서 중추 노출까지 움직인 유일한 기록이다. "
        "단서 셋을 같이 적어야 한다. (가) 측정된 종은 **마우스**다 - 같은 "
        "논문의 배경 문장이 말하는 쥐가 아니다. (나) 잰 것은 반감기와 뇌 "
        "농도이고 **혈장 노출이 아니다** - 'PBO 가 노출을 올린다' 는 한 줄에 "
        "이 행을 노출 자료로 끼워 넣으면 안 된다. (다) 'markedly elevated' 는 "
        "수치가 없고 유의성도 적혀 있지 않다"),
    ("8866343", "Pretreatment of goats with the inhibitor c"): (
        "ok",
        "결과 문장이다. 'caused a greater than three-fold increase' 는 이 "
        "연구가 관찰한 것이다. 변화가 **명사형**(increase)이라 처음 정규식이 "
        "못 잡았고, 인과동사 + 명사형을 넣어 고친 뒤에는 result 로 바로 "
        "잡힌다. (처음에 이 사유를 '정규식이 못 잡아 ambiguous 로 빠졌다' 고 "
        "적었는데, 고친 뒤 ambiguous 로 남은 것은 이 행이 아니라 24251546 의 "
        "뇌 농도 행이다. 출처 기록이 파이프라인 동작을 틀리게 적고 있어서 "
        "바로잡는다)",
        "PBO 전처리가 동반 약물의 상대생체이용률을 3 배 이상 올린 측정으로 "
        "인용한다. 단서 셋. (가) 이 문장은 PBO 를 이름으로 부르지 않고 "
        "'the inhibitor' 라고만 한다 - 동일시의 근거는 제목이다. "
        "(나) '**relative** bioavailability' 이고 무엇에 대한 상대인지는 "
        "문장에 없다. (다) 오른 것은 모화합물과 대사체를 **합친** 것이다 "
        "(fenbendazole and fenbendazole sulphoxide) - 모화합물만의 결과가 "
        "아니다. 유의성은 적혀 있지 않고 수치는 'greater than three-fold' "
        "뿐이다"),
    ("8866343", "The AUC of fenbendazole and the sulphoxide"): (
        "ok",
        "결과 문장이고 유의성까지 적혀 있다. 'significantly increased when "
        "fenbendazole was co-administered with piperonyl butoxide at dose "
        "rates equal to or higher than 31 mg/kg' - 용량 문턱이 명시된다",
        "용량 의존적 노출 증가로 인용한다. 문턱(31 mg/kg)을 반드시 같이 "
        "적는다. 단서 셋. (가) **종이 이 문장에 없다** - 염소는 같은 초록의 "
        "다른 문장과 제목에서 온다. (나) '그 아래에서는 유의하지 않았다' 는 "
        "**내 추론이지 문장이 말하는 바가 아니다.** 문장은 31 mg/kg 이상에서 "
        "올랐다고만 하고 그 아래는 침묵한다 - 보고서에 쓸 때 인용이 아니라 "
        "추론으로 표시해야 한다. (다) 31 mg/kg 이 PBO 의 용량이라는 것도 "
        "자연스러운 독해일 뿐 문장이 명시하지는 않는다"),
    ("26566193", "To test the hypothesis that modulation of "): (
        "unsupported",
        "**설계 문장이다.** 'To test the hypothesis that ... could increase "
        "bioavailability ... the present study was undertaken to' - 여기의 "
        "'increase' 는 가설이지 소견이 아니다. 53 레이어가 PMID 2826762 에서 "
        "바로 이 유형을 결과로 읽어 키스톤 인용이 틀렸다(#197). 이번에는 "
        "정규식이 걸러냈고 손 대조도 같은 판정이다",
        "인용하지 않는다. 같은 논문의 결과 행을 쓴다"),
    ("26566193", "However, values of time to reach the conce"): (
        "ok",
        "이 연구 자신의 결과이고 유의성이 적혀 있다(P < 0.05). AUC, 분포 "
        "반감기, 소실 반감기, 평균 체류 시간이 함께 올랐다",
        "PBO 동반 투여가 활성 대사체(albendazole sulphoxide)의 노출을 올린 "
        "측정으로 인용한다. 바뀐 것은 모화합물이 아니라 **대사체** 노출이라는 "
        "점을 적어야 한다. 단서 셋. (가) 문장이 '**However**' 로 시작한다 - "
        "앞 문장과 대비되는 문장이고 그 앞 문장은 우리 파일에 없다. 통상적인 "
        "구성이라면 앞 문장은 **유의하게 변하지 않은 것**(아마 모화합물)을 "
        "말한다. 앞 문장을 받아 오지 않고 이 행만 인용하면 결과의 일부만 "
        "제시하는 것이 되고, 그것은 #197 실패의 사촌이다. (나) 나열된 "
        "파라미터 대부분은 **느려진 동태**(Tmax, 체류시간, 분포/소실 반감기)지 "
        "노출 증가가 아니다 - 노출을 뒷받침하는 것은 AUC 하나뿐이고 "
        "**Cmax 는 목록에 없다.** (다) 모화합물의 파라미터는 이 문장에 아예 "
        "없으므로, 이 행은 모화합물 노출에 대해 어느 쪽으로도 말하지 않는다"),
    ("11874521", "The resultant increase in bioavailability "): (
        "qualified",
        "결과가 아니라 **함의 문장이다.** 'has important implications for "
        "the efficacy' 로 끝나고, 증가를 말하는 대상도 이 논문이 잰 정맥 "
        "투여 oxfendazole 이 아니라 선행 연구의 fenbendazole 이다. 수치도 "
        "이 문장에 없다",
        "방향의 근거로 쓰지 않는다. 이 영역의 연구자들이 PBO 를 노출 증강 "
        "도구로 쓴다는 **맥락**으로만 인용할 수 있고, 그때도 측정값은 "
        "8866343 이나 26566193 에서 가져와야 한다. 독립 검토가 더 강한 "
        "근거를 하나 보탰다 - 제목이 '**intravenous** oxfendazole' 이고 "
        "정맥 투여만으로는 생체이용률을 잴 수 없다(정의상 F=100%). 따라서 "
        "'the resultant increase in bioavailability' 는 'resultant' 가 "
        "무엇을 가리키든 이 논문 자신의 측정일 수 없다"),
}


def main():
    src = os.path.join(DATA, "68_pbo_drug_pk_interaction.csv")
    if not os.path.exists(src):
        raise SystemExit("68_pbo_drug_pk_interaction.csv 가 없다. 68 을 먼저 돌린다")
    d = pd.read_csv(src, encoding="utf-8-sig")

    rows, matched = [], set()
    for _, r in d.iterrows():
        pmid = str(r.get("pmid") or "").strip()
        if pmid.endswith(".0"):
            pmid = pmid[:-2]
        sent = str(r.get("pk_sentence") or "")
        hit = None
        for (p, pre), v in VERDICTS.items():
            if p == pmid and sent.startswith(pre):
                hit, key = v, (p, pre)
                break
        if hit is None:
            rows.append({
                "pmid": pmid, "sentence_prefix": sent[:60],
                "machine_role": r.get("sentence_role"),
                "audit_verdict": "NOT_AUDITED",
                "audit_reason": "이 문장은 손 대조 목록에 없다. 68 을 다시 "
                                "돌려 새 문장이 들어왔다는 뜻이므로 "
                                "68b 의 VERDICTS 에 판정을 추가해야 한다",
                "usable_as": "판정 전까지 인용하지 않는다",
                "audited_date": TODAY})
            continue
        matched.add(key)
        rows.append({
            "pmid": pmid, "sentence_prefix": sent[:60],
            "machine_role": r.get("sentence_role"),
            "audit_verdict": hit[0], "audit_reason": hit[1],
            "usable_as": hit[2], "audited_date": TODAY})

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(DATA, "68b_pk_direction_audit.csv"),
               index=False, encoding="utf-8-sig")

    stale = [k for k in VERDICTS if k not in matched]
    pd.DataFrame([{"pmid": p, "sentence_prefix": pre,
                   "note": "판정은 적혀 있는데 68 의 결과에 이 문장이 없다. "
                           "질의나 필터가 바뀌어 행이 사라졌다는 뜻이다",
                   "audited_date": TODAY} for p, pre in stale]
                 or [{"pmid": "", "sentence_prefix": "", "note": "none",
                      "audited_date": TODAY}]).to_csv(
        os.path.join(DATA, "68b_audit_unmatched.csv"),
        index=False, encoding="utf-8-sig")

    print("감사한 행 %d (68 의 전체 행 %d)" % (len(out), len(d)))
    print(out.audit_verdict.value_counts().to_string())
    if stale:
        print("\n결과에 없는 판정 %d건:" % len(stale))
        for p, pre in stale:
            print("   %s  %s" % (p, pre[:50]))
    na = out[out.audit_verdict == "NOT_AUDITED"]
    if len(na):
        print("\n미감사 %d행 - 68b 에 판정을 추가해야 한다:" % len(na))
        for _, r in na.iterrows():
            print("   PMID %-9s %s" % (r.pmid, r.sentence_prefix[:52]))
    print("\n기계 판정과 손 판정이 갈린 행:")
    for _, r in out.iterrows():
        mr, av = str(r.machine_role), str(r.audit_verdict)
        agree = (mr == "result" and av == "ok") or \
                (mr in ("design_or_background", "implication") and
                 av in ("unsupported", "refuted", "qualified"))
        if not agree:
            print("   PMID %-9s 기계=%-20s 손=%-12s %s"
                  % (r.pmid, mr, av, r.sentence_prefix[:40]))


if __name__ == "__main__":
    main()
