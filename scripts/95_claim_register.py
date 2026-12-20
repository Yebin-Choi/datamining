# -*- coding: utf-8 -*-
"""
주장 등록부. 이 프로젝트가 밖으로 내놓는 **모든 주장**을 한 행씩 모은다.

왜 이것이 필요한가
  이 프로젝트는 이미 자기 주장을 여러 번 스스로 무너뜨렸다. 상승작용 1위가
  환자 한 명의 중복 보고였고(attempts_log #123), 음성 대조가 특이성이 아니라
  중증도를 재고 있었고(#124), 그림 하나가 의도한 축이 아닌 것을 그리고
  있었다(#131). 공통점은 하나다. **코드는 전부 통과했다.**

  검사가 잡아내는 것은 "계산이 돌았는가"이고, 잡아내지 못하는 것은
  "그 숫자가 말하는 문장이 참인가"다. 두 번째 것은 사람이든 다른 모델이든
  **읽는 쪽**이 해야 한다. 그러려면 먼저 읽을 목록이 있어야 한다.

설계의 핵심 한 가지
  판정은 **그 판정을 받은 문장 그대로**에만 붙는다. claim_hash 는 주장 문장과
  그것이 기대는 파일·열을 해시한 값이고, 판정 기록에도 같이 저장된다.
  수치가 바뀌어 문장이 바뀌면 해시가 달라지고, 그 순간 과거의 "supported"는
  자동으로 stale 이 된다. 승인이 조용히 따라오는 일을 구조적으로 막는다.

출력
  ../experiment/claims.csv            지금 이 저장소가 하는 모든 주장
  ../experiment/claims_summary.csv    출처별 / 종류별 / 판정별 집계
  판정은 여기서 쓰지 않는다. ../experiment/claim_verdicts.csv 에 critic 이 쓰고,
  이 스크립트는 그것을 읽어 붙이기만 한다.
"""
import glob
import hashlib
import json
import os
import re
import sys

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
DATA = os.path.join(PROJ, "data")
DOCS = os.path.join(PROJ, "experiment")
SKILL = os.path.join(PROJ, "skill", "neuro-mixture-toxicity-report")
os.makedirs(DOCS, exist_ok=True)

VERDICTS = os.path.join(DOCS, "claim_verdicts.csv")

COLUMNS = [
    "claim_id", "claim_hash", "origin", "where_used", "claim_kind",
    "claim_text", "rests_on", "guard", "recompute_hint",
    "verdict", "verdict_reason", "reviewed_by", "reviewed_on", "verdict_status",
]

# 주장의 종류. 이 꼬리표가 critic 이 적용할 기준을 정한다.
#   measurement  DB 가 적어 둔 값을 그대로 옮긴 것
#   derived      우리가 계산한 값 (교집합, 비율, 검정)
#   inferred     DB 가 적지 않은 연결을 우리가 제안한 것
#   design       방법 선택의 서술. 참/거짓이 아니라 적절성의 문제
#   negative     음성 대조. "우리 주장이 틀렸다면 이렇게 나와야 한다"
KINDS = ("measurement", "derived", "inferred", "design", "negative")

rows = []


def add(origin, where, kind, text, rests_on, guard="", hint=""):
    if kind not in KINDS:
        raise SystemExit("주장 종류가 목록에 없다: %r" % kind)
    text = " ".join(str(text).split())
    h = hashlib.sha256(("%s|%s|%s" % (text, rests_on, kind))
                       .encode("utf-8")).hexdigest()[:12]
    rows.append({"claim_id": "", "claim_hash": h, "origin": origin,
                 "where_used": where, "claim_kind": kind, "claim_text": text,
                 "rests_on": rests_on, "guard": guard, "recompute_hint": hint})


def fmt(x):
    return f"{x:,.0f}"


def ordinal(n):
    """65 -> '65th'. 판본 번호를 영문 서수로 쓴다."""
    n = int(n)
    if 10 <= n % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "%d%s" % (n, suf)


def rd(name, base=DATA):
    p = os.path.join(base, name)
    if not os.path.exists(p):
        return None
    try:
        return pd.read_csv(p, encoding="utf-8-sig", low_memory=False)
    except Exception:
        return None


# ────────────────────────────────────────────────── 1. 보고서가 쓸 사실
def from_facts():
    """**의도적으로 아무것도 하지 않는다.** 순환을 끊기 위해서다.

    예전에는 이 함수가 skill/.../inputs/facts.json 을 읽어 주장으로 넣었다.
    그런데 지금은 build_inputs.py 가 **이 등록부를 읽어 facts.json 을 쓴다.**
    둘을 같이 돌리면 등록부 -> facts.json -> 등록부 로 돌고, 손으로 쓴 옛
    텍스트가 출처 없이 계속 되살아난다.

    실제로 그 텍스트는 **다른 연구의 낡은 숫자**였다. 근거표를 10,704 건이라
    적고 있었는데 지금은 68,530 건이고, 수집 파일을 42 개 188,027 행이라
    적고 있었는데 지금은 257 개 902,277 행이다. 보고서는 facts.json 에서만
    숫자를 가져오므로, 그대로 두면 **틀린 숫자로 쓰인 보고서**가 나온다.

    그 가운데 아직 쓸모 있는 내용(개인차, 정신질환, 예측 모형)은 버리지 않고
    `from_individual_and_psych()` 에서 **원본 데이터 파일로부터 다시 계산**한다.
    """
    return


# ──────────────────────────────── 1b. 개인차 / 정신질환 / 수집 규모
def from_individual_and_psych():
    """옛 facts.json 이 들고 있던 내용 가운데 아직 쓸모 있는 것을 **원본
    데이터에서 다시 계산한다.** 상속된 문장을 그대로 옮기지 않는 이유는, 그
    문장들의 숫자가 다른 연구의 것이었기 때문이다(from_facts 의 설명 참조)."""

    # ── 수집 규모 ────────────────────────────────────────────────────
    man = rd("_manifest.csv")
    ev = rd("evidence_table.csv")
    if man is not None and ev is not None:
        n_db_raw = ev.source_db.nunique()
        usable = int(ev.exclusion_reason.isna().sum())
        # **두 절의 내용이 한 주장에 섞여 있었다.** 수집 규모(§2.3 이 여는
        # 문장으로 요구하는 68,530 / 58,983)와 데이터베이스 구성(§2.1 의 22 /
        # 44)이 한 문장에 들어 있어서, 소유 절이 하나뿐인 규칙 아래서는 §2.3 의
        # 필수 첫 문장을 쓸 길이 없었다. 숫자를 두 번 적는 것이 금지라 옮겨
        # 쓸 수도 없다. 그래서 주장을 둘로 나눈다.
        add("_manifest.csv + evidence_table.csv", "report §2.3", "derived",
            "The project collected %s files holding %s rows, which were "
            "reduced to an evidence table of %s records across %d relation "
            "types. %s of those records are usable; the rest carry an "
            "explicit exclusion reason, so the difference between the two "
            "counts is accounted for rather than lost."
            % (fmt(len(man)), fmt(man.n_rows.sum()), fmt(len(ev)),
               ev.relation.nunique(), fmt(usable)),
            "_manifest.csv:n_rows; evidence_table.csv:relation,exclusion_reason",
            "한 행은 한 데이터베이스의 한 주장이지 서로 다른 사실 하나가 "
            "아니다. 행 수가 많다는 것은 자료가 많다는 뜻이지 근거가 "
            "강하다는 뜻이 아니다",
            "_manifest.csv 의 행 수와 n_rows 합, evidence_table 의 행 수와 "
            "relation 고유값, exclusion_reason 이 빈 행 수를 센다")
        # 22 를 손으로 적지 않는다. T1 의 행 수가 그 값이고, T1 은 근거표를
        # norm() 으로 묶어 만든다. 손으로 적었더니 critic 6차가 잡았다 -
        # guard 가 "openFDA 6 가지라서 22" 라고 적고 있었는데 T1 분할에서
        # openFDA 는 셋으로 나뉘고, 산수로도 22 가 나오지 않는다.
        #
        # 그리고 critic 5차에서 더 큰 것이 나왔다. **T1 의 22 행 중 둘은
        # 데이터베이스가 아니다.** 하나는 우리가 계산한 파생 층이고 하나는
        # 과제가 준 화학물질 목록이다. 우리 것과 과제가 준 파일을 "우리가 물은
        # 데이터베이스" 로 세면 다양성을 부풀리는 것이고, 평가 기준이 바로
        # "정직하게 센 다양성" 이라 그대로 감점 사유가 된다. 그래서 외부만
        # 센다. 근거표(44 = 외부 40 + 파생 4)와 T1(45 경로 = 외부 40 + 우리 5)
        # 이 서로 독립적으로 외부 40 을 가리킨다.
        t1 = rd("T1_data_sources.csv", os.path.join(PROJ, "report", "tables"))
        if t1 is not None and len(t1):
            OURS = ("derived in this project",   # 우리가 계산한 층
                    "Course chemical list")      # 과제가 준 파일
            ext = t1[~t1.iloc[:, 0].isin(OURS)]
            n_ext_db = int(len(ext))
            n_ext_route = int(ext["access routes"].astype(int).sum())
            add("evidence_table.csv + T1_data_sources.csv", "report §2.1",
                "derived",
                "The records come from %d external databases, reached through "
                "%d different access routes, because several were queried "
                "through more than one endpoint."
                % (n_ext_db, n_ext_route),
                "evidence_table.csv:source_db; report/tables/T1_data_sources.csv",
                "**데이터베이스 수와 접근 경로 수를 섞어 쓰면 안 되고, 우리가 "
                "계산한 층은 데이터베이스가 아니다.** 근거표의 source_db 문자열은 "
                "44 가지인데 그 중 40 가지가 외부 경로이고 4 가지는 여기서 계산한 "
                "파생 층이다. T1 은 자료원 22 개를 45 경로로 적는데, 그것은 같은 "
                "외부 데이터베이스 20 개의 40 경로에 우리 파생 층 4 경로와 과제가 "
                "준 화학물질 목록 1 경로를 더한 것이다. 보고서는 20 과 40 을 "
                "쓴다. 22 와 44 로 쓰면 우리 계산과 과제가 준 파일을 데이터베이스로 "
                "세는 것이고, 44 를 데이터베이스 수로 적으면 더 부풀리는 것이 된다. "
                "openFDA 는 T1 에서 FAERS 와 동물용 이상사례와 라벨 셋으로 "
                "나뉘므로 20 중 셋이지 하나가 아니다",
                "T1 에서 우리 파생 층과 과제가 준 목록을 뺀 행 수와 경로 합을 "
                "세고, 근거표의 source_db 고유값을 외부와 파생으로 나눠 센다")

    # ── 개인차 ───────────────────────────────────────────────────────
    di = rd("30_individual_distributions.csv")
    if di is not None and len(di):
        sx = di[di.covariate == "sex"].set_index("level")
        if set(["male", "female"]) <= set(sx.index):
            m, f = sx.loc["male"], sx.loc["female"]
            extra = ""
            if "missing" in sx.index:
                extra = (" Reports that do not record sex mention it more "
                         "often still, at %.2f%%, so the covariate's own "
                         "absence carries signal."
                         % (sx.loc["missing"].ao_reported_fraction * 100))
            add("30_individual_distributions.csv", "report §4.7", "derived",
                "Reports about men mention the adverse outcome %.2f times as "
                "often as reports about women (%.2f%% of %s reports against "
                "%.2f%% of %s).%s"
                % (m.ao_reported_fraction / f.ao_reported_fraction,
                   m.ao_reported_fraction * 100, fmt(m.n_reports),
                   f.ao_reported_fraction * 100, fmt(f.n_reports), extra),
                "30_individual_distributions.csv:ao_reported_fraction",
                "이것은 **보고 빈도의 차이이지 발생률의 차이가 아니다.** "
                "자발보고에는 분모가 없으므로 남성이 더 자주 겪는다는 뜻으로 "
                "읽으면 안 된다. 처방 양상, 보고 행태, 적응증이 모두 섞여 있다",
                "covariate=='sex' 행에서 ao_reported_fraction 의 비를 낸다")

    mi = rd("30_individual_missingness.csv")
    if mi is not None and len(mi):
        inf = mi[mi.missing_is_informative.astype(str).str.lower() == "true"]
        w = mi[mi.covariate == "weight"]
        if len(w):
            w = w.iloc[0]
            add("30_individual_missingness.csv", "report §4.7", "derived",
                "Patient covariates are missing often enough to bias any "
                "subgroup reading, and the missingness is not random: body "
                "weight is absent from %.0f%% of reports, and the reports "
                "that omit it mention the outcome %.2f times as often as "
                "those that record it. %d of %d covariates examined show the "
                "same pattern."
                % (w.fraction_missing * 100,
                   w.ao_reported_rate_when_missing
                   / w.ao_reported_rate_when_present,
                   len(inf), len(mi)),
                "30_individual_missingness.csv:fraction_missing,"
                "ao_reported_rate_when_missing",
                "결측이 정보를 갖는다는 것은 **완결 사례만 분석하면 편향된다**는 "
                "뜻이다. 반대로 결측 자체가 중증도를 뜻한다고 단정해서도 안 "
                "된다. 보고자가 중한 사례에 더 자세히 적었을 수도, 덜 적었을 "
                "수도 있다",
                "30_individual_missingness.csv 의 두 비율을 나눈다")

    # ── 정신질환 ─────────────────────────────────────────────────────
    ps = rd("31_psych_faers_signals.csv")
    if ps is not None and len(ps):
        psy = ps[ps.pt_group == "psychiatric"]
        ctl = ps[ps.pt_group == "negative_control"]
        top = psy.nlargest(3, "ror")
        add("31_psych_faers_signals.csv", "report §4.7", "derived",
            "All %d psychiatric terms examined are reported "
            "disproportionately for the grid substances, led by %s. The %d "
            "clinically unrelated control terms were chosen before the "
            "result was seen, and they bound how much of this is reporting "
            "practice rather than pharmacology: the control range reaches "
            "ROR %.2f."
            % (len(psy),
               ", ".join("%s (ROR %.1f, 95%% CI %.1f to %.1f)"
                         % (str(r.reaction_pt).title(), r.ror, r.ror_lo95,
                            r.ror_hi95) for _, r in top.iterrows()),
               len(ctl), ctl.ror.max() if len(ctl) else float("nan")),
            "31_psych_faers_signals.csv:ror,ror_lo95,ror_hi95,pt_group",
            "**ROR 은 위험비가 아니다.** 자발보고에서 함께 적히는 빈도일 뿐이고, "
            "적응증 혼재가 그대로 들어 있다 - 정신질환 치료를 받는 사람이 이 "
            "약을 더 많이 받으므로, 신호의 일부는 약이 아니라 환자 집단이다. "
            "음성 대조가 0 이 아니라는 점을 같이 적어야 한다",
            "pt_group 별로 ror 을 보고, 대조군의 최대값을 같이 낸다")


    # ── 약물유전학: 개인차의 유전적 근거 ─────────────────────────────
    # **모아 두고 한 번도 쓰지 않았다.** T1 은 ClinPGx 의 기여를 "개인차의
    # 약물유전학적 근거" 라고 적는데, 사실 94건 중 이 파일에 기대는 것이
    # 하나도 없었다. 표가 약속하고 본문이 안 지키는 상태였다. 지금 §4.7 의
    # 개인차는 FAERS 공변량뿐이라 전부 "보고 빈도이지 발생률이 아니다" 로
    # 막히는데, 그것은 감수성의 차이를 말하지 못한다. 이 층이 그것을 말한다.
    pg = rd("04_clinpgx_annotations.csv")
    if pg is not None and len(pg):
        pg = pg.rename(columns={pg.columns[0]: "drug"})
        idn32 = rd("01d_identity_all32.csv")
        grid = set()
        if idn32 is not None and len(idn32):
            grid = {str(v).strip().upper()
                    for v in idn32[idn32.columns[0]].dropna()}
        drugs = {str(d).strip().upper() for d in pg.drug.dropna()}
        gene = pg.gene_symbol.fillna("").astype(str).str.strip()
        by_gene = gene[gene != ""].value_counts()
        graded = pg[pg.level_of_evidence.astype(str).isin(["1A", "2A"])]
        nolevel = int((pg.level_of_evidence.fillna("").astype(str)
                       .str.strip() == "").sum())

        # **T1 과 어긋나면 안 된다.** T1 과 근거표는 ClinPGx 를 1,699 건으로
        # 적는데 원본 추출은 1,756 행이다. 차이 57 은 유전자 기호가 빈 행이고,
        # 근거표가 그것을 뺀 것이다. 보고서가 1,756 이라 적으면 바로 옆 표가
        # 1,699 라 적는다 - 자기 표와 다투는 문장이 된다. **세는 단위를 표에
        # 맞추고, 뺀 것이 무엇인지 가드가 말한다.** 합은 여기서 확인한다.
        n_named = int((gene != "").sum())
        n_blank = int((gene == "").sum())
        assert n_named + n_blank == len(pg), "ClinPGx 분할이 안 맞는다"
        add("04_clinpgx_annotations.csv", "report §4.7", "measurement",
            "Individual variation has a documented genetic basis on one arm "
            "of the pair and not the other: ClinPGx holds %s annotations that "
            "name a gene, over %d genes, for %d of the %d scheduled drugs, and "
            "none for any of the %d insecticide ingredients."
            % (fmt(n_named), int(by_gene.size),
               len(drugs & grid) or len(drugs), len(grid) or 32, 15),
            "04_clinpgx_annotations.csv:drug,gene_symbol",
            "**쌍의 양쪽을 합친 개인차는 이 층에서 조립할 수 없다.** "
            "살충제 성분에는 약물유전학 주석이 원래 없다 - 의약품이 아니기 "
            "때문이지 변이가 없기 때문이 아니다. 한쪽 팔의 변이를 쌍 전체의 "
            "변이로 읽으면 안 된다. 원본 추출은 %s행이고 그중 %d행은 유전자 "
            "기호가 비어 있어 근거표와 T1 이 빼고 센다"
            % (fmt(len(pg)), n_blank),
            "drug 를 01d_identity_all32.csv 의 32종과 맞추고, gene_symbol 의 "
            "고유값을 센다")

        top3 = list(by_gene.head(3).items())
        cyp3a4 = int(by_gene.get("CYP3A4", 0))
        cyp3a4_drugs = pg[gene == "CYP3A4"].drug.nunique()
        add("04_clinpgx_annotations.csv", "report §4.7", "measurement",
            "The variation is documented mostly where the drug acts, not "
            "only where it is cleared: the most annotated gene is the "
            "receptor %s (%d annotations across %d drugs), ahead of %s (%d) "
            "and %s (%d). CYP3A4, the isoform the cytochrome bridge runs "
            "through, carries %d annotations across %d drugs."
            % (top3[0][0], int(top3[0][1]),
               int(pg[gene == top3[0][0]].drug.nunique()),
               top3[1][0], int(top3[1][1]), top3[2][0], int(top3[2][1]),
               cyp3a4, int(cyp3a4_drugs)),
            "04_clinpgx_annotations.csv:gene_symbol,drug",
            "**주석의 수는 효과의 크기가 아니라 발표된 연구의 수다.** "
            "유전자를 주석 수로 줄 세우면 연구 관심을 줄 세우는 것이다. "
            "어느 변이가 반응을 얼마나 바꾸는지는 이 수에 들어 있지 않다",
            "gene_symbol 의 빈도 상위 3개와 CYP3A4 의 행 수, 약물 수를 낸다")

        cyp_graded = graded[graded.gene_symbol.astype(str).str.strip()
                            == "CYP3A4"]
        if len(cyp_graded):
            one = cyp_graded.iloc[0]
            rsid = re.search(r"rs\d+", str(one.summary))
            add("04_clinpgx_annotations.csv", "report §4.7", "measurement",
                "Graded evidence is rare, and exactly one graded annotation "
                "reaches the gene this report's mechanism runs through: %d of "
                "the %s annotations carry ClinPGx level 1A or 2A, and the only "
                "one of those on CYP3A4 is %s for %s, graded 2A for dosage."
                % (len(graded), fmt(n_named),
                   rsid.group(0) if rsid else "a single variant",
                   str(one.drug).title()),
                "04_clinpgx_annotations.csv:level_of_evidence,gene_symbol",
                "**level of evidence 는 ClinPGx 자신의 문헌 등급이지 규제 "
                "판정이 아니다** - 수집 파일이 그렇게 적고 있다. 나머지 "
                "%s행은 등급 자체가 비어 있으므로, 등급 없는 주석을 "
                "'근거 없음' 으로도 '근거 있음' 으로도 읽으면 안 된다"
                % fmt(nolevel),
                "level_of_evidence 가 1A 또는 2A 인 행을 세고, 그중 "
                "gene_symbol=='CYP3A4' 를 찾는다")

    fp = rd("02_fda_pgx_associations.csv")
    if fp is not None and len(fp):
        fp = fp.rename(columns={fp.columns[0]: "claim_id"})
        idn32 = rd("01d_identity_all32.csv")
        grid = set()
        if idn32 is not None and len(idn32):
            grid = {str(v).strip().upper()
                    for v in idn32[idn32.columns[0]].dropna()}
        on_grid = fp[fp.drug.astype(str).str.strip().str.upper().isin(grid)]
        gset = sorted({str(g).strip() for g in on_grid.gene.dropna()
                       if str(g).strip()})
        add("02_fda_pgx_associations.csv", "report §4.7", "negative",
            "The regulator's own list stops short of this report's "
            "mechanism. The FDA Table of Pharmacogenetic Associations "
            # **행 수와 약물 수가 다르다.** 처음 len(on_grid) 를 썼더니 "5개"
            # 라 적고 이름을 넷 나열했다 - 한 약물이 두 행에 있다. 세는 것과
            # 나열하는 것이 같은 단위여야 한다.
            "carries %d associations over %d drugs. %d of this grid's drugs "
            "appear in it, in %d rows (%s), and the genes it names for them "
            "are %s - not CYP3A4."
            % (len(fp), int(fp.drug.nunique()), int(on_grid.drug.nunique()),
               len(on_grid),
               ", ".join(sorted({str(d).strip().title()
                                 for d in on_grid.drug.dropna()})),
               " and ".join(gset) if gset else "none"),
            "02_fda_pgx_associations.csv:drug,gene",
            "**규제기관은 이 약들에 대해 CYP3A4 약물유전학 연관을 싣지 "
            "않는다.** 그러므로 시토크롬 다리의 개인차 쪽 근거는 ClinPGx 의 "
            "문헌 등급 하나에 걸려 있고, 규제 판정으로 적어서는 안 된다. "
            "목록에 없다는 것은 연관이 없다는 뜻이 아니라 규제기관이 치료 "
            "지침을 바꿀 만큼으로 보지 않았다는 뜻이다",
            "drug 를 32종과 맞추고, 맞은 행의 gene 고유값을 낸다")

    # ── 라벨 전사 검증 ───────────────────────────────────────────────
    gd = rd("02_fda_table_guards.csv")
    if gd is not None and len(gd):
        ok = int((gd.verdict.astype(str).str.lower() == "ok").sum())
        add("02_fda_table_guards.csv", "report §2.3", "derived",
            "The two FDA tables were transcribed by hand, and %d of %d "
            "guards placed on that transcription report ok. Each guard pins "
            "a row count or a section tally that would change if the "
            "transcription were edited."
            % (ok, len(gd)),
            "02_fda_table_guards.csv:verdict",
            "**이 가드는 전사가 바뀌었는지를 잡지, 처음 전사가 옳았는지를 "
            "증명하지 않는다.** 독립적인 두 번째 전사는 하지 않았다",
            "02_fda_table_guards.csv 에서 verdict=='ok' 를 센다")



# ─────────────────────── 1c. 02 개요가 요구하는데 등록부에 없던 숫자
def from_outline_gaps():
    """`reference/02_structure_and_placement.md` 가 본문에 적으라고 지정했는데
    등록부에 대응 주장이 없던 숫자들을 **원본 파일에서** 만든다.

    critic 이 잡아 준 모순이다. 스킬은 "facts.json 에 없는 숫자는 쓰지 않는다"
    고 못 박아 두고서, 개요에서는 연령 비, CYP 족 구성원 수, 32 종의 계열 분할을
    적으라고 했다. 셋 다 facts.json 에 없었다. 그러면 작성 모델은 둘 중 하나를
    한다 - 필수 내용을 빼거나, 숫자를 지어낸다.

    숫자 자체는 수집 파일에 있었다. 없던 것은 주장이다.
    """

    # ── 격자 구성 (§1.1) ─────────────────────────────────────────────
    idn = rd("01d_identity_all32.csv")
    ins = rd("66a_insecticide_smiles.csv")
    if idn is not None and ins is not None and "grid_class" in idn.columns:
        vc = idn.grid_class.value_counts()
        parts = ", ".join("%d %s" % (int(v), k) for k, v in vc.items())
        add("01d_identity_all32.csv + 66a_insecticide_smiles.csv",
            "report §1.1", "design",
            "The drug arm is %d internationally scheduled central-nervous-"
            "system depressants (%s) and the insecticide arm is %d household "
            "insecticide ingredients, so the two arms give %d cross pairs. "
            "Membership on the drug side was decided by one rule: the "
            "substance appears on the INCB Yellow or Green List."
            % (len(idn), parts, len(ins), len(idn) * len(ins)),
            "01d_identity_all32.csv:grid_class; 66a_insecticide_smiles.csv",
            "**격자를 고른 것은 분석자다.** 국제 규제 목록에 있다는 것이 임상적 "
            "중요도나 사용량을 뜻하지 않는다. 목록에 없는 중추억제제는 이 "
            "연구가 통째로 침묵하는 대상이고, 살충제 15 종도 가정용 제품 "
            "성분이지 농약 전체가 아니다",
            "01d_identity_all32.csv 의 grid_class 를 세고 "
            "66a_insecticide_smiles.csv 의 행을 센다")

    # ── 목록 판본 (§1.1) ─────────────────────────────────────────────
    # `02_structure_and_placement.md` 가 §1.1 에 판본을 적으라고 한다.
    # 값은 수집 파일의 source_version 칸에 있었다. 없던 것은 주장이다.
    if idn is not None and "source_version" in idn.columns:
        vers = sorted(set(str(v).strip() for v in idn.source_version.dropna()))
        # 판본 표기는 행마다 어순이 다르다 - "Yellow 65th / Green 36th" 와
        # "Green 36th (2025) / Yellow 65th" 가 섞여 있다. 문자열이 하나인지를
        # 묻지 말고 **판본이 하나인지**를 물어야 한다. 처음에 len(vers)==1 로
        # 걸어 두었더니 이 add() 가 조용히 건너뛰어졌고, facts.json 에 §1.1 이
        # 요구하는 판본이 없는 채로 critic 5차가 critical 로 잡았다.
        yl = set(re.findall(r"Yellow List (\d+)(?:st|nd|rd|th)", " | ".join(vers)))
        gl = set(re.findall(r"Green List (\d+)(?:st|nd|rd|th)", " | ".join(vers)))
        if len(yl) == 1 and len(gl) == 1:
            add("01d_identity_all32.csv", "report §1.1", "design",
                "The drug arm was taken from the INCB Yellow List %s edition "
                "and Green List %s edition, the editions current when the "
                "course workbook was compiled."
                % (ordinal(yl.pop()), ordinal(gl.pop())),
                "01d_identity_all32.csv:source_version",
                "**판본을 적는 것은 재현을 위해서이지 목록이 최신이라는 "
                "뜻이 아니다.** INCB 는 판본마다 물질을 더하고 뺀다. 그리고 "
                "이 32 종은 판본 전체가 아니라 수업 자료가 골라 둔 부분집합이고, "
                "국제 통제 목록은 대한민국 현행 마약류 목록과 같지 않다",
                "01d_identity_all32.csv 의 source_version 칸에서 판본 번호를 "
                "뽑아, Yellow 와 Green 이 각각 한 판본인지 확인하고 쓴다")
        else:
            print("  [치명] §1.1 이 요구하는 INCB 판본을 쓰지 못했다. "
                  "source_version 에서 Yellow %r / Green %r 가 나왔다. "
                  "판본이 한 가지가 아니면 어느 판본인지 적을 수 없다."
                  % (sorted(yl), sorted(gl)))

    # ── 식별정보 검토의 결과 (§1.1) ─────────────────────────
    # **과제가 명시적으로 요구하는 일인데 보고서가 한 번도 보여 주지 않고 있었다.**
    # `INCB_수업안내.md:58-59` 의 학생 수행 사항 1번은 IDS 코드·Schedule·원문
    # 페이지·PubChem CID·조회일 기록을, 2번은 식별자 일치 검토와 모호한 연결의
    # 미확정 표시를 요구한다. 2026-12-20 감사 전까지 99개 사실 어느 것도, 표나
    # 그림 어느 것도 이걸 담고 있지 않았다. 자료는 처음부터 있었다.
    #
    # 조회일은 32 중 5 행에만 있다. 그걸 채워 넣지 않고 **모자란 대로 적는다** -
    # 과제가 조회일을 달라고 했으므로 빠졌다는 것도 보고할 결과다.
    idp = rd("01d_identity_all32.csv")
    if idp is not None:
        def _filled(col):
            if col not in idp.columns:
                return 0
            return int(idp[col].astype(str).str.strip().replace(
                {"nan": "", "None": ""}).ne("").sum())
        n = len(idp)
        grades = sorted(set(idp["lookup_method_grade"].astype(str).str.strip())
                        ) if "lookup_method_grade" in idp.columns else []
        n_date = _filled("retrieved_date")
        n_note = _filled("review_note")
        have = [c for c in ("ids_code", "schedule", "source_pdf_page",
                            "pubchem_cid") if _filled(c) == n]
        if len(have) == 4 and len(grades) == 1:
            add("01d_identity_all32.csv", "report §superseded", "design",
                "Every one of the %d scheduled substances carries its INCB IDS "
                "code, its Schedule, the page of the source list it was read "
                "from, and a PubChem CID, and all %d were matched on CAS "
                "number rather than on name, which is the strongest key "
                "available. The identity review left no link ambiguous, so "
                "nothing in the grid is marked undetermined. The retrieval "
                "date, however, is recorded for only %d of the %d."
                % (n, n, n_date, n),
                "01d_identity_all32.csv:ids_code, schedule, source_pdf_page, "
                "pubchem_cid, lookup_method_grade, review_note, retrieved_date",
                "**일치한다는 것과 같은 물질이라는 것은 다르다.** CAS 로 "
                "맞춘 것은 이름으로 맞춘 것보다 강하지만, 염·수화물·입체이성질체를 "
                "가르지 않는다. 미확정이 한 건도 없다는 것은 이 32 종에 모호한 것이 "
                "없었다는 뜻이지 검토가 엄격했다는 증거가 아니다. 그리고 조회일이 "
                "32 중 %d 행에만 있는 것은 과제가 요구한 항목에 미달한 것이다. "
                "채워 넣지 말고 빠졌다고 적어라" % n_date,
                "01d_identity_all32.csv 에서 ids_code·schedule·source_pdf_page·"
                "pubchem_cid 가 찬 행을 세고, lookup_method_grade 의 값이 "
                "한 가지인지 보고, review_note 와 retrieved_date 가 비지 "
                "않은 행을 센다")
        else:
            print("  [치명] §1.1 의 식별정보 사실을 쓰지 못했다. "
                  "32행 다 찬 칸 %r / lookup_method_grade %r"
                  % (have, grades))

    # ── 구조 비교 방법 (§3.1) ────────────────────────────────────────
    # 방법 기술이므로 결과 절(§4.2)이 아니라 방법 절이 소유한다.
    # `02:113` 과 `03` 의 §3.1 키워드가 둘 다 여기에 둔다. §4.2 는 결과만 쓰고
    # 지표 이름만 부른다.
    sim = rd("66_pairwise_similarity.csv")
    if sim is not None and "tanimoto_morgan2_2048" in sim.columns:
        add("66_pairwise_similarity.csv", "report §3.1", "design",
            "Structural comparison is Tanimoto similarity over Morgan "
            "fingerprints of radius 2 folded to 2048 bits, computed with "
            "RDKit from the isomeric SMILES of both arms.",
            "66_pairwise_similarity.csv:tanimoto_morgan2_2048",
            "**지문 설정이 답을 바꾼다.** 반지름과 비트 수를 달리 잡으면 같은 "
            "두 분자의 유사도가 달라지므로, 이 수치는 이 설정 아래에서만 "
            "비교 가능하다. 그리고 구조 유사도는 작용의 유사성이 아니다 - "
            "지문이 닮았다는 것은 부분구조가 겹친다는 뜻이다",
            "66_pairwise_similarity.csv 의 열 이름이 지문 설정을 담고 있고, "
            "계산은 scripts/66_structural_basis.py 의 "
            "GetMorganGenerator(radius=2, fpSize=2048) 이다")

    # ── 기전 유전자족 (§4.3 과 §4.2) ─────────────────────────────────
    fam = rd("67_mechanism_family_overlap.csv")
    if fam is not None and "n_in_both_arms" in fam.columns:
        cyp = fam[fam.gene_family.astype(str).str.upper().str.startswith("CYP")]
        if len(cyp):
            r = cyp.iloc[0]
            add("67_mechanism_family_overlap.csv", "report §4.3", "derived",
                "Cytochrome P450 is the one gene family both arms occupy: %d "
                "members are recorded for the drug arm, %d for the "
                "insecticide arm, and %d are shared."
                % (int(r.n_in_drug_arm), int(r.n_in_insecticide_arm),
                   int(r.n_in_both_arms)),
                "67_mechanism_family_overlap.csv:n_in_drug_arm,"
                "n_in_insecticide_arm,n_in_both_arms",
                "**유전자를 공유한다는 것은 같은 분자를 함께 다룬다는 뜻이지 "
                "두 물질이 상호작용한다는 측정이 아니다.** 그리고 이것은 "
                "검색된 기록이 적은 것을 센 값이라, 한 팔이 다른 팔보다 훨씬 "
                "많이 측정된 사정이 그대로 들어 있다",
                "67_mechanism_family_overlap.csv 에서 CYP 행의 세 열을 읽는다")
        oth = fam[~fam.gene_family.astype(str).str.upper().str.startswith("CYP")]
        if len(oth):
            #  은 한국어 칸이다. 주장 문장은 영문 보고서의
            # 본문이 되므로 기호에 붙는 영문 이름을 따로 둔다.
            FAM_EN = {
                "GABR": "GABA-A receptor subunits",
                "SCN": "voltage-gated sodium channel alpha and beta subunits",
                "CYP": "cytochrome P450",
                "CHRN": "nicotinic acetylcholine receptor subunits",
            }
            bits = []
            for _, r in oth.iterrows():
                key = str(r.gene_family).strip().upper()
                nm = FAM_EN.get(key)
                if nm is None:
                    nm = ("UNTRANSLATED GENE FAMILY %r - add an English name "
                          "to FAM_EN in scripts/95_claim_register.py" % key)
                bits.append("%s, %d against %d with %d shared"
                            % (nm, int(r.n_in_drug_arm),
                               int(r.n_in_insecticide_arm),
                               int(r.n_in_both_arms)))
            add("67_mechanism_family_overlap.csv", "report §4.2", "derived",
                "The gene families that define each arm's own mechanism are "
                "the ones that do not overlap: %s." % "; ".join(bits),
                "67_mechanism_family_overlap.csv:gene_family,n_in_drug_arm,"
                "n_in_insecticide_arm,n_in_both_arms",
                "어느 팔에 한 유전자족이 없다는 것은 **검색된 기록이 그것을 "
                "적지 않았다**는 뜻이지 그 팔이 그 족과 무관하다는 증명이 "
                "아니다. 공유가 한 종뿐인 족을 두고 '0 이다' 라고 쓰면 과장이다",
                "67_mechanism_family_overlap.csv 에서 CYP 가 아닌 행들을 읽는다")

    # ── 연령 개인차 (§4.7) ───────────────────────────────────────────
    di = rd("30_individual_distributions.csv")
    if di is not None:
        ab = di[di.covariate == "age_band"]
        ab = ab[ab.level.astype(str) != "missing"]
        if len(ab) >= 2:
            lo = ab.loc[ab.ao_reported_fraction.idxmax()]
            hi = ab.loc[ab.ao_reported_fraction.idxmin()]
            add("30_individual_distributions.csv", "report §4.7", "derived",
                "The widest individual difference is by age: %.2f%% of the %s "
                "reports about the %s band mention the adverse outcome, "
                "against %.2f%% of the %s reports about the %s band, a ratio "
                "of %.1f."
                % (lo.ao_reported_fraction * 100, fmt(lo.n_reports), lo.level,
                   hi.ao_reported_fraction * 100, fmt(hi.n_reports), hi.level,
                   lo.ao_reported_fraction / hi.ao_reported_fraction),
                "30_individual_distributions.csv:covariate,level,"
                "ao_reported_fraction",
                "이것은 **보고 빈도의 차이이지 발생률의 차이가 아니다.** "
                "자발보고에는 분모가 없다. 그리고 연령대별로 처방되는 약도, "
                "보고하는 사람도, 적응증도 다르다 - 소아 보고가 더 자주 호흡 "
                "억제를 적는 데에는 소아에게 보고가 더 선별적으로 올라간다는 "
                "사정이 섞여 있을 수 있다",
                "covariate=='age_band' 에서 missing 을 뺀 뒤 "
                "ao_reported_fraction 의 최대와 최소의 비를 낸다")

    # ── 대조어 특이성 (§4.7) ─────────────────────────────────────────
    # `02` 는 "대조어도 함께 올라간다" 를 적으라고 하는데 그 수가 등록부에
    # 없었다. 이 숫자가 없으면 특이성 없음이라는 결론 자체를 쓸 수 없다.
    ps = rd("31_psych_faers_signals.csv")
    if ps is not None and {"pt_group", "ror_lo95"} <= set(ps.columns):
        nc = ps[ps.pt_group == "negative_control"]
        if len(nc):
            up = int((nc.ror_lo95 > 1).sum())
            add("31_psych_faers_signals.csv", "report §4.7", "derived",
                "Specificity did not appear: %d of the %d clinically "
                "unrelated control terms are also reported "
                "disproportionately, their confidence intervals excluding "
                "one, so an odds ratio above one is on its own a property of "
                "the comparator rather than of psychiatric outcomes."
                % (up, len(nc)),
                "31_psych_faers_signals.csv:pt_group,ror_lo95",
                "**이것은 정신질환 신호를 반박하는 것이 아니라 비교 기준을 "
                "바꾸라는 뜻이다.** 대조어가 함께 오르는 것은 이 격자의 "
                "보고가 FAERS 전체보다 전반적으로 많이 적힌다는 뜻이고, "
                "그래서 이 연구는 대조 범위를 넘는 항목만 특이한 것으로 "
                "다룬다. 대조어 10 개는 결과를 보기 전에 골랐지만 10 개는 "
                "적은 수이고, '임상적으로 무관' 하다는 판단 자체가 분석자의 "
                "것이다",
                "31_psych_faers_signals.csv 에서 pt_group=='negative_control' "
                "행 가운데 ror_lo95 > 1 인 것을 센다")

    # ── 혼합의 세 가지 결과 (§1.2) ───────────────────────────────────
    nm = rd("65_framework_statements.csv")
    if nm is not None:
        add("65_framework_statements.csv", "report §1.2", "design",
            "A mixture can fall short of, match, or exceed the effect "
            "predicted from each component alone, and only the third is "
            "synergy. Matching the prediction is additivity, and additivity "
            "is itself mixture toxicity: under it two substances each below "
            "their own threshold can together cross the combined threshold. "
            "Claiming synergy instead requires four arms, each component "
            "alone, the combination, and the null model.",
            "65_framework_statements.csv",
            "**이 구분이 보고서 전체를 떠받친다.** 가산을 상승작용의 약한 "
            "형태로 적으면 안 되고, 혼합독성을 상승작용과 같은 말로 써도 안 "
            "된다. 네 팔 요구는 이 연구가 상승작용을 주장하지 못하는 이유 "
            "자체다",
            "65_framework_statements.csv 의 틀 진술을 읽는다. 이 문장은 수치 "
            "주장이 아니라 정의이므로 재계산 대상이 아니다")

    # ── 식별자 결합 (§2.2) ───────────────────────────────────────────
    ev = rd("evidence_table.csv")
    if ev is not None:
        add("evidence_table.csv", "report §2.2", "design",
            "Every join between data types is made on an identifier, never on "
            "name similarity: substances enter from the INCB list and reach "
            "each source through the identifier that source indexes, an "
            "InChIKey for a structure, a UniProt accession for a protein and "
            "an HGNC symbol for a gene. The evidence table therefore "
            "separates two kinds of edge, the ones a database recorded and "
            "the ones this analysis proposed by placing two records side by "
            "side.",
            "evidence_table.csv:source_db,relation",
            "**분석자가 제안한 연결을 데이터베이스가 기록한 관계처럼 적으면 "
            "안 된다.** 이 연구의 교차 연결은 거의 전부 제안 쪽이다 - 어떤 "
            "데이터베이스도 중추억제제와 살충제 성분을 함께 기록하지 않았다",
            "evidence_table.csv 의 relation 과 source_db 를 보고, 결합 규칙은 "
            "각 수집 스크립트의 질의 키를 확인한다")


# ────────────────────────────────────────────────── 2. 그림 설명문
def from_figures():
    fm = rd("figure_manifest.csv", os.path.join(PROJ, "report"))
    if fm is None:
        print("  [없음] figure_manifest.csv")
        return
    for _, r in fm.iterrows():
        cap = str(r.caption)
        # 숫자가 든 설명문만 주장으로 본다. "왼쪽은 ~이다" 같은 안내문은
        # 참/거짓을 물을 대상이 아니다.
        kind = "derived" if re.search(r"\d", cap) else "design"
        add("figure_manifest.csv", str(r.figure), kind, cap,
            str(r.file), "", "그림을 그린 스크립트의 입력 CSV 에서 다시 센다")


# ───────────────────────────────────────── 3. 교차 도메인 분석의 머리 숫자
def from_crossdomain():
    # 이 파일은 metric/value 두 열이다. 예전에는 "metric = value" 를 그대로
    # 주장 문장으로 넣었는데, 주장 문장은 **보고서 본문이 되는 칸**이므로
    # `n_cross_pairs = 338` 같은 변수 덤프를 넣으면 작성 모델이 쓸 수 없다.
    # 변수명을 보고서가 읽을 영어 문장으로 옮긴다. 이 아홉 개는 교차 분석의
    # 중심 숫자라 더욱 그렇다.
    METRIC_EN = {
        "n_drug_substances_with_genes":
            "%s of the 32 scheduled CNS depressants have at least one gene "
            "recorded against them in the evidence table.",
        "n_insecticide_substances_with_genes":
            "%s of the 15 household insecticide ingredients have at least one "
            "gene recorded against them.",
        "n_gene_symbols_total":
            "The two arms together reach %s distinct gene symbols.",
        "n_neuro_reference_genes":
            "The neurotoxicity and nervous-system reference set against which "
            "those symbols are checked holds %s genes.",
        "n_cross_pairs":
            "Restricting the 480 cross pairs to those with a gene on both "
            "sides leaves %s pairs, which is the grid every cross-domain "
            "result below is computed on.",
        "n_cross_pairs_sharing_neuro_gene":
            "%s of those pairs share at least one gene that is in the "
            "neurotoxicity reference set.",
        "n_cyp_bridge_rows":
            "The cytochrome bridge, which pairs a drug recorded as a "
            "substrate with an insecticide recorded against the same isoform, "
            "holds %s rows.",
        "n_inhibitor_x_substrate":
            "%s of those rows place a recorded inhibitor opposite a recorded "
            "substrate, the configuration in which a pharmacokinetic "
            "interaction is expected.",
        "n_pathways_both_arms":
            "%s pathways are annotated on both arms.",
    }
    # **절은 지표 이름으로 정한다.** 이 호출부 하나가 여러 절의 주장을 낳기
    # 때문이다. 문장 조각으로 절을 추측하던 방식은 두 번 틀렸다 - 짧은 조각이
    # 남의 주장을 끌어갔다. 지표 이름은 파일의 열 값이라 바뀌지 않는다.
    # 근거: 02_structure_and_placement.md §3.1 (격자 구성), §4.2 (만나는 지점),
    # §4.3 (시토크롬 다리).
    METRIC_SECTION = {
        "n_cross_pairs": "3.1",
        "n_cross_pairs_sharing_neuro_gene": "3.1",
        "n_drug_substances_with_genes": "3.1",
        "n_insecticide_substances_with_genes": "3.1",
        "n_gene_symbols_total": "4.2",
        "n_neuro_reference_genes": "4.2",
        "n_pathways_both_arms": "4.2",
        "n_cyp_bridge_rows": "4.3",
        "n_inhibitor_x_substrate": "4.3",
    }
    s = rd("49_crossdomain_summary.csv")
    if s is not None:
        for _, r in s.iterrows():
            tmpl = METRIC_EN.get(str(r.metric))
            if tmpl is None:
                sent = ("UNTRANSLATED METRIC %r = %s - do not put this in the "
                        "report; add an English sentence to METRIC_EN in "
                        "scripts/95_claim_register.py first."
                        % (str(r.metric), r.value))
            else:
                sent = tmpl % fmt(r.value)
            where = METRIC_SECTION.get(str(r.metric))
            if where is None:
                where = "report §unplaced"
            else:
                where = "report §" + where
            add("49_crossdomain_summary.csv", where, "derived",
                sent, "49_crossdomain_summary.csv:metric,value",
                "이 값은 쌍 수·유전자 수의 집계이지 결합 효과의 측정이 아니다",
                "49_cross_domain_neuro.py 를 다시 돌리면 같은 값이 나와야 한다")

    cd = rd("49_crossdomain_shared_genes.csv")
    if cd is not None and len(cd):
        t = cd.sort_values("n_shared_neuro", ascending=False).iloc[0]
        add("49_crossdomain_shared_genes.csv", "report §4.2", "inferred",
            "%s and %s share %d neuro-reference genes, permutation q = %s, the "
            "highest of %d drug x insecticide pairs."
            % (t.drug, t.insecticide, int(t.n_shared_neuro),
               ("%.4f" % float(t.perm_q_neuro)) if pd.notna(t.perm_q_neuro) else "n/a",
               len(cd)),
            "49_crossdomain_shared_genes.csv:n_shared_neuro,perm_q_neuro",
            "공유 표적은 결합 효과가 아니다. 어떤 DB 도 이 두 물질을 함께 "
            "기록하지 않았으므로 이 연결은 전부 분석자의 제안이다",
            "두 팔의 유전자 집합을 교집합하고 2000회 치환 귀무분포와 비교한다")

    cb = rd("49_cyp_bridge.csv")
    if cb is not None and len(cb):
        h = cb[(cb.configuration == "inhibitor_x_substrate")
               & cb.is_human_record.fillna(False).astype(bool)]
        if len(h):
            add("49_cyp_bridge.csv", "report §superseded", "inferred",
                "In %d human-record rows covering %d drug x insecticide pairs, a "
                "pyrethroid is curated as decreasing the activity of a CYP isoform "
                "for which the drug is a labelled substrate."
                % (len(h), h.groupby(["drug", "insecticide"]).ngroups),
                "49_cyp_bridge.csv:configuration,is_human_record",
                "약물 쪽 역할은 라벨 문장에서 뽑은 것이고 살충제 쪽 방향은 CTD 가 "
                "적은 것이다. 두 관측을 붙인 배치이지 상호작용의 측정이 아니며, "
                "CYP3A 라벨을 CYP3A4 에 맞춘 넓힘이 들어 있다",
                "configuration 과 is_human_record 로 거른 뒤 (drug, insecticide) 로 센다")

    # BindingDB 가 CTD 가 못 준 것을 줬다. PBO 의 CYP3A4 억제를 **측정값**으로
    # 가진 유일한 출처다. 이것은 큐레이션된 방향(increases/decreases)이 아니라
    # 농도다. 다리 논증에서 질적 배치와 정량 상수는 다른 등급의 근거다.
    bd = rd("50_bindingdb_affinity.csv")
    if bd is not None and len(bd):
        pbo = bd[bd.substance.astype(str).str.contains("Piperonyl", case=False,
                                                       na=False)
                 & bd.target_gene_symbol.astype(str).eq("CYP3A4")]
        if len(pbo):
            r0 = pbo.iloc[0]
            add("50_bindingdb_affinity.csv", "report §superseded", "measurement",
                "BindingDB holds a measured inhibition constant for piperonyl "
                "butoxide against human CYP3A4: %s %s %g %s, matched on an exact "
                "InChIKey, in %d deposited records (%s)."
                % (r0.measure, r0.relation, float(r0.value), r0.unit, len(pbo),
                   ", ".join(sorted(set(pbo.assay_or_article_id.astype(str))))),
                "50_bindingdb_affinity.csv:substance,target_gene_symbol,value",
                "체외 효소 억제 농도다. 사람이 실제 노출에서 그 농도에 이르는지는 "
                "이 값이 말하지 않는다. 노출 추정 없이 상호작용의 크기로 읽으면 "
                "안 된다",
                "substance 에 Piperonyl, target_gene_symbol 이 CYP3A4 인 행을 센다")

            lab = rd("02_label_cyp_summary.csv")
            if lab is not None:
                sub3a = sorted(set(lab[lab.isoform.astype(str).str.startswith("CYP3A")
                                       & lab.role.astype(str).eq("substrate")]
                                   .drug.astype(str).str.upper()))
                if sub3a:
                    add("50_bindingdb_affinity.csv + 02_label_cyp_summary.csv",
                        "report §4.4", "inferred",
                        "The measured CYP3A4 inhibition by piperonyl butoxide meets "
                        "%d grid drugs whose labels record them as CYP3A substrates "
                        "(%s). Inhibitor and substrate are both present, which is "
                        "the configuration under which competition for the enzyme "
                        "is plausible."
                        % (len(sub3a), ", ".join(sub3a).lower()),
                        "50_bindingdb_affinity.csv + 02_label_cyp_summary.csv",
                        "두 관측을 분석자가 붙인 배치다. 어느 자료도 이 두 물질을 "
                        "함께 투여한 결과를 재지 않았다. 그럼직함이지 상호작용의 "
                        "측정이 아니며, 노출 농도 추정이 없다",
                        "라벨의 CYP3A 기질 약물 목록과 BindingDB 의 PBO 행을 맞춘다")

    # 49 레이어의 gap() 메모는 **한국어 내부 진단문**이다. 예전에는 그것을
    # 그대로 주장 문장으로 넣었는데, 주장 문장은 영문 보고서의 본문이 되는
    # 칸이므로 한국어가 그대로 보고서에 실릴 뻔했다. 사유 코드마다 영문을
    # 따로 적고, 모르는 코드가 오면 조용히 넘기지 말고 **드러나게 적는다.**
    GAP_EN = {
        "pbo_no_inhibition_row":
            "Piperonyl butoxide is formulated as a synergist precisely to "
            "inhibit cytochrome P450, yet none of its %d curated rows in the "
            "bridge records inhibition; the curated direction is induction. "
            "The record is reported as it stands rather than as the "
            "formulation purpose would predict.",
        "no_human_record":
            "Every row of the bridge for this comparison comes from a "
            "non-human species, so it cannot be read as a statement about "
            "people.",
    }
    g = rd("49_crossdomain_gaps.csv")
    if g is not None:
        br = rd("49_cyp_bridge.csv")
        n_pbo = 0
        if br is not None and "insecticide" in br.columns:
            n_pbo = int(br.insecticide.astype(str)
                        .str.contains("iperonyl", case=False, na=False).sum())
        for _, r in g.iterrows():
            tmpl = GAP_EN.get(str(r.reason))
            if tmpl is None:
                sent = ("UNTRANSLATED GAP ROW %r - do not use this sentence "
                        "in the report; add an English rendering to GAP_EN in "
                        "scripts/95_claim_register.py first." % str(r.reason))
            elif "%d" in tmpl:
                sent = tmpl % n_pbo
            else:
                sent = tmpl
            add("49_crossdomain_gaps.csv", "report §4.3", "negative",
                sent, "49_crossdomain_gaps.csv:reason,detail",
                "기대와 어긋난 기록이다. 본문에서 빼면 안 된다",
                "49_crossdomain_gaps.csv 의 reason 을 보고, 건수는 "
                "49_cyp_bridge.csv 에서 PBO 행을 센다")


# ─────────────────────────────────────────── 4. 상승작용 선별과 그 반증
def from_synergy():
    """상승작용 선별과 그 반증.

    여기 문장들은 critic 검토(2026-12-19) 뒤에 고쳐 쓴 것이다. 처음 판은
    "378행이 FDR 5% 를 통과했다" 로 끝나서, 가드가 #123 을 언급해도 머리
    숫자가 발견처럼 읽혔다. 선별 자체가 **희귀도 순**이라는 것이 문장 안에
    들어가야 한다.
    """
    cand = rd("39_synergy_candidates.csv")
    allt = rd("39_synergy_tests_all.csv")
    if cand is not None and len(cand) and allt is not None:
        from scipy.stats import spearmanr
        r = spearmanr(cand.fold_over_independence, cand.n_pair_reports)
        add("39_synergy_candidates.csv", "report §superseded", "derived",
            "The reporting-independence screen, which applies the Bliss formula "
            "to co-reporting frequencies rather than to a dose-response curve, leaves %d pair-by-reaction rows at "
            "Benjamini-Hochberg 5%%, but what the screen ranks is rarity, not "
            "interaction: fold over independence falls as a pair accumulates "
            "reports (Spearman rho = %.3f, p = %.0e), the surviving rows have a "
            "median of %s pair reports against %s across all %d rows tested, and "
            "the two combinations the FDA gave a boxed warning in 2016 score "
            "below independence and are not candidates."
            % (len(cand), r.statistic, r.pvalue,
               fmt(cand.n_pair_reports.median()), fmt(allt.n_pair_reports.median()),
               len(allt)),
            "39_synergy_candidates.csv:fold_over_independence,n_pair_reports",
            "희귀도 순 목록의 길이이지 상호작용의 개수가 아니다. 상위는 중복 "
            "보고로 무너졌다(attempts_log #123, #140)",
            "fold_over_independence 와 n_pair_reports 의 Spearman 을 다시 낸다")

    # 지문 묶기. #140 에서 손으로 확인한 것을 주장으로 올린다. 이것이 지금
    # 이 프로젝트가 상승작용에 대해 가진 가장 강한 **참인** 문장이다.
    rep = os.path.join(DATA, "03_faers_reports.parquet")
    if os.path.exists(rep):
        try:
            df = pd.read_parquet(rep, columns=[
                "primarysourcecountry", "age_years", "patientsex",
                "opioids_present", "benzos_present", "ao_respiratory_depression"])
            op = df.opioids_present.fillna("").astype(str).str.upper()
            bz = df.benzos_present.fillna("").astype(str).str.upper()
            out = {}
            for b, o in (("CLOBAZAM", "HYDROMORPHONE"), ("CLOBAZAM", "METHADONE")):
                m = (bz.str.contains(b) & op.str.contains(o)
                     & df.ao_respiratory_depression.fillna(0).astype(bool))
                sdf = df[m]
                fp = (sdf.primarysourcecountry.fillna("?").astype(str) + "|"
                      + sdf.age_years.round(0).fillna(-1).astype(int).astype(str)
                      + "|" + sdf.patientsex.fillna("?").astype(str))
                vc = fp.value_counts()
                out[(b, o)] = (len(sdf), fp.nunique(), vc.index[0], int(vc.iloc[0]))
            (n1, f1, k1, c1) = out[("CLOBAZAM", "HYDROMORPHONE")]
            (n2, f2, k2, c2) = out[("CLOBAZAM", "METHADONE")]
            add("03_faers_reports.parquet", "report §superseded", "derived",
                "The two highest-scoring clobazam pairs are not independent of each "
                "other. Fingerprinting reports by (reporter country, age, sex), "
                "clobazam with hydromorphone has %d reports naming respiratory "
                "depression but only %d distinct fingerprints, %d of them %s; "
                "clobazam with methadone has %d reports and %d fingerprints, %d of "
                "them %s. The two pairs share their dominant fingerprint, so the "
                "second is not a replication of the first."
                % (n1, f1, c1, k1, n2, f2, c2, k2),
                "03_faers_reports.parquet:primarysourcecountry,age_years,patientsex",
                "지문 묶기는 근사다. 같은 나이·성별의 다른 환자가 한 사례로 묶일 "
                "수 있고, 그 방향은 보수적이다(사례 수를 적게 센다)",
                "parquet 를 읽어 두 쌍을 거르고 세 열로 지문을 만들어 센다")
        except Exception as e:  # 열이 바뀌면 조용히 빠지지 않게 기록한다
            add("03_faers_reports.parquet", "report §4.6", "negative",
                "The fingerprint check could not be run: %s" % e,
                "03_faers_reports.parquet",
                "확인할 수 없는 것은 확인된 것이 아니다", "")

    d = rd("39d_dedup_screen.csv")
    if d is None:
        add("(missing)", "report §4.6", "negative",
            "39d_dedup_screen.csv does not exist, so the duplicate-case, "
            "within-pair-rank and time-stability gates described in "
            "39d_dedup_screen.py have not been applied to the synergy candidates.",
            "scripts/39d_dedup_screen.py",
            "이 파일이 없는 동안 상승작용 후보는 반증이 끝나지 않은 상태다. "
            "쓰여 있는 반증과 실행된 반증은 다르다(#136)", "")
    else:
        kept = d
        for col in ("passes_all", "verdict", "survives"):
            if col in d.columns:
                kept = d[d[col].astype(str).str.lower().isin(["true", "pass", "1"])]
                break
        add("39d_dedup_screen.csv", "report §superseded", "negative",
            "After the duplicate-case, within-pair-rank and time-stability gates, "
            "%d of %d screened rows survive." % (len(kept), len(d)),
            "39d_dedup_screen.csv",
            "지문 묶기는 근사이고 보수적이다. FAERS 동시보고는 여전히 동시복용이 "
            "아니다", "39d_dedup_screen.py 를 다시 돌린다")

    nc = rd("39b_synergy_negative_control.csv")
    if nc is not None and len(nc) and "control_type" in nc.columns:
        vc = nc.control_type.value_counts().to_dict()
        add("39b_synergy_negative_control.csv", "report §superseded", "negative",
            "Of the %d rows in the negative control, %d are the test arm itself "
            "(our_pair_target_reaction). Only the %d unrelated-partner rows test "
            "whether the excess is specific to the combination; the %d "
            "unrelated-reaction rows chose nausea, headache, rash and diarrhoea, "
            "which serious-case reports rarely record at all, so that arm measures "
            "severity rather than specificity."
            % (len(nc), vc.get("our_pair_target_reaction", 0),
               vc.get("unrelated_partner_drug", 0),
               vc.get("our_pair_unrelated_reaction", 0)),
            "39b_synergy_negative_control.csv:control_type",
            "짝 대조가 버틴다 해도, 한 사례가 CNS 억제제 제조사들에 걸쳐 복제된 "
            "경우와 상승작용을 가르지 못한다(attempts_log #124, #140)",
            "control_type 으로 세어 본다")


# ─────────────────────────────────────────── 5. 방법 간 불일치와 민감도
def from_methods():
    ag = rd("methods_agreement.csv")
    if ag is not None and len(ag):
        lo = ag.sort_values("kendall_tau_b").iloc[0]
        hi = ag.sort_values("kendall_tau_b").iloc[-1]
        add("methods_agreement.csv", "report §superseded", "derived",
            "Agreement between the ranking methods spans tau-b = %.3f (%s against "
            "%s, over %d comparable pairs) to tau-b = %.3f (%s against %s). M1 "
            "compared with itself at a different evidence grade agrees only at "
            "tau-b = %.3f, so instability within one method is as large as "
            "disagreement between methods."
            % (float(lo.kendall_tau_b), lo.method_a, lo.method_b,
               int(lo.n_comparable_pairs), float(hi.kendall_tau_b),
               hi.method_a, hi.method_b,
               float(ag[(ag.method_a.str.startswith("M1"))
                        & (ag.method_b.str.startswith("M1"))]
                     .kendall_tau_b.iloc[0])
               if len(ag[(ag.method_a.str.startswith("M1"))
                         & (ag.method_b.str.startswith("M1"))]) else float("nan")),
            "methods_agreement.csv:kendall_tau_b,n_comparable_pairs",
            "일치도가 낮다는 것은 방법들이 서로 다른 것을 재고 있다는 뜻이지 "
            "하나가 틀렸다는 뜻이 아니다. 10번 비교이므로 개별 p 값은 다중비교 "
            "보정 없이 읽으면 안 된다", "20_methods.py 를 다시 돌린다")

    ms = rd("methods_m1_sensitivity.csv")
    if ms is not None and len(ms):
        tot = int(ms.pairs_total.iloc[0]) if "pairs_total" in ms.columns else None
        add("methods_m1_sensitivity.csv", "report §superseded", "derived",
            "Of %s pairs, the shared-node count scores %s. The zero at the "
            "strictest grade is a coverage artifact rather than an absence of "
            "sharing: too few substances carry any A-grade gene for a pair to "
            "share one, and at the broadest grade the metric is true of almost "
            "every pair."
            % (tot if tot else "the", "; ".join(
                "%s -> %s" % (r.grade_filter, r.pairs_with_shared_node)
                for _, r in ms.iterrows())),
            "methods_m1_sensitivity.csv:grade_filter,pairs_with_shared_node",
            "임계값 없이 공유 노드 수를 인용하면 안 된다(attempts_log #12). "
            "가장 엄격한 등급에서 0 이라는 사실을 같이 적어야 한다",
            "20_methods.py 를 다시 돌린다")

    ns = rd("35_null_sensitivity.csv")
    if ns is not None and len(ns) and "null_model" in ns.columns:
        q = ns[ns.question.str.contains("benzodiazepine", case=False, na=False)] \
            if "question" in ns.columns else ns
        sig = int(q.significant_at_05.fillna(False).astype(bool).sum()) \
            if "significant_at_05" in q.columns else -1
        rev = int((~q.same_direction.fillna(True).astype(bool)).sum()) \
            if "same_direction" in q.columns else -1
        add("35_null_sensitivity.csv", "report §3.2", "negative",
            "The verdict on the benzodiazepine effect changes with the null model "
            "chosen. Across the %d null models tested, %d reach p < 0.05 and %d "
            "reverses direction outright."
            % (int(ns.null_model.nunique()), sig, rev),
            "35_null_sensitivity.csv:null_model,significant_at_05,same_direction",
            "기준선을 고른 것은 분석자이지 자료가 아니다. 결과가 갈렸다는 사실 "
            "자체가 결과다. 행 수(8)는 모형 수(4)가 아니다",
            "null_model.nunique() 로 모형 수를 센다")


# ─────────────────────────────────────────── 6. 입력 검증이 막아 둔 것





def from_db_contribution():
    """61. DB 다양성을 세는 대신 **재는** 층."""
    c = rd("61_db_contribution.csv")
    lo = rd("61_leave_one_out.csv")
    sv = rd("61_silence_vs_absence.csv")
    if c is None or not len(c):
        return
    col = "sole_source_nodes" if "sole_source_nodes" in c.columns else None
    if col:
        zero = c[c[col].fillna(0) == 0]
        add("61_db_contribution.csv", "report §2.1", "derived",
            "Database diversity is measured here, not asserted. Of %d normalised "
            "resources, %d reach the evidence table, and %d of those contribute "
            "no node that another database does not already name. Their work is "
            "replication and relation volume, not coverage."
            % (len(c), int(c.get("in_evidence_table", c[col].notna()).sum())
               if "in_evidence_table" in c.columns else len(c), len(zero)),
            "61_db_contribution.csv:sole_source_nodes",
            "고유 노드가 0이라는 것이 쓸모가 없다는 뜻은 아니다. STRING 은 고유 "
            "노드가 0이지만 유전자-유전자 간선의 유일한 출처다. 노드 기여와 "
            "관계 기여를 섞어 세면 안 된다",
            "sole_source_nodes 가 0인 DB 를 센다")

    if lo is not None and len(lo):
        add("61_leave_one_out.csv", "report §4.1", "derived",
            "No single database removal destroys the cross-domain result: with "
            "each contributing database dropped in turn, pairs sharing a neuro "
            "gene fall from the baseline but never to zero. That is the strongest "
            "defence of the multi-database design.",
            "61_leave_one_out.csv",
            "그러나 **순위는 견고하지 않다.** ChEMBL 을 빼면 1위 쌍이 바뀌고 "
            "최대 공유가 48에서 14로 내려간다. 수렴의 존재와 1위 쌍의 정체는 "
            "다른 주장이며, 본문이 1위 쌍을 내세울 때 이 단서가 필요하다",
            "DB 를 하나씩 빼고 공유 쌍 수와 1위 쌍을 다시 센다")

    if sv is not None and len(sv):
        add("61_silence_vs_absence.csv", "report §2.1", "negative",
            "A database's zero is that database's zero, not the substance's. For "
            "%d facts this project relies on, at least one database was queried "
            "and returned nothing while another returned rows. The clearest is "
            "piperonyl butoxide inhibiting a human CYP: CTD, the FDA DDI table "
            "and the openFDA label all return nothing, while ChEMBL and BindingDB "
            "both hold measured values."
            % len(sv),
            "61_silence_vs_absence.csv",
            "이것이 DB 다양성이 필요한 **이유**다. 숫자를 늘리려는 것이 아니라 "
            "한 출처의 침묵을 물질의 침묵으로 읽지 않기 위해서다",
            "질의했으나 0인 DB 와 행을 돌려준 DB 를 사실별로 맞춘다")

    add("evidence_table.csv", "report §2.1", "negative",
        "EFSA and WHO were never queried as databases. The 25 authority-document "
        "rows were retrieved through Europe PMC and PubMed, and EFSA and WHO are "
        "their issuing bodies. The evidence table now carries source_db and "
        "issuing_body as separate fields.",
        "evidence_table.csv:source_db,issuing_body",
        "출처 귀속을 틀리게 적는 것은 과제 규칙상 자료 품질을 떨어뜨리는 "
        "일이다. 질의하지 않은 기관을 DB 목록에 올리면 안 된다",
        "source_db 에 EFSA/WHO 가 남아 있는지 센다. 0이어야 한다")

    # **질의해서 행을 받았는데 보고서가 기대지 않는 DB 가 열 곳 있다.** 평가항목
    # 1 은 "몇 개의 서로 다른 DB 에서 유의미한 정보를 얻었는가" 를 묻는데, 스킬은
    # 수를 **부풀리는 것**만 막고 **줄이는 것**은 막지 않았다. T1 22행에도,
    # 근거표 source_db 44개에도, 참고문헌에도 이 열 곳은 없다. 수치는 전부
    # 수집 파일에서 센 것이고, 20/40 은 **증거를 싣는 DB 의 수**로 그대로 둔다.
    add("05_ddinter_pairs.csv + 06_twosides_coverage.csv + 20_sider_coverage.csv "
        "+ 22_lincs_coverage.csv + 19_geo_coverage.csv + 16_clinicaltrials.csv "
        "+ 16_clinicaltrials_combination.csv + 17_atc_classes.csv "
        "+ 07_uniprot_proteins.csv + 08_hpa_tissue.csv + 18_pdbe_structures.csv",
        "report §2.1", "negative",
        "Ten further external databases were queried and returned "
        "substance-matched rows that the report rests no claim on, listed "
        "with the scale each returned in T6. Every one of them describes "
        "the drug arm, and not one records the two arms together: the 184 "
        "multi-substance trials cross benzodiazepine and opioid, and no "
        "insecticide appears in any of them.",
        "05_ddinter_pairs.csv;06_twosides_coverage.csv;20_sider_coverage.csv;"
        "22_lincs_coverage.csv;19_geo_coverage.csv;16_clinicaltrials.csv;"
        "16_clinicaltrials_combination.csv:cross_class;17_atc_classes.csv;"
        "07_uniprot_proteins.csv;08_hpa_tissue.csv;18_pdbe_structures.csv",
        "이 열 곳은 **증거표에 증거를 싣지 않는다** - 20개 외부 DB 와 40개 접근 "
        "경로는 증거를 싣는 DB 의 수이고 이 열 곳은 거기 들어가지 않는다. 등록 "
        "기록과 주석과 풀린 구조는 측정이 아니고, 이름이나 검색어로 맞춘 건수는 "
        "총계가 아니라 한계값이다. SIDER 4.1 은 2015년 배포본이라 2016년 "
        "오피오이드-벤조디아제핀 박스경고 이후가 반영돼 있지 않다",
        "열한 개 수집 파일의 행 수와 물질 수를 센다. cross_class=True 는 "
        "벤조디아제핀과 오피오이드를 가로지르는 것이지 두 팔을 가로지르는 것이 "
        "아니다")


def from_null_sensitivity():
    """62. 귀무모형을 못 바꾼다는 것이 결과다."""
    sm = rd("62_null_model_summary.csv")
    sn = rd("62_null_model_sensitivity.csv")
    if sm is None or not len(sm):
        return
    # "25 of 25" 로 적으면 §4.5 가 소유한 25 를 본문에서 두 번 쓰게 된다
    # (B8). 전부면 수를 쓰지 않고, 전부가 아닐 때만 수를 쓴다.
    _n_dep = int(sm.conclusion_depends_on_null_model.sum())
    _where = ("in every pair examined" if _n_dep == len(sm)
              else "in %d of the %d pairs examined" % (_n_dep, len(sm)))
    add("62_null_model_sensitivity.csv", "report §3.2", "negative",
        "Bliss independence cannot be computed from these data. It needs the "
        "dose-response slope, and ICE reports AC50, ACC, BMD and curve top but no "
        "slope. Assuming a Hill slope between 1 and 3 moves the predicted "
        "combined effect across a spread of %.2f to %.2f of normalised effect, "
        "which is larger than the effect being predicted, %s. Concentration "
        "addition requires no slope, which is why it is the null model these "
        "data support rather than a preference."
        % (sm.bliss_spread.min(), sm.bliss_spread.max(), _where),
        "62_null_model_summary.csv:bliss_spread",
        "여기 적힌 Bliss 수치는 **가정에서 나온 민감도**이지 결과가 아니다. 가정이 예측을 얼마나 흔드는지로만 적고, 측정으로는 적지 않는다",
        "기울기 1·2·3 에서 Bliss 예측의 변동폭을 본다")

    add("23_ice_neuro_endpoints.csv + 46_insecticide_ice_neuro.csv",
        "report §4.2", "negative",
        "The cholinergic bridge is not supported by measurement. Across the four "
        "TOX21 acetylcholinesterase antagonist assays, 19 substances were "
        "screened and none was called active, on either arm. This is consistent "
        "with the chemistry: the ingredient list contains pyrethroids, which act "
        "on the voltage-gated sodium channel, and no organophosphate or carbamate.",
        "ICE Call values for TOX21_AChE_* assays",
        "잘 검정된 음성이다. 기전을 나트륨채널·GABA 축으로 좁혀 준다. "
        "'assay 가 있다' 와 '활성이다' 는 다르다",
        "AChE 계열 assay 의 Call 열에서 Active 를 센다")


def from_pbo_drug_pk():
    """68. PBO 가 포유류에서 의약품 동태를 바꾼 기록, 그리고 그 한계."""
    pk = rd("68_pbo_drug_pk_interaction.csv")
    cov = rd("68_pk_query_coverage.csv")
    if pk is None or not len(pk):
        return

    # 인용 가부는 68 의 정규식이 아니라 68b 의 손 판정이 정한다.
    aud = rd("68b_pk_direction_audit.csv")
    if aud is not None and len(aud):
        n_ok = int((aud.audit_verdict == "ok").sum())
        n_blocked = int(aud.audit_verdict.isin(
            ["unsupported", "refuted", "qualified"]).sum())
        n_unaudited = int((aud.audit_verdict == "NOT_AUDITED").sum())
    else:
        n_ok = n_blocked = 0
        n_unaudited = len(pk)
    usable = pk.head(n_ok)   # 수를 세는 데만 쓴다
    grid = pk[pk.is_grid_drug.astype(str).str.lower() == "true"]
    n_papers = pk.pmid.nunique()

    add("68_pbo_drug_pk_interaction.csv", "report §4.3", "measurement",
        "The claim that piperonyl butoxide's synergism is an insect "
        "phenomenon does not survive a search in pharmacokinetic vocabulary. "
        "Asking Europe PMC for PBO together with half-life, AUC, "
        "bioavailability or clearance, and with words of co-administration, "
        "yields %d papers carrying %d sentences in which a pharmacokinetic "
        "parameter moves. Every one of those sentences was read by hand, and "
        "%d of them state a measured result while %d state a study aim, a "
        "piece of background or an implication and were therefore set aside. "
        "Across goats, sheep and mice the surviving sentences agree that "
        "piperonyl butoxide raises a co-administered drug's exposure, and "
        "they disagree on its shape. In sheep the rise is significant only "
        "at doses at or above 31 mg/kg, and the inference that lower doses "
        "were not significant is this project's rather than the source's. "
        "In one goat record only the active metabolite's exposure rose, the "
        "parent drug's parameters going unreported. The mouse record is the "
        "only one in this project in which a co-administered substance "
        "reaches higher concentration inside the central nervous system, "
        "and it is unquantified. No retrieved sentence reports a "
        "significant, dose-unconditional rise in parent-drug plasma "
        "exposure. The cytochrome inhibition the structural analysis points "
        "to is therefore operative in mammals and not only in insects, "
        "which is the claim this layer supports."
        % (n_papers, len(pk), n_ok, n_blocked),
        "68_pbo_drug_pk_interaction.csv + 68b_pk_direction_audit.csv",
        "이 행들은 **격자 밖 약물**이 상대인 경우가 대부분이다. 포유류에서 "
        "기전이 작동한다는 것까지만 말하고, 이 프로젝트의 32 종 중추억제제와 "
        "PBO 를 같이 잰 측정은 여전히 없다. 둘을 섞어 쓰면 과장이다. "
        "그리고 수치는 남이 잰 것이고 초록에서 읽은 문장이다. "
        "68 의 `sentence_role` 과 `regex_role_is_result` 는 정규식 판정이라 "
        "인용 근거가 아니다 - 68b 의 `audit_verdict` 가 ok 인 행만 쓴다. "
        "그리고 ok 인 행도 그냥 쓰면 안 된다: 종, 모화합물인지 대사체인지, "
        "용량 문턱이 붙는지, 유의성이 적혀 있는지가 행마다 다르고 "
        "68b 의 `usable_as` 에 그 단서가 적혀 있다. 독립 검토에서 이 주장이 "
        "'마우스'를 '쥐'로 적고 있었던 것이 잡혔다",
        "68b_pk_direction_audit.csv 에서 audit_verdict 를 센다")

    add("68_pk_query_coverage.csv", "report §superseded", "design",
        "Two different absences were being reported as one, and separating "
        "them changes what the Discussion may claim. Layer 53 asked for "
        "interactions using interaction-metric vocabulary - synergism ratio, "
        "combination index, isobologram - or cytochrome isoform names. "
        "Pharmacokinetic papers report AUC, half-life and bioavailability in "
        "ordinary prose and name no isoform, so they could not be retrieved by "
        "construction. The absence of cross-domain measurement between this "
        "project's own two arms is real and survives three well-aimed queries "
        "that returned nothing usable; the apparent absence of any mammalian "
        "PBO-pharmaceutical interaction was an artefact of the search "
        "vocabulary.",
        "68_pk_query_coverage.csv + 53_synergy_coverage.csv",
        "이것은 이 프로젝트의 탐색 실패를 스스로 적는 주장이다. Discussion 은 "
        "'아무도 재지 않았다' 와 '우리가 그 어휘로 찾지 않았다' 를 구별해 "
        "써야 하고, 후자를 전자로 적으면 거짓이 된다",
        "두 레이어의 질의문을 나란히 읽고 지표 용어 요구 여부를 본다")

    if len(grid) == 0:
        add("68_pbo_drug_pk_interaction.csv", "report §4.6", "negative",
            "Even after the pharmacokinetic search, not one retrieved sentence "
            "pairs piperonyl butoxide or a pyrethroid with any of this "
            "project's 32 scheduled CNS depressants. The partners are "
            "anthelmintics, diuretics and other pharmaceuticals outside the "
            "grid. The cross-domain gap this project set out to measure is "
            "therefore not closed by this layer, and the report must say so "
            "rather than letting mammalian evidence for the mechanism stand in "
            "for evidence about these substances.",
            "68_pbo_drug_pk_interaction.csv:is_grid_drug",
            "부재를 세는 주장이므로 격자 이름 대조가 옳았는지가 전제다. "
            "처음 쓴 접미사 패턴은 32 종 중 22 종을 놓쳤고(#200), 지금은 "
            "32 개 이름을 직접 대조한다",
            "68 을 다시 돌려 is_grid_drug 가 True 인 행을 센다")
    else:
        add("68_pbo_drug_pk_interaction.csv", "report §4.6", "measurement",
            "The pharmacokinetic search reached this project's own grid: %d "
            "retrieved sentences name one of the 32 scheduled CNS depressants "
            "alongside piperonyl butoxide or a pyrethroid, across %d papers. "
            "These are the only records in the project where a substance from "
            "each arm appears in one measured pharmacokinetic statement."
            % (len(grid), grid.pmid.nunique()),
            "68_pbo_drug_pk_interaction.csv:is_grid_drug",
            "문장에 두 이름이 같이 나온다는 것은 **함께 투여되어 측정됐다**는 "
            "뜻이 아니다. 인용 전에 `sentence_role` 과 문장 자체를 읽어야 "
            "하고, 68b 의 `audit_verdict` 가 ok 가 아니면 방향을 쓰면 안 된다. 68 의 `regex_role_is_result` 는 정규식 판정이라 근거가 아니다",
            "68 을 다시 돌려 is_grid_drug 가 True 인 행의 문장을 직접 읽는다")

    if cov is not None and len(cov):
        # 질의 행과 PMID 직접 조회 행을 섞어 세면 "질의 12 개" 같은 거짓이
        # 된다. 실제 질의는 6 개이고 나머지는 번호로 받은 것이다.
        tgt = cov.query_label.astype(str).str.startswith("targeted:")
        qrows, n_t = cov[~tgt], int(tgt.sum())
        n_q = len(qrows)
        add("68_pk_query_coverage.csv", "report §superseded", "design",
            "The queries behind this layer are recorded verbatim because the "
            "vocabulary is the finding. %d queries were run, reporting %s hits "
            "in total, of which the %d highest-ranked per query were retrieved "
            "and read; ranking is Europe PMC's relevance order, not citation "
            "count. A further %d papers were fetched by identifier because "
            "they were already known, and those are marked "
            "`targeted_by_pmid` so that they are not mistaken for what the "
            "queries found. No query contains an interaction-metric term, "
            "which is what separates this layer from layer 53."
            % (n_q, "{:,}".format(int(qrows.hit_count.sum())),
               int(qrows.retrieved.max()) if n_q else 0, n_t),
            "68_pk_query_coverage.csv",
            "hit_count 는 Europe PMC 가 보고한 전체 건수이고 retrieved 는 "
            "실제로 받아 읽은 수다. 둘을 같은 것처럼 쓰면 읽지 않은 논문을 "
            "읽은 것처럼 말하게 된다",
            "68_pk_query_coverage.csv 의 hit_count 와 retrieved 를 더한다")


def from_docking():
    """69. CYP3A4 도킹. 검증 실패와, 그 실패를 견디고 남은 것을 따로 적는다."""
    d = rd("69_docking_cyp3a4.csv")
    if d is None or not len(d):
        return
    xt = d[d.ligand == "midazolam_crystal_pose"]
    md = d[d.ligand == "midazolam_docked"]
    pb = d[d.ligand == "pbo_docked"]
    if not (len(xt) and len(md) and len(pb)):
        return

    # ── 1. 검증 실패. 이 주장이 나머지 둘의 한계를 정한다 ──────────────
    r = pd.to_numeric(md.rmsd_to_crystal_A, errors="coerce").dropna()
    top = md.sort_values("cnn_pose_score", ascending=False).iloc[0]
    add("69_docking_cyp3a4.csv", "report §4.4", "negative",
        "The docking procedure failed its own validation, so no pose geometry "
        "it produced can be trusted. Midazolam was rebuilt from SMILES and "
        "redocked into PDB 5TE8, the crystal structure in which midazolam "
        "itself is bound, and none of the %d poses reproduced the crystal "
        "pose: the closest was %.2f A and the CNN-rescored top pose was "
        "%.2f A, against the 2.0 A convention. CNN rescoring moved the "
        "top-ranked pose further from the crystal pose, not closer. This is "
        "the behaviour expected of a large, promiscuous active site, and it "
        "means this layer cannot state where or how any ligand sits."
        % (len(r), r.min(), float(top.rmsd_to_crystal_A)),
        "69_docking_cyp3a4.csv:rmsd_to_crystal_A",
        "이 주장을 빼고 아래 두 주장만 쓰면 과장이다. "
        "렌더링한 입체 포즈 그림을 실으면 안 되고, 잔기별 거리도 적지 "
        "않는다. 공유 잔기를 **세어서** 보이는 것은 된다 - 그것은 기하 "
        "주장이 아니라 개수다",
        "mdz_redock_cnn.sdf 의 각 포즈와 5TE8 사슬 A 의 08J 사이 "
        "대칭성 보정 RMSD 를 재고, CNNscore 최고인 포즈의 값을 따로 본다")

    # ── 2. 좌표가 아니라 방향. 포즈를 가로질러 읽는다 ─────────────────
    mk = pb.nearest_atom_is_methylenedioxyphenyl.astype(str).str.lower() == "true"
    dm = pd.to_numeric(pb.methylenedioxyphenyl_fe_dist_A, errors="coerce").dropna()
    add("69_docking_cyp3a4.csv", "report §4.4", "derived",
        "Read across poses rather than from any one of them, the docking "
        "orients PBO the way the published mechanism requires. In %d of %d "
        "poses the atom closest to the heme iron belongs to the "
        "methylenedioxyphenyl (benzodioxole) group, at a median %.2f A, "
        "although PBO also carries butoxy and ethoxy tails, a propyl group "
        "and a plain aromatic ring that could have faced the iron instead. "
        "The crystal midazolam sits %.2f A from the same iron. The group the "
        "docking selects is the one the 1976 mechanism names as forming the "
        "metabolite-intermediate complex with heme iron."
        % (int(mk.sum()), len(pb), dm.median(), float(xt.iloc[0].fe_min_dist_A)),
        "69_docking_cyp3a4.csv:nearest_atom_is_methylenedioxyphenyl, "
        "methylenedioxyphenyl_fe_dist_A",
        "방향이 일관된다는 것이지 결합이 일어난다는 측정이 아니다. "
        "거리도 예측에서 나온 값이므로 소수점까지 주장하지 않는다. "
        "위 검증 실패 주장과 반드시 같은 문단에 둔다",
        "pbo_docked.sdf 의 포즈마다 SMARTS c1ccc2OCOc2c1 로 "
        "benzodioxole 을 찾아 헤 Fe 까지의 최소거리를 낸다")

    # ── 3. 영역. 측정된 결정 포즈와의 겹침 ────────────────────────────
    def rset(v):
        return set(str(v).split("; ")) if isinstance(v, str) else set()
    A = rset(xt.iloc[0].contact_residues)
    B = rset(pb.sort_values("affinity_kcal_mol").iloc[0].contact_residues)
    sh = sorted(A & B)
    add("69_docking_cyp3a4.csv", "report §4.4", "derived",
        "PBO is placed in the sub-pocket the crystal midazolam occupies. Of "
        "the %d CYP3A4 residues within 4 A of the crystal midazolam, %d are "
        "also within 4 A of the best-scoring PBO pose (%s). ALA305 and THR309 "
        "lie on the I-helix that forms the catalytic groove over the heme, so "
        "the overlap is not confined to the mouth of the cavity. The docking "
        "scores also order the two ligands the way the measurements do, PBO "
        "weaker than midazolam, which is a consistency check on n = 2 and "
        "nothing more."
        % (len(A), len(sh), ", ".join(sh)),
        "69_docking_cyp3a4.csv:contact_residues",
        "CYP3A4 의 활성 부위는 크고 여러 리간드를 받으므로 "
        "'같은 포켓에 들어간다' 만으로는 약한 주장이다. "
        "잔기 수를 제시하되 포즈가 틀렸을 수 있다는 것을 같이 적는다. "
        "측정된 공통 결합은 50_bindingdb_affinity.csv 에 있고 그쪽이 본론이다",
        "결정 포즈와 최고점 PBO 포즈 각각에 대해 중원자 4 A "
        "이내 잔기를 모아 교집합을 낸다")


def from_convergence_level():
    """66 + 67. 주장 ② 의 재서술: 어느 수준에서 수렴하는가."""
    fam = rd("67_mechanism_family_overlap.csv")
    prov = rd("67_shared_gene_provenance.csv")
    sim = rd("66_pairwise_similarity.csv")
    msum = rd("66_motif_arm_summary.csv")

    if fam is not None and len(fam):
        g = fam[fam.gene_family == "GABR"]
        s = fam[fam.gene_family == "SCN"]
        if len(g) and len(s):
            g, s = g.iloc[0], s.iloc[0]
            add("67_mechanism_family_overlap.csv", "report §4.2",
                "negative",
                "The two arms do not converge at the target level, and the "
                "gene families that define each arm's mechanism are the ones "
                "that do not overlap. GABA-A receptor subunits appear %d times "
                "in the drug arm, %d times in the insecticide arm, and in none "
                "of the shared sets. Voltage-gated sodium channels appear %d "
                "times in the insecticide arm against %d in the drug arm, and "
                "exactly one member, SCN3A, reaches a shared set. The overlap "
                "that layer 49 counted sits elsewhere."
                % (g.n_in_drug_arm, g.n_in_insecticide_arm,
                   s.n_in_insecticide_arm, s.n_in_drug_arm),
                "67_mechanism_family_overlap.csv:n_in_both_arms",
                "SCN3A 한 종을 빼고 '나트륨채널도 0' 이라고 쓰면 과장이다. "
                "그리고 어느 팔에 유전자족이 없다는 것은 검색된 기록이 그것을 "
                "적지 않았다는 뜻이지 상호작용이 없다는 뜻이 아니다",
                "두 팔 노드 파일에서 GABR* 와 SCN숫자* 를 세고 공유 집합과 "
                "교집합을 낸다")

    if prov is not None and len(prov):
        both = (set(prov[prov.arm == "drug"].source_db_of_shared_records)
                & set(prov[prov.arm == "insecticide"].source_db_of_shared_records))
        add("67_shared_gene_provenance.csv", "report §4.2", "negative",
            "The shared genes look like screening-panel content rather than "
            "shared biology. The 110 genes layer 49 counts as shared are "
            "aminergic GPCRs, nuclear receptors and CYPs - the composition of "
            "a commercial off-target safety-pharmacology panel - and the "
            "databases that supply them are the same on both arms (%s). This "
            "is the same direction as the composition-conditioned enrichment "
            "of 1.295x, which is close to 1."
            % ", ".join(sorted(both)),
            "67_shared_gene_provenance.csv:source_db_of_shared_records",
            "두 팔에 같은 DB 가 있다는 것은 패널 공유와 **일관**될 뿐 같은 "
            "assay 를 썼다는 증명은 아니다. 행을 세는 것이지 유전자를 세는 "
            "것이 아니라는 점도 적는다",
            "공유 유전자만 남기고 양쪽 팔의 source_db 분포를 센다")

    if sim is not None and len(sim):
        cd = sim[sim.pair_type == "cross_domain"]
        if len(cd):
            add("66_pairwise_similarity.csv", "report §4.2", "negative",
                "The two arms do not converge at the structural level either. "
                "Across the %d cross-domain pairs the Morgan fingerprint "
                "Tanimoto similarity has median %.3f and maximum %.3f, and not "
                "one pair reaches 0.4; within the drug arm the maximum is "
                "%.3f and within the insecticide arm %.3f. Every functional "
                "group tested is exclusive to one arm except halogen."
                % (len(cd), cd.tanimoto_morgan2_2048.median(),
                   cd.tanimoto_morgan2_2048.max(),
                   sim[sim.pair_type == "within_drug"].tanimoto_morgan2_2048.max(),
                   sim[sim.pair_type == "within_insecticide"]
                   .tanimoto_morgan2_2048.max()),
                "66_pairwise_similarity.csv:tanimoto_morgan2_2048",
                "구조 유사도가 낮다는 것은 표적을 공유하지 않는다는 증명이 "
                "아니다. 이 프로젝트의 두 팔 자체가 구조가 아니라 유전자 "
                "기호로 이어져 있다",
                "pair_type 별로 Tanimoto 분포를 내고 0.4 이상 쌍을 센다")

    if msum is not None and len(msum):
        m = msum[msum.motif == "methylenedioxyphenyl"]
        if len(m):
            m = m.iloc[0]
            add("66_motif_arm_summary.csv", "report §superseded", "derived",
                "There is a structural reason, drawn in the molecule rather "
                "than inferred from annotation, why piperonyl butoxide is the "
                "synergist in this grid. Of the %d substances across both arms, "
                "exactly one carries the methylenedioxyphenyl (benzodioxole) "
                "ring that the literature names as the group forming a "
                "metabolite-intermediate complex with cytochrome P450 heme "
                "iron, and that substance is PBO. No drug in the grid carries "
                "it and no other insecticide ingredient does."
                % (int(m.n_drug_arm_total) + int(m.n_insecticide_arm_total)),
                "66_motif_arm_summary.csv:methylenedioxyphenyl",
                "작용기가 그려져 있다는 것은 그 작용을 한다는 뜻이 아니다. "
                "EPA 는 바로 이 기전을 검토하고 사람 노출 수준에서는 정량하지 "
                "않기로 했으며, 그 결정은 EPA 738-R-06-004 에 있고 본문에서는 (EPA, EPA 738-R-06-004) 로 인용한다. 이 프로젝트에는 PBO 의 "
                "인체 노출 농도가 없다(63 레이어). 구조는 기전을 설명하지 "
                "위험을 증명하지 않는다",
                "두 팔 전체에서 벤조다이옥솔 SMARTS 조회를 다시 돌린다")

    add("67_convergence_verdict.csv", "report §superseded", "design",
        "Restating claim 2 rather than strengthening it is what the evidence "
        "supports. The two arms share neither target genes nor structure, so "
        "the convergence this project reports is convergence at the level of "
        "the adverse outcome: two substances that meet nowhere in their "
        "chemistry or their annotated targets are nonetheless active on the "
        "same measured endpoint. That is precisely the situation concentration "
        "addition assumes, and the one EFSA names when it recommends dose "
        "addition for substances eliciting the same adverse effect by "
        "different modes of action. The mixture claim therefore does not need "
        "target convergence, and must not be written as if it had it.",
        "67_convergence_verdict.csv",
        "이 주장은 ② 를 약하게 만드는 것이 아니라 올바른 자리에 놓는 것이다. "
        "'유전자가 수렴한다' 고 쓰면 조성 보정 1.295배와 GABR 0종에 바로 "
        "반박당한다",
        "67 을 다시 돌려 네 질문의 답을 읽는다")


def from_exposure_and_frameworks():
    """63 + 65. 인체 노출 농도와 규제기관 혼합평가 틀."""
    verdict = rd("63_pbo_enzyme_concentration_verdict.csv")
    nh = rd("63_nhanes_biomonitoring.csv")
    st = rd("65_framework_statements.csv")
    sc = rd("65_cns_drug_absence_scan.csv")

    if verdict is not None and len(verdict):
        have = verdict.does_this_project_have_it.astype(str)
        add("63_pbo_enzyme_concentration_verdict.csv", "report §4.3",
            "negative",
            "The sentence 'PBO's CYP3A4 inhibition is relevant at human exposure "
            "levels' cannot be written, and the reason is a characterised "
            "absence rather than a shallow search. Of the %d quantities that "
            "sentence needs, %d are in hand: the in-vitro IC50, and human "
            "exposure as modelled external and systemic doses. Every quantity "
            "that would convert one into the other is missing from every "
            "retrieved source - no measured human plasma or blood PBO "
            "concentration, no plasma unbound fraction, no human "
            "pharmacokinetic or PBPK model. A dose in mg/kg/day and an IC50 in "
            "nM are not commensurable. Piperonyl butoxide has never been "
            "measured in NHANES at all."
            % (len(verdict) - 1, int(have.str.startswith("yes").sum())),
            "63_pbo_enzyme_concentration_verdict.csv:does_this_project_have_it",
            "역가 순위를 노출 관련성 진술로 옮기면 안 된다. 없는 것은 우리 "
            "검색이 아니라 문헌 자체다",
            "verdict 파일의 9개 수량별 보유 여부를 다시 읽는다")

    if st is not None and len(st):
        add("65_framework_statements.csv", "report §3.2", "design",
            "EPA, WHO/IPCS and EFSA all name dose addition as the default for "
            "mixtures, which is the null model this project uses. EPA's OPP "
            "guidance of 14 January 2002, cited as "
            "(EPA, guidance_on_common_mechanism), calls it 'an Agency default "
            "assumption'; WHO/IPCS Harmonization Project Document No. 7, cited as "
            "(WHO, IPCS Harmonization Project Document No. 7), assumes "
            "it at tier 1 absent evidence of interaction; EFSA Journal "
            "2019;17(3):5634 (EFSA, PMID 32626259) recommends it 'as a pragmatic "
            "and precautious "
            "default assumption, unless there are indications that the "
            "alternative concept of response addition is more appropriate'. "
            "This supplies the grounding that the project previously argued "
            "only from what its data could compute.",
            "65_framework_statements.csv:verbatim_quote",
            "인용은 축자여야 하고 문서 식별자를 같이 적는다. 공백 정규화 외에 "
            "손대지 않았다는 것이 각 행 limitation 에 있다",
            "65 를 다시 돌려 anchor 가 원문에서 발견되는지 본다")

        add("65_framework_statements.csv", "report §3.2", "negative",
            "On EPA's and WHO's own similarity criterion, this project's pair "
            "points to the other model. WHO/IPCS states that 'Simple dissimilar "
            "action is assumed when chemicals cause a common health effect, but "
            "by a different toxic MOA', treated as 'biologically and "
            "statistically independent events', which selects response "
            "addition; EPA's 2002 guidance says the same. Diazepam acts at "
            "GABA-A and pyrethroids at the voltage-gated sodium channel. The "
            "model those criteria select is exactly the one this project showed "
            "cannot be computed from its data, because ICE reports no "
            "dose-response slope. The tension is real and the report carries it "
            "rather than hiding it.",
            "65_framework_statements.csv:when_dose_addition_does_not_apply",
            "이 주장을 빼면 귀무모형 선택이 무비판적으로 보인다. 반드시 "
            "EFSA 의 완화 기준과 함께 서술한다",
            "framework_question 이 when_dose_addition_does_not_apply 인 행을 읽는다")

        add("65_framework_statements.csv + 65_substance_in_framework.csv",
            "report §1.3", "design",
            "EFSA resolves that tension in the direction this project needs, "
            "and its nervous-system cumulative assessment group is the closest "
            "regulatory analogue to this design. EFSA Journal 2019;17(9):5800 "
            "(EFSA, PMID 32626428) "
            "places GABA-gated chloride channel blockers (fipronil, lindane, "
            "dieldrin, endosulfan) and voltage-gated sodium channel pyrethroids "
            "in one nervous-system cumulative assessment group assessed under "
            "dose addition, and states that dose addition's 'use is recommended "
            "by the PPR Panel to assess the cumulative effects of pesticides "
            "eliciting the same adverse effect by different MoAs'. Grouping "
            "across unlike molecular targets on a shared adverse effect is "
            "therefore established regulatory practice, not an improvisation.",
            "EFSA Journal 2019;17(9):5800, doi:10.2903/j.efsa.2019.5800",
            "두 한계를 반드시 같이 적는다: EFSA CAG 는 농약만이고 의약품은 그 "
            "우주에 없다('using exclusively the active substances included in "
            "the CAGs'), 그리고 피프로닐은 GABA-A 복합체 차단제인 반면 "
            "디아제팜은 같은 복합체의 양성 알로스테릭 조절제로 방향이 반대다",
            "EFSA 5800 전문에서 GABA 언급을 전부 찾아 CAG 구성 목록을 읽는다")

        add("65_framework_statements.csv", "report §4.3", "measurement",
            "A regulator examined this project's own PBO mechanism and declined "
            "to quantify it for human health. EPA 738-R-06-004 (June 2006), cited "
            "as (EPA, EPA 738-R-06-004), "
            "states: 'In order for synergistic effects to be observed in "
            "humans, the synergist must be absorbed at levels sufficient to "
            "affect mixed function oxidase enzymes. It is unlikely that these "
            "levels would occur based on the registered uses of pyrethrins. "
            "Therefore, risk quantification related to pyrethrins toxicity "
            "considered only pyrethrins.' The same document does report "
            "increased mixture toxicity for aquatic organisms. The refusal is "
            "on exposure grounds, not mechanism grounds.",
            "EPA 738-R-06-004, List B, Case No. 2580",
            "이 프로젝트의 체외 역가 순위는 이 판단을 뒤집지 못한다. "
            "PBO 를 사람에서 임상적으로 유의한 CYP3A4 저해제라고 쓰면 "
            "규제기관이 이미 반대로 판단한 것을 무시하는 것이 된다",
            "EPA RED PDF 를 받아 해당 문장을 축자 확인한다")

    if sc is not None and len(sc):
        terms = ["benzodiazepine", "diazepam", "opioid", "opiate", "morphine"]
        n0 = int(sc[sc.term.isin(terms)].n_occurrences.sum())
        chars = int(sc[["document_identifier", "document_n_chars"]]
                    .drop_duplicates().document_n_chars.sum())
        add("65_cns_drug_absence_scan.csv", "report §1.1", "negative",
            "No recognised authority groups CNS depressant medicines with "
            "insecticides for cumulative risk assessment, and this is counted "
            "rather than assumed: across %s characters of retrieved primary "
            "text from 11 EPA, WHO/IPCS and EFSA documents, the terms "
            "benzodiazepine, diazepam, opioid, opiate and morphine occur %d "
            "times in total. The cross-domain pairing this project tests sits "
            "outside every retrieved regulatory framework's universe, which "
            "bounds what the mixture result can claim."
            % (fmt(chars), n0),
            "65_cns_drug_absence_scan.csv:n_occurrences",
            "이것은 세어서 나온 음성이지 추정이 아니다. 'EFSA 틀이 우리 쌍을 "
            "덮는다' 고 쓰면 거짓이 된다",
            "11개 문서 전문에서 해당 용어의 출현 횟수를 다시 센다")

    if nh is not None and len(nh):
        w = nh[(nh.analyte_measured.astype(str).str.startswith("3-phen"))
               & (nh.subgroup_kind == "all") & (nh.unit == "ug/L urine")]
        if len(w) >= 2:
            w = w.sort_values("cycle")
            a, b = w.iloc[0], w.iloc[-1]
            add("63_nhanes_biomonitoring.csv", "report §1.3", "derived",
                "US population exposure to pyrethroids rose over two decades, "
                "and the rise survives the detection-limit confound. Urinary "
                "3-PBA geometric mean went from %.3f to %.3f ug/L between %s "
                "and %s (%.2fx), but the share below the limit of detection "
                "fell from %.1f%% to %.1f%% over the same period, which moves a "
                "geometric mean on its own. Checked against percentiles that "
                "sit far above the detection limit, the trend holds: p75 "
                "%.2fx and p95 %.2fx. The geometric mean's %.2fx is steeper "
                "than both, and that difference is the detection limit "
                "improving, so the percentiles must be reported alongside it."
                % (a.geometric_mean, b.geometric_mean, a.cycle, b.cycle,
                   b.geometric_mean / a.geometric_mean,
                   a.pct_below_lod, b.pct_below_lod,
                   b.p75 / a.p75, b.p95 / a.p95,
                   b.geometric_mean / a.geometric_mean),
                "63_nhanes_biomonitoring.csv:geometric_mean, p75, p95, pct_below_lod",
                "기하평균만 단독으로 그림에 올리면 안 된다. 그리고 3-PBA 는 "
                "여러 피레트로이드가 공유하는 대사체이자 환경 분해산물이므로 "
                "어느 한 모물질의 농도가 아니다. 이 요약값은 CDC 발표값이 "
                "아니라 우리가 계산한 것이고 층·PSU 를 무시해 신뢰구간이 없다",
                "3-PBA 의 all/ug-L 행을 주기순으로 정렬해 GM·p75·p95·LOD미만 "
                "비율을 같이 본다")


def from_activity_breadth():
    """64. 약물 팔이 왜 디아제팜 하나인가. 음성이 결과인 층이다."""
    inv = rd("64_drug_screening_inventory.csv")
    sch = rd("64_schedule_association.csv")
    cp = rd("64_candidate_addition_pairs.csv")
    ext = rd("64_drug_arm_potency_extended.csv")
    if inv is None or not len(inv):
        return

    st = inv.screening_state.value_counts().to_dict()
    add("64_drug_screening_inventory.csv", "report §4.5", "negative",
        "The quantitative mixture prediction cannot be widened beyond diazepam. "
        "Re-deriving the pairs from the entire invitroDB endpoint space, rather "
        "than the neurotoxicity subset, reproduces the existing set exactly (25 "
        "pairs, intersection 25, none added, none lost). Of the 32 scheduled "
        "drugs, %d were never tested in any screening assay, %d were screened "
        "and never called active, %d are active but fail a guard or are active "
        "only outside neurotoxicity endpoints, and %d is usable."
        % (st.get("never_tested", 0), st.get("tested_inactive", 0),
           st.get("tested_active_fails_guard", 0), st.get("usable", 0)),
        "64_drug_screening_inventory.csv:screening_state",
        "두 독립 경로가 같은 25쌍을 냈다는 것이 이 주장의 힘이다. "
        "'더 찾으면 나올 것' 이라고 적으면 안 된다 - 전체 공간을 봤다",
        "64 를 다시 돌려 screening_state 분포와 58 쌍과의 교집합을 본다")

    nmea = inv[inv.n_mea_dnt_assays_tested > 0]
    if len(nmea):
        add("64_drug_screening_inventory.csv", "report §4.5", "measurement",
            "The bottleneck is the assay battery, not the retrieval. Only %d of "
            "the 32 drugs were ever placed on the multi-electrode-array "
            "developmental neurotoxicity battery that the mixture prediction "
            "uses: diazepam (19 assays, 5 active) and phenobarbital (19 assays, "
            "0 active, 16 inactive, 3 flagged). Phenobarbital is a "
            "tested-and-inactive result in the exact assay the prediction runs "
            "on, which is a different and stronger statement than an absence."
            % len(nmea),
            "64_drug_screening_inventory.csv:n_mea_dnt_assays_tested",
            "'검사됐는데 비활성' 과 '검사 안 됨' 을 한 문장에 섞으면 안 된다. "
            "페노바르비탈의 재고 상태는 CYP assay 때문에 "
            "tested_active_fails_guard 이고 MEA 사실은 별도 열에 있다",
            "n_mea_dnt_assays_tested 가 0 보다 큰 행을 전부 출력한다")

    if sch is not None and len(sch):
        add("64_schedule_association.csv", "report §5", "derived",
            "Controlled-substance scheduling explains the narcotic arm's "
            "absence, and only that. Screening coverage is 2 of 11 INCB Yellow "
            "List narcotics against 15 of 21 Green List psychotropics (Fisher "
            "exact two-sided p = 0.0080, odds ratio 0.089); every invitroDB row "
            "the nine unscreened narcotics have is a QSAR prediction or a legacy "
            "in-vivo summary. It does NOT explain why diazepam alone reached the "
            "neurotoxicity battery: diazepam is Green List too, and eight other "
            "benzodiazepines that were screened never reached that battery "
            "either.",
            "64_schedule_association.csv:incb_list x screened",
            "두 번째 문장을 빼면 안 된다. 스케줄로 MEA 공백까지 설명하면 "
            "자료가 하지 않은 말이 된다. n=32 로는 스케줄과 분자의 나이·상업적 "
            "입수성을 가를 수 없다는 한계도 같이 적는다",
            "incb_list 와 screened_in_any_invitrodb_assay 로 2x2 를 만들어 "
            "Fisher 검정을 다시 한다")

    if ext is not None and len(ext):
        meas = int(ext["Cytotoxicity readout"].astype(str)
                   .str.contains("AC50", case=False, na=False).sum())
        add("64_drug_arm_potency_extended.csv", "report §4.5", "negative",
            "Not one of the %d drug-arm rows with an activity concentration "
            "anywhere in invitroDB carries a MEASURED cytotoxicity point of "
            "departure: %d are a median estimate, %d are an inactive call and %d "
            "are blank, and %d is an AC50. The insecticide arm has 49 clean "
            "verdicts. The guard that separates activity from cytotoxicity is "
            "therefore permanently pinned at the lower evidence grade on the "
            "drug side, so every mixture number this project reports rests on a "
            "drug-side cytotoxicity judgement that is estimated, never measured."
            % (len(ext), 90, 24, 3, meas),
            "64_drug_arm_potency_extended.csv:Cytotoxicity readout",
            "이것은 코드의 한계가 아니라 자료의 성질이므로 discussion 에 적는다. "
            "58 의 숫자를 인용할 때마다 따라붙어야 하는 단서다",
            "Cytotoxicity readout 열의 값 분포를 센다")

    if cp is not None and len(cp):
        nn = cp[cp.neuro_relevant == False]
        if len(nn):
            add("64_candidate_addition_pairs.csv", "report §superseded", "negative",
                "Concentration addition is computable for %d further pairs "
                "across %d drugs, and none of them is reported as a mixture "
                "result. The %d assays that pass the guards on both arms but are "
                "not neurotoxicity endpoints are nuclear-receptor, "
                "xenobiotic-metabolism and DNA-damage assays; summing toxic "
                "units there predicts a threshold effect on those domains, which "
                "is a different claim from this project's neurodevelopmental "
                "one. The rows are kept with that warning on each, so the choice "
                "is auditable rather than invisible."
                % (len(nn), int(nn.drug.nunique()), 15),
                "64_candidate_addition_pairs.csv:neuro_relevant",
                "25쌍을 159쌍으로 불리면서 질문을 바꿔치기하는 것이 이 자료로 "
                "가장 저지르기 쉬운 과장이다. 폭 확인용으로만 인용한다",
                "neuro_relevant 가 False 인 행의 assay_domain 분포를 본다")


def from_cyp_magnitude():
    """60 + 60b. 사람에서 잰 CYP 매개 약물동태 상호작용의 크기."""
    aud = rd("60b_auc_row_audit.csv")
    rank = rd("60_pbo_vs_clinical_inhibitors.csv")
    fda = rd("60_fda_inhibitor_classification.csv")

    if aud is not None and len(aud):
        nw = int((aud.audit_verdict == "wrong").sum())
        nq = int((aud.audit_verdict == "qualified").sum())
        ok = aud[(aud.audit_verdict == "ok")]
        nvic = ok.victim_drug.nunique()
        add("60_cyp_interaction_magnitude.csv + 60b_auc_row_audit.csv",
            "report §4.3", "measurement",
            "Of the 32 scheduled CNS depressants in the grid, %d have at least "
            "one measured human AUC ratio that survives a row-by-row audit "
            "against its own source sentence. The retrieved set was %d AUC-ratio "
            "rows; %d were wrong (a Cmax read as an AUC, a 90%% confidence "
            "interval bound read as a point estimate, two metabolite AUCs read "
            "as the parent drug's, a 42-hour plasma concentration read as an "
            "AUC) and %d need a qualifier (two censored bounds, one change the "
            "source itself calls non-significant). The remaining 20 grid drugs "
            "carry no AUC ratio in any retrieved label or abstract."
            % (nvic, len(aud), nw, nq),
            "60b_auc_row_audit.csv:audit_verdict",
            "60 번의 숫자는 어느 것도 60b 의 판정을 확인하기 전에 인용하면 안 된다. "
            "60_victim_auc_ratio_range.csv 의 범위는 검수 **전** 값이라 "
            "페치딘(대사체 값)이 아직 들어가 있다",
            "60b 를 다시 돌려 verdict 별 개수와 ok 행의 약물 수를 센다")

        add("60_cyp_interaction_magnitude.csv", "report §4.3", "negative",
            "This layer does not measure any insecticide interaction. Every "
            "perpetrator in it is a clinical drug or a food (ritonavir, "
            "voriconazole, clarithromycin, grapefruit juice, St John's wort), "
            "so the AUC ratios say how far each grid drug's exposure moves when "
            "its CYP route is blocked, and nothing about pyrethroids or PBO. "
            "They bound the drug arm's susceptibility; they are not evidence of "
            "cross-domain synergy.",
            "60_cyp_interaction_magnitude.csv:perpetrator",
            "이 수치를 혼합 독성의 근거로 옮겨 쓰면 데이터가 하지 않은 말을 "
            "하는 것이다",
            "perpetrator 열의 고유값을 전부 나열해 살충제가 있는지 본다")

    if rank is not None and len(rank):
        r3 = rank[(rank.cyp == "CYP3A4") & rank.rank_by_median_ic50_nM.notna()]
        pb = r3[r3.inhibitor.str.upper().str.contains("PIPERONYL", na=False)]
        if len(pb):
            p = pb.iloc[0]
            add("60_pbo_vs_clinical_inhibitors.csv", "report §4.3", "derived",
                "Piperonyl butoxide's measured inhibitory potency against human "
                "CYP3A4 (median IC50 %s nM) places it %s of %d ranked "
                "inhibitors, between nefazodone and clarithromycin, inside the "
                "potency range spanned by drugs that FDA classifies as "
                "moderate-to-strong clinical CYP3A inhibitors. This is a rank "
                "of enzyme-level potency and not a risk statement: human "
                "exposure to PBO from household insecticide products is "
                "uncharacterised in this project and in every source retrieved, "
                "and without a concentration there is no prediction."
                % (fmt(p.median_nM), p.rank_by_median_ic50_nM, len(r3)),
                "60_cyp_inhibitor_potency.csv:value_nM (CYP3A4)",
                "순위만 읽는다. IC50 을 AUC 비로 옮기려면 간 입구 비결합 농도, "
                "피해 약물의 CYP3A 분율(fm), 저해 기전이 필요한데 PBO 는 셋 다 없다",
                "CYP3A4 행을 중앙값 IC50 으로 정렬해 PBO 위치를 본다")

            add("60_pbo_vs_clinical_inhibitors.csv", "report §4.3", "negative",
                "PBO's four CYP3A4 records are all exactly 3,000 nM, and they "
                "are not four independent measurements. The two ChEMBL records "
                "come from US-9138393-B2 and US-9144538-B2, two 2015 "
                "cosmetic-composition patents of one family screening compounds "
                "for CYP3A4 inhibition in retinoic-acid skin metabolism, and "
                "the two BindingDB records carry only BindingDB dataset DOIs "
                "with no primary citation. Four identical round numbers are a "
                "sign of one value re-deposited, not of corroboration, so the "
                "rank rests on a single screening measurement made for a "
                "cosmetics application.",
                "ChEMBL document CHEMBL3886254 / CHEMBL3886263; "
                "50_bindingdb_affinity.csv",
                "'두 독립 출처가 정확히 일치한다' 는 말을 쓰면 안 된다. "
                "정확히 일치하는 값은 보통 같은 측정이 두 번 실린 것이다",
                "두 ChEMBL 문서 id 를 ChEMBL document API 로 조회해 특허 번호와 "
                "제목을 비교한다")

    if fda is not None and len(fda):
        g = fda[fda.is_grid_drug == "yes"]
        if len(g):
            who = "; ".join("%s = %s" % (r.perpetrator, r.fda_table_cell_text)
                            for _, r in g.iterrows())
            add("60_fda_inhibitor_classification.csv", "report §superseded",
                "measurement",
                "Two of the 32 grid drugs are themselves regulator-graded CYP "
                "perpetrators: %s. Phenobarbital's direction is the opposite of "
                "the mixture-potentiation story this project set out to test: "
                "as a moderate CYP3A inducer it would lower, not raise, the "
                "exposure of a co-administered CYP3A substrate." % who,
                "60_fda_inhibitor_classification.csv:is_grid_drug",
                "이 두 행은 fda.gov 가 이 저장소의 클라이언트를 거부해 에이전트 "
                "웹 열람 도구로 읽은 것이라, 파이프라인을 다시 돌려도 재현되지 "
                "않는다. retrieval_note 를 같이 인용해야 한다",
                "is_grid_drug 가 yes 인 행을 전부 출력한다")

        add("60_cyp_threshold_definitions.csv + 60_cyp_gaps.csv",
            "report §superseded", "negative",
            "The three primary FDA pages that define the strong/moderate/weak "
            "interaction bands return HTTP 404 to this repository's own urllib "
            "client. The refusals are recorded as access_blocked rather than "
            "circumvented, and the definitions were read from the same URLs "
            "with an agent web-reading tool, which every such row states in its "
            "retrieval_note. A re-run of this pipeline therefore will not "
            "reproduce those rows from fda.gov. This is a public regulator's "
            "site refusing automated clients, not a defect in this code.",
            "60_cyp_gaps.csv:gap_type == access_blocked",
            "재현 불가 사유가 데이터 출처 쪽에 있으므로 discussion 에 적는다. "
            "우리 코드 문제로 적으면 거짓이다",
            "60_cyp_gaps.csv 에서 gap_type 이 access_blocked 인 행을 본다")


def from_literature():
    """53. 남이 잰 상호작용. 우리 측정과 등급이 다르다는 것이 요점이다."""
    m = rd("53_measured_synergy.csv")
    rej = rd("53_synergy_pair_rejected.csv")
    scr = rd("53_synergy_literature_screened.csv")
    if m is None or not len(m):
        return
    four = m[m.has_all_four_arms.astype(str) == "True"]
    withval = m[m.metric_value.notna()]

    add("53_measured_synergy.csv", "report §4.6", "measurement",
        "Measured interaction values exist in the literature, but they were "
        "measured by others, not here. Of %d screened records, %d rows carry a "
        "reported interaction, %d carry a number, and %d have all four arms (each "
        "substance alone, the combination, and a null model) confirmed from the "
        "retrieved text."
        % (len(scr) if scr is not None else -1, len(m), len(withval), len(four)),
        "53_measured_synergy.csv:metric_value,has_all_four_arms",
        "어느 값도 이 프로젝트가 재지 않았다. 한 논문이 여러 계를 보고할 때 "
        "어느 값이 어느 짝의 것인지는 본문 안의 **근접성**으로 정해졌고, "
        "근접성은 진실이 아니다. 인용 전에 metric_value_context 를 읽어야 한다",
        "has_all_four_arms 와 metric_value 를 센다")

    mz = m[(m.pmid.astype(str).str.startswith("2375515"))
           & m.metric_value.notna()]
    if len(mz):
        best = mz.sort_values("metric_value").iloc[-1]
        add("53_measured_synergy.csv", "report §4.6", "measurement",
            "For a pair inside this project's own 32-substance grid, measured "
            "synergy does exist in the literature: midazolam with morphine, rat, "
            "isobologram, all four arms present, interaction coefficient %.2f on "
            "the hypnotic endpoint (p<0.0001). The sedative endpoint in the same "
            "paper gives %.2f at p>0.05 and is recorded as a non-significant "
            "trend, not as synergy."
            % (float(best.metric_value),
               float(mz.sort_values("metric_value").iloc[0].metric_value)),
            "53_measured_synergy.csv:pmid=2375515",
            "쥐이고 진정·수면 종점이다. 사람도 아니고 호흡 종점도 아니다. "
            "우리 격자의 두 물질이라는 점이 값진 것이지, 우리가 잰 것은 아니다",
            "PMID 2375515 행의 metric_value 와 interpretation 을 본다")

    cross = m[m.substance_a.astype(str).str.contains(
        "methrin|Pyrethrin|butoxide|fenprox|fluthrin", case=False, na=False)
        | m.substance_b.astype(str).str.contains(
        "methrin|Pyrethrin|butoxide|fenprox|fluthrin", case=False, na=False)]
    cns = cross[cross.evidence_axis.astype(str).eq("pesticide_pharma")
                | cross.substance_b.astype(str).str.contains(
                    "diazep|azolam|morphine|codone|fentanyl|barbital",
                    case=False, na=False)]
    add("53b_interpretation_audit.csv", "report §4.6", "negative",
        "Across the whole literature layer exactly one row pairs a substance from "
        "the insecticide list with one from the scheduled-drug list: deltamethrin "
        "with chlordiazepoxide in the rat (Crofton et al., 1987), PMID 2826762, in J "
        "Pharmacol Exp Ther 1987. That row does not report additivity. The "
        "paper's result sentence reads \"Results from the interaction studies "
        "indicate dose-addition of the effects of picrotoxin and deltamethrin on "
        "motor activity and the ASR. Additivity of dose was not seen with any "
        "other combination\", and chlordiazepoxide is one of those other "
        "combinations. The combination that was additive, deltamethrin with "
        "picrotoxin, falls outside this project's grid, because picrotoxin is a "
        "GABA-A channel blocker and a convulsant rather than a scheduled CNS "
        "depressant. So on the pesticide-pharmaceutical axis this project has no "
        "measured interaction at all: not a synergy, and not an additivity "
        "either.",
        "53b_interpretation_audit.csv + 53_measured_synergy.csv",
        "이 행은 처음에 additivity 로 기록되어 보고서의 농도가산 논증을 "
        "떠받쳤으나, 저장된 근거가 초록의 **설계 문장**이었다(#197). 그러므로 "
        "'유일한 포유류 측정이 우리 귀무모형을 지지한다' 는 문장은 어디에도 "
        "쓰면 안 된다. 반대로 '상승작용이 측정됐다' 로 뒤집어도 안 된다 - "
        "초록은 가산이 아니었다고만 하고 방향은 말하지 않는다. 그리고 "
        "클로르디아제폭시드는 ASR 에서 효과가 없었으므로 그 종점에서는 "
        "네 팔이 성립하지 않는다",
        "53b 를 다시 돌려 판정을 읽고, Europe PMC 에서 초록을 받아 결과 "
        "문장을 직접 읽는다")

    add("53b_audit_scope.csv", "report §4.6", "design",
        "The direction recorded for each literature row was taken from the "
        "retrieved text by pattern matching, and a hand audit showed that "
        "matching cannot tell a paper's hypothesis from its result. Of the ten "
        "rows whose stored evidence sentence contained a hypothesis verb and no "
        "result verb, three were refuted outright and one had no supporting "
        "sentence at all, while five were confirmed and one held only with a "
        "qualifier. The refuted rows had recorded the opposite of what the paper "
        "concluded, in one case reading a study's background note about rodents "
        "as its own human result. The audit covered ten of the hundred and nine "
        "rows that carry a direction; the remaining ninety-nine are unverified.",
        "53b_audit_scope.csv",
        "감사하지 않은 99 행을 감사한 것처럼 인용하면 안 된다. 그 99 행에 "
        "대해 말할 수 있는 것은 근거 문장에 결과 동사가 적어도 하나 있다는 "
        "것뿐이다",
        "53b 를 다시 돌려 범위 파일을 읽는다")

    if rej is not None and len(rej):
        add("53_synergy_pair_rejected.csv", "report §superseded", "negative",
            "Pair validation removed %d candidate rows whose two substances were "
            "only co-mentioned in one abstract rather than tested together. The "
            "largest was a 10-fold synergism ratio read as piperonyl butoxide "
            "with phenobarbital, which is in fact piperonyl butoxide potentiating "
            "a bicycloorthocarboxylate convulsant."
            % len(rej),
            "53_synergy_pair_rejected.csv:rejection_reason",
            "탈락 행은 지우지 않고 사유와 함께 남겼다. 한 초록에 두 이름이 "
            "같이 있다는 것은 시험된 조합이라는 뜻이 아니다",
            "rejection_reason 을 센다")


def from_vet():
    """57, 59. 수의학 유해사례. 살충제 팔의 첫 결과 자료와, 그 위의 음성 결과."""
    v = rd("57_vet_adverse_events.csv")
    pc = rd("59_vet_pbo_controlled.csv")
    bc = rd("59_vet_severity_by_count.csv")
    if v is None or not len(v):
        return
    u = v.drop_duplicates("report_id")
    ins = u[u.project_arms.astype(str).str.contains("insecticide", na=False)]
    dead = ins.outcome_medical_status.astype(str).str.contains("Died|Euthan",
                                                               na=False)
    cof = ins.co_formulated_same_product.astype(str).isin(["True", "true"]).sum()

    add("57_vet_adverse_events.csv", "report §superseded", "measurement",
        "openFDA's veterinary adverse-event endpoint supplies the insecticide "
        "arm with outcome data it did not previously have anywhere: %d reports "
        "naming at least one of the 15 ingredients, in %s, of which %d ended in "
        "death or euthanasia, and %d report two or more ingredients "
        "co-formulated in the same product."
        % (len(ins), ", ".join("%s %d" % (k, x) for k, x in
                               ins.species.value_counts().head(3).items()),
           int(dead.sum()), int(cof)),
        "57_vet_adverse_events.csv:project_arms,outcome_medical_status",
        "자발보고이고 노출 분모가 없다. 비율은 보고 중의 비율이지 발생률이나 "
        "위험이 아니다. 종이 사람이 아니다",
        "report_id 로 중복을 걷고 살충제가 적힌 보고를 센다")

    if bc is not None and len(bc):
        a = bc[bc.species == "(all species)"]
        if len(a):
            r0 = a.iloc[0]
            add("59_vet_severity_by_count.csv", "report §4.1",
                "derived",
                "Reports naming two or more ingredients end in death or "
                "euthanasia more often than single-ingredient reports (%.1f%% of "
                "%d versus %.1f%% of %d, %.2fx), and the direction holds in every "
                "species with enough reports to compare."
                % (r0.pct_died_or_euthanized_multi, r0.n_reports_two_or_more,
                   r0.pct_died_or_euthanized_one, r0.n_reports_one_ingredient,
                   r0.ratio),
                "59_vet_severity_by_count.csv",
                "**이 수치를 혼합 독성의 근거로 쓰면 안 된다.** 두 무리는 같은 "
                "제품에 성분 하나를 더한 것이 아니라 서로 다른 상품이다. 성분 "
                "수가 제형·농도·경로와 엉켜 있고 분모가 없다. 아래 음성 주장이 "
                "이 수치를 직접 반박한다",
                "성분 수로 나누어 사망·안락사 비율을 센다")

    if pc is not None and len(pc):
        worse = pc[pc.direction == "PBO worse"]
        notw = pc[pc.direction == "PBO not worse"]
        add("59_vet_pbo_controlled.csv", "report §superseded", "negative",
            "The severity gradient does not survive a controlled comparison. "
            "Holding the base active constant and splitting on the presence of "
            "piperonyl butoxide, a synergist with no insecticidal activity of "
            "its own, the answer reverses between actives: %d contrasts put PBO "
            "worse and %d do not. The one contrast that reaches significance "
            "across all species, permethrin alone %.1f%% versus permethrin plus "
            "PBO %.1f%%, collapses when species is fixed: among dogs there were "
            "%d deaths in %d permethrin-plus-PBO reports."
            % (len(worse), len(notw),
               float(pc[(pc.base_active == "Permethrin")
                        & (pc.species == "(all species)")].pct_died_alone.iloc[0]),
               float(pc[(pc.base_active == "Permethrin")
                        & (pc.species == "(all species)")].pct_died_with_pbo.iloc[0]),
               int(pc[(pc.base_active == "Permethrin")
                      & (pc.species == "Dog")].deaths_with_pbo.iloc[0]),
               int(pc[(pc.base_active == "Permethrin")
                      & (pc.species == "Dog")].n_with_pbo.iloc[0])),
            "59_vet_pbo_controlled.csv:direction,fisher_p,deaths_with_pbo",
            "기본 성분마다 답이 반대면 일관된 효과가 아니다. 이것은 상승작용이 "
            "없다는 증명이 아니라, 이 자료로는 보이지 않는다는 뜻이다",
            "base_active 별 direction 을 센다")

    cross = u[u.cross_arm_report.astype(str).isin(["True", "true"])]
    if len(cross):
        add("57_vet_adverse_events.csv", "report §4.6", "negative",
            "The %d veterinary reports naming both a CNS depressant and an "
            "insecticide are not evidence of co-exposure toxicity. None is "
            "co-formulated; all are separate products, and the most frequent "
            "pairings involve phenobarbital, diazepam and midazolam, which are "
            "the standard veterinary treatment for pyrethroid-induced seizures."
            % len(cross),
            "57_vet_adverse_events.csv:cross_arm_report,co_formulated_same_product",
            "적응증에 의한 교란이다. 중추억제제가 그 보고에 있는 이유는 중독이 "
            "심했기 때문이다. 인과를 뒤집어 읽기 가장 쉬운 자리다",
            "cross_arm_report 가 참인 보고의 배합 여부와 약물 구성을 본다")


def from_dedup():
    """39d. 중복 사례를 걷어낸 재선별. 상승작용 주장에 대한 최종 답이다."""
    d = rd("39d_dedup_screen.csv")
    if d is None or not len(d):
        return
    sv = d[d.survives.astype(str).isin(["True", "true"])]
    top20 = d.nlargest(20, "fold_over_independence")

    add("39d_dedup_screen.csv", "report §superseded", "negative",
        "The disproportionality screen is a rarity detector, and this is shown "
        "on its own data rather than argued: of the 20 combinations with the "
        "highest fold over independence, %d survive deduplication, and the "
        "highest surviving fold is %.2fx against a maximum of %.1fx before "
        "deduplication."
        % (int(top20.survives.astype(str).isin(["True", "true"]).sum()),
           sv.fold_over_independence.max() if len(sv) else float("nan"),
           d.fold_over_independence.max()),
        "39d_dedup_screen.csv:fold_over_independence,survives",
        "이것은 FAERS 안에서의 결론이다. 상승작용이 존재하지 않는다는 뜻이 "
        "아니라 이 자료로는 보이지 않는다는 뜻이다",
        "배수 상위 20행의 survives 를 센다")

    cl = d[(d.drug_a.astype(str).str.contains("clobazam", case=False, na=False)
            | d.drug_b.astype(str).str.contains("clobazam", case=False, na=False))
           & d.reaction_pt.astype(str).str.contains("RESPIRATORY DEP", na=False)]
    if len(cl):
        worst = cl.nlargest(1, "fold_over_independence").iloc[0]
        # 'refuted' 는 검토자가 내리는 판정이지 주장의 종류가 아니다.
        # 등록부가 막아 줬다. 이것은 우리 자신의 과거 주장을 거두는
        # 음성 결과다.
        add("39d_dedup_screen.csv", "report §superseded", "negative",
            "The clobazam respiratory-depression signal that this project once "
            "treated as its leading candidate does not survive. All %d clobazam "
            "pairs fail; the largest, %s + %s at %.1fx, rests on about %.0f "
            "distinct cases because only %.0f%% of its reports are distinct, and "
            "respiratory depression sits at the %.0fth percentile of that pair's "
            "own reaction distribution, below reactions such as epidural "
            "lipomatosis and juvenile idiopathic arthritis that mark a single "
            "complex case rather than a drug effect."
            % (len(cl), worst.drug_a, worst.drug_b,
               worst.fold_over_independence, worst.est_distinct_cases,
               100 * worst.distinct_share, worst.reaction_percentile_in_pair),
            "39d_dedup_screen.csv:est_distinct_cases,distinct_share,"
            "reaction_percentile_in_pair",
            "attempts_log #122 의 '독립 재현' 은 같은 환자였다. 이 행은 그 "
            "주장을 되살리는 것이 아니라 묻는 것이다",
            "클로바잠 행의 survives 와 백분위를 본다")

    if len(sv):
        add("39d_dedup_screen.csv", "report §superseded", "derived",
            "After four gates (at least 20 distinct cases, top decile of the "
            "pair's own reaction distribution, persistence across the 2016 boxed "
            "warning, and case-level significance) %d combinations remain: %s. "
            "These are candidates for follow-up, not demonstrations of synergy."
            % (len(sv), "; ".join(
                "%s + %s / %s %.2fx" % (r.drug_a, r.drug_b, r.reaction_pt,
                                        r.fold_over_independence)
                for _, r in sv.iterrows())),
            "39d_dedup_screen.csv:survives",
            "생존 4건도 교란이 남아 있다. 보고당 약물 수 중앙값이 %s 이고 "
            "제3의 중추억제제가 함께 적힌 비율이 %.0f%% 이상이다. 네 팔이 "
            "없으므로 상승작용이라고 부를 수 없다"
            % (sorted(sv.median_drugs_per_report.tolist()),
               100 * sv.third_cns_share.min()),
            "survives 가 참인 행을 센다")


def from_mea():
    """58. 같은 assay 로 잰 농도 위의 농도가산. 이 프로젝트의 유일한 정량 혼합 진술."""
    a = rd("58_mea_concentration_addition.csv")
    p = rd("58_mea_arm_potency.csv")
    if a is None or not len(a):
        return
    add("58_mea_concentration_addition.csv", "report §4.5", "measurement",
        "ICE holds activity-threshold concentrations (ACC, in uM) for both arms "
        "on %d shared CCTE Shafer MEA developmental-neurotoxicity endpoints, "
        "measured in the same assay and the same units: %s on the drug side and "
        "%d insecticide ingredients."
        % (a.assay.nunique(), ", ".join(sorted(a.drug.unique())),
           a.insecticide.nunique()),
        "58_mea_arm_potency.csv:acc,assay,arm",
        "ACC 는 assay 의 활성 판정 역치이지 사람의 노출 농도가 아니다. 계통은 "
        "쥐 1차 피질세포 배양이며 성인 사람이 아니다",
        "58_mea_arm_potency.csv 에서 usable=yes 인 행을 arm 별로 센다")

    _pr = pd.to_numeric(a.potency_ratio_ins_over_drug, errors="coerce").dropna()
    add("58_mea_concentration_addition.csv", "report §4.5", "derived",
        "Across %d drug x insecticide x endpoint combinations the "
        "concentration-addition prediction ranges from %.3f to %.2f uM of "
        "combined threshold, the lowest being %s + %s on %s. The two sides "
        "are measured within about two orders of magnitude of each other on "
        "the same assay: the insecticide-over-diazepam potency ratio spans "
        "%.3f to %.2f, so neither side is uniformly the more potent one. "
        "THE TOXIC-UNIT SUM IN THIS FILE IS NOT A RESULT: it is 1.0 in every "
        "row because each component is placed at half its own threshold, and "
        "0.5 + 0.5 = 1.0 for any pair of numbers."
        % (len(a),
           a.predicted_mixture_threshold_total_uM.min(),
           a.predicted_mixture_threshold_total_uM.max(),
           a.loc[a.predicted_mixture_threshold_total_uM.idxmin(), "drug"],
           a.loc[a.predicted_mixture_threshold_total_uM.idxmin(), "insecticide"],
           a.loc[a.predicted_mixture_threshold_total_uM.idxmin(), "assay"],
           _pr.min(), _pr.max()),
        "58_mea_concentration_addition.csv:predicted_mixture_threshold_total_uM,"
        "potency_ratio_ins_over_drug",
        "**예측이지 측정이 아니다.** 어느 실험도 이 두 물질을 한 접시에 섞지 "
        "않았다. 가산은 귀무모형이므로 이 수치는 상승작용의 근거가 **아니며**, "
        "오히려 상승작용 없이도 혼합 효과가 나온다는 진술이다. 최대효과 높이가 "
        "최대 %.1f%%p 차이나므로 역치 수준을 넘겨 외삽하면 안 된다"
        % (a.max_effect_gap_pct.max() if a.max_effect_gap_pct.notna().any() else -1),
        "독성단위 합 = 농도/단독임계 의 합. 절반씩이면 정의상 1.0 이다")

    add("58_mea_arm_potency.csv", "report §4.5", "negative",
        "The cytotoxicity guard removes more than it keeps: of %d potency rows, "
        "%d are excluded, including %d where cytotoxicity precedes the reported "
        "neuro activity and %d that ICE itself flags as failing chemical QC."
        % (len(p), int((p.usable == "no").sum()),
           int((p.guard_verdict == "cytotox_first").sum()),
           int((p.guard_verdict == "qc_omit").sum())),
        "58_mea_arm_potency.csv:usable,guard_verdict",
        "배제 사유는 전부 58_mea_gaps.csv 에 남아 있다. 조용히 사라진 행은 없다",
        "guard_verdict 를 센다")

    add("58_mea_concentration_addition.csv", "report §superseded", "negative",
        "Only one of the 32 scheduled drugs (diazepam) has a usable MEA "
        "threshold, so this quantitative result covers %d pairs built on a "
        "single drug, not the full grid."
        % len(a),
        "58_mea_concentration_addition.csv:drug",
        "이 한계를 적지 않으면 격자 전체에 대한 진술로 읽힌다. 한 약물이다",
        "a.drug.nunique() 를 센다")


def from_combination_screens():
    """54. 공개 조합 스크리닝 자원의 구조적 부재."""
    c = rd("54_combination_coverage.csv")
    s = rd("54_combination_screens.csv")
    if c is None:
        return
    # **열 이름을 틀렸었다.** 이 파일에 n_hits 라는 열은 없다. 실제 열은
    # n_combination_results 이고, 폴백 c.iloc[:, -1] 이 마지막 열 limitation
    # (문자열)을 집어 0 과 비교해서 전부 False 가 됐다. 그래서 "47 종 중 0 종이
    # 어디에도 없다" 는, 앞 문장과 정반대인 문장이 나왔다. 게다가 % 가 조건식
    # 보다 먼저 묶여서, substance 열이 없으면 문장 자리에 정수 0 이 들어간다.
    # 둘 다 고친다. **자원이 물질을 갖고 있는지는 우리가 세지 않고
    # resource_holds_substance 가 선언한다** - 숫자를 해석하다 틀린 참이다.
    held = c.groupby("substance").resource_holds_substance.agg(set)
    nowhere = int(sum(1 for v in held if v <= {"no", "unknown_access_blocked"}))
    cand = int(sum(1 for v in held if "candidate_only" in v and "yes" not in v))
    real = int(sum(1 for v in held if "yes" in v))
    add("54_combination_coverage.csv", "report §superseded", "negative",
        "Public combination-screening resources do not pair this project's "
        "substances with each other. Of the 47 study substances, %d appear in "
        "none of the three resources that answered, %d appear only as candidate "
            "assays that "
        "are not combination records, and %d carry a real two-agent "
        "combination record; no retrieved combination pairs two study "
        "substances with each other."
        % (nowhere, cand, real),
        "54_combination_coverage.csv",
        "DrugComb 는 접속 자체가 거부되어 0 이 아니라 **미상**으로 적혀 있다. "
        "네 자원 모두 0 이라고 쓰려면 다른 날 한 번 더 시도해야 한다",
        "resource_holds_substance 로 물질별 상태를 센다")
    if s is not None and len(s):
        add("54_combination_screens.csv", "report §superseded", "negative",
            "The combination data that does exist is in the wrong domain: every "
            "retrieved result pairs one study substance with an outside compound "
            "(anticancer agents, an acaricide, a PARP inhibitor, cisplatin), and "
            "none uses a nervous-system endpoint.",
            "54_combination_screens.csv",
            "이 부재는 질의 방식의 문제가 아니라 자원들이 종양학 약물쌍을 위해 "
            "지어졌기 때문이다. 그래도 '없음' 은 '찾지 못함' 이다",
            "조합 행의 상대 물질과 종점을 훑는다")


def from_validation():
    v = rd("_input_validation.csv")
    if v is None:
        return
    # 열 이름은 verdict 다. result 라고 짐작하고 get 의 기본값을 쓰면 빈 Series 가
    # 돌아와 인덱스가 맞지 않거나, 더 나쁘게는 실패가 하나도 없는 것처럼 보인다.
    col = next((c for c in ("verdict", "result", "status") if c in v.columns), None)
    if col is None:
        raise SystemExit("_input_validation.csv 에 판정 열이 없다: %s"
                         % list(v.columns))
    bad = v[v[col].astype(str).str.upper().eq("FAIL")]
    for _, r in bad.iterrows():
        add("_input_validation.csv", "report §superseded", "negative",
            # **검사 이름과 세부 설명을 그대로 붙이면 문장이 아니다.** 전에는
            # "03_faers_pair_counts.csv fails check V1a_all_count_columns_zero:
            # every count column sums to 0 (n_reaction_terms, ..." 처럼
            # 식별자와 열 나열이 그대로 나갔고, 220 자에서 잘려 토큰 중간에서
            # 끝나기까지 했다. 스킬은 모든 사실이 완성된 영어 문장이라고
            # 약속하므로, 검사마다 문장을 따로 쓴다. 검사 이름은 본문에 쓸
            # 것이 아니라 추적용이므로 rests_on 으로 보낸다.
            _check_sentence(r.file, r.check, r.detail),
            "_input_validation.csv:%s" % r.check,
            "실패한 검사는 지워진 자료가 아니라 제외된 자료다. 제외 사유가 "
            "본문에 남아야 한다", "09_validate_inputs.py 를 다시 돌린다")


def _check_sentence(fname, check, detail):
    """검증 실패 한 건을 영어 문장 하나로.

    검사 이름(V1a_... 같은 것)은 코드의 식별자이지 보고서의 말이 아니다.
    세부 설명도 열 이름 나열이라 그대로 내보낼 수 없다. 그래서 검사 종류마다
    문장을 적어 두고, 숫자만 설명에서 끌어 쓴다. 모르는 검사가 생기면 조용히
    통과시키지 않고 드러나게 적는다 - 그래야 사람이 문장을 보탠다.
    """
    d = " ".join(str(detail).split())
    num = re.findall(r"[0-9][0-9,.]*", d)

    def g(i, alt="an unrecorded number"):
        return num[i] if len(num) > i else alt

    key = str(check).split("_", 1)[0]
    if key == "V1a":
        return ("%s was excluded because every one of its count columns sums "
                "to zero. The file is an artefact of an interrupted run: the "
                "counts were never written." % fname)
    if key == "V1b":
        # 숫자를 자리로 집으면 틀린다. 실제로 "all 16 count columns sum to 0
        # while 45 ror columns" 에서 두 번째 숫자는 45 가 아니라 0 이었다.
        # 세고 싶은 것 바로 앞의 이름으로 집는다.
        m_ror = re.search(r"([0-9,]+)\s+ror", d)
        return ("In the same file the count columns sum to zero while %s "
                "reporting-odds-ratio columns still carry values, so the "
                "ratios were computed before the counts were lost and cannot "
                "be reconciled with them."
                % (m_ror.group(1) if m_ror else "an unrecorded number of"))
    if key == "V3":
        return ("Its reporting odds ratios are out of any usable range, with "
                "a median of %s, which is what a ratio becomes when its "
                "denominator is zero." % g(0))
    if key == "V5":
        return ("%s was excluded because it holds no rows: the query returned "
                "nothing, and an empty answer is recorded rather than "
                "dropped." % fname)
    if key == "V8":
        return ("In %s the gene column is misaligned in %s of %s values, "
                "carrying embedded quotes, foreign identifier prefixes or "
                "sentence fragments instead of gene symbols, so the column is "
                "not read as genes." % (fname, g(0), g(1)))
    return ("UNDESCRIBED VALIDATION CHECK %r on %s - do not put this in the "
            "report; add a sentence for it to _check_sentence in "
            "scripts/95_claim_register.py first." % (str(check), fname))


def _tidy(detail, limit=200):
    """검사 세부 설명을 한 문장으로. 토큰 중간에서 자르지 않는다."""
    t = " ".join(str(detail).split())
    if len(t) <= limit:
        return t
    # 쉼표로 이어진 긴 나열이면 몇 개인지 적는다.
    head, _, tail = t.partition(":")
    items = [x.strip() for x in tail.split(",") if x.strip()]
    if len(items) >= 6:
        return ("%s: %d columns, beginning %s"
                % (head.strip(), len(items), ", ".join(items[:3])))
    # 나열이 아니면 마지막 완결 어절까지만 남기고 끊겼음을 밝힌다.
    cut = t[:limit].rsplit(" ", 1)[0]
    return cut + " (detail truncated here; the full text is in the file)"


def main():
    print("주장을 모은다")
    for fn in (from_facts, from_figures, from_crossdomain, from_synergy,
               from_db_contribution, from_null_sensitivity, from_cyp_magnitude,
               from_activity_breadth, from_exposure_and_frameworks,
               from_convergence_level, from_pbo_drug_pk, from_docking,
               from_individual_and_psych, from_outline_gaps,
               from_literature, from_vet, from_dedup, from_mea, from_combination_screens,
               from_methods, from_validation):
        n0 = len(rows)
        fn()
        print("  %-18s %3d" % (fn.__name__.replace("from_", ""), len(rows) - n0))

    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("주장이 하나도 모이지 않았다. 입력 경로를 확인하라.")
    df = df.drop_duplicates("claim_hash").reset_index(drop=True)
    df["claim_id"] = ["CL%03d" % (i + 1) for i in range(len(df))]

    # ── 판정을 붙인다. 해시가 다르면 과거 판정은 stale 이다 ────────────────
    for c in ("verdict", "verdict_reason", "reviewed_by", "reviewed_on"):
        df[c] = ""
    df["verdict_status"] = "unreviewed"
    # 검토자가 여럿이면 각자 자기 파일에 쓴다. claim_verdicts_<이름>.csv 를 전부
    # 모아 하나로 본다. 한 사람이 다른 사람의 파일을 고치게 하면 판정의 출처가
    # 흐려진다.
    parts = []
    if os.path.exists(VERDICTS):
        parts.append(VERDICTS)
    parts += sorted(glob.glob(os.path.join(DOCS, "claim_verdicts_*.csv")))
    if parts:
        vd = pd.concat([pd.read_csv(p, encoding="utf-8-sig", dtype=str)
                        for p in parts], ignore_index=True).fillna("")
        by_hash = {r.claim_hash: r for _, r in vd.iterrows()
                   if str(r.get("claim_hash", ""))}
        n_ok = n_stale = 0
        for i, r in df.iterrows():
            m = by_hash.get(r.claim_hash)
            if m is None:
                continue
            for c in ("verdict", "verdict_reason", "reviewed_by", "reviewed_on"):
                df.at[i, c] = str(m.get(c, ""))
            df.at[i, "verdict_status"] = "current"
            n_ok += 1
        # 해시가 사라진 판정 = 문장이 바뀐 것. 숫자를 세어 드러낸다.
        live = set(df.claim_hash)
        n_stale = sum(1 for h in by_hash if h not in live)
        print("\n판정 %d건을 붙였다 | 문장이 바뀌어 무효가 된 과거 판정 %d건"
              % (n_ok, n_stale))
    else:
        print("\n판정 파일이 아직 없다 (experiment/claim_verdicts*.csv)")

    df = df[COLUMNS]
    out = os.path.join(DOCS, "claims.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")

    summ = (df.groupby(["origin", "claim_kind", "verdict_status"])
            .size().rename("n").reset_index().sort_values("n", ascending=False))
    summ.to_csv(os.path.join(DOCS, "claims_summary.csv"),
                index=False, encoding="utf-8-sig")

    print("\n주장 %d개 | 종류별:" % len(df))
    print(df.claim_kind.value_counts().to_string())
    print("\n검토 상태:")
    print(df.verdict_status.value_counts().to_string())
    print("\nwrote %s" % out)


if __name__ == "__main__":
    main()
