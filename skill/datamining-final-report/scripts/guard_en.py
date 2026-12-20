# -*- coding: utf-8 -*-
"""The table that carries the claim register's Korean guards into English.

Why this lives in a file of its own.

The `guard` column of `experiment/claims.csv` is written in Korean, because
the owner reads it. But that same column travels through `inputs/facts.json`
and ends up as an instruction that the model writing the report reads. The
report is in English, so a model handed a Korean instruction does one of two
things: it carries the Korean straight into the body, or it translates the
guard however it sees fit. The first breaks an English report outright; the
second quietly costs accuracy, because a limitation rendered loosely is no
longer the limitation that was recorded.

So the Korean note stays in the register, where the owner reads it, and only
the side the writing model sees is turned into English here. The translations
are gathered in one file rather than scattered across the 72 places in the
register because this table is itself reviewed: it can only be checked against
the original when it sits in one place.

One rule. A Korean guard that is not in this table is never let through
quietly. `build_inputs.py` reports it where it can be seen, and the fact it
belongs to may not be used as a result claim until a rendering is added here.
"""
GUARD_EN = {
 "**쌍의 양쪽을 합친 개인차는 이 층에서 조립할 수 없다.** 살충제 성분에는 약물유전학 주석이 원래 없다 - 의약품이 아니기 때문이지 변이가 없기 때문이 아니다. 한쪽 팔의 변이를 쌍 전체의 변이로 읽으면 안 된다. 원본 추출은 1,756행이고 그중 57행은 유전자 기호가 비어 있어 근거표와 T1 이 빼고 센다":
 "The combined individual variability of a pair cannot be assembled "
 "from this layer. Insecticide ingredients carry no pharmacogenetic "
 "annotation by construction - they are not medicines, not because "
 "they have no variants. Do not read variation on one arm as variation "
 "of the pair. The raw extract holds 1,756 rows, of which 57 carry no "
 "gene symbol; the evidence table and T1 leave those out of the count.",

 "**쌍의 양쪽을 합친 개인차는 이 층에서 조립할 수 없다.** 살충제 성분에는 약물유전학 주석이 원래 없다 - 의약품이 아니기 때문이지 변이가 없기 때문이 아니다. 한쪽 팔의 변이를 쌍 전체의 변이로 읽으면 안 된다. 주석 57행은 유전자 기호 자체가 비어 있다":
 "The combined individual variability of a pair cannot be assembled "
 "from this layer. Insecticide ingredients carry no pharmacogenetic "
 "annotation by construction - they are not medicines, not because "
 "they have no variants. Do not read variation on one arm as variation "
 "of the pair. 57 annotations carry no gene symbol at all.",

 "**주석의 수는 효과의 크기가 아니라 발표된 연구의 수다.** 유전자를 주석 수로 줄 세우면 연구 관심을 줄 세우는 것이다. 어느 변이가 반응을 얼마나 바꾸는지는 이 수에 들어 있지 않다":
 "A count of annotations is a count of published studies, not an "
 "effect size. Ranking genes by annotation volume ranks research "
 "attention. How much any variant changes the response is not in this "
 "number.",

 "**level of evidence 는 ClinPGx 자신의 문헌 등급이지 규제 판정이 아니다** - 수집 파일이 그렇게 적고 있다. 나머지 1,477행은 등급 자체가 비어 있으므로, 등급 없는 주석을 '근거 없음' 으로도 '근거 있음' 으로도 읽으면 안 된다":
 "Level of evidence is ClinPGx's own grading of the literature, not a "
 "regulatory determination - the collected file states this itself. "
 "The remaining 1,477 annotations carry no level, so an ungraded "
 "annotation must be read neither as absence of evidence nor as "
 "evidence.",

 "**규제기관은 이 약들에 대해 CYP3A4 약물유전학 연관을 싣지 않는다.** 그러므로 시토크롬 다리의 개인차 쪽 근거는 ClinPGx 의 문헌 등급 하나에 걸려 있고, 규제 판정으로 적어서는 안 된다. 목록에 없다는 것은 연관이 없다는 뜻이 아니라 규제기관이 치료 지침을 바꿀 만큼으로 보지 않았다는 뜻이다":
 "The regulator does not list a CYP3A4 pharmacogenetic association for "
 "these drugs. The individual-difference side of the cytochrome bridge "
 "therefore rests on ClinPGx's literature grading alone and must not "
 "be written as a regulatory finding. Absence from the list does not "
 "mean no association; it means the regulator did not judge one large "
 "enough to change therapeutic management.",

 "'검사됐는데 비활성' 과 '검사 안 됨' 을 한 문장에 섞으면 안 된다. 페노바르비탈의 재고 상태는 CYP assay 때문에 tested_active_fails_guard 이고 MEA 사실은 별도 열에 있다":
 "'Tested and inactive' and 'never tested' are different findings and "
 "are held apart here. Phenobarbital was set aside by a cytochrome "
 "assay, not by an MEA result.",

 "'두 독립 출처가 정확히 일치한다' 는 말을 쓰면 안 된다. 정확히 일치하는 값은 보통 같은 측정이 두 번 실린 것이다":
 "Values that match exactly are usually one measurement deposited "
 "twice, so exact agreement here is not independent corroboration.",

 "**ROR 은 위험비가 아니다.** 자발보고에서 함께 적히는 빈도일 뿐이고, 적응증 혼재가 그대로 들어 있다 - 정신질환 치료를 받는 사람이 이 약을 더 많이 받으므로, 신호의 일부는 약이 아니라 환자 집단이다. 음성 대조가 0 이 아니라는 점을 같이 적어야 한다":
 "**A reporting odds ratio is not a risk ratio.** It measures how "
 "often two things are written down together in spontaneous reports, "
 "and confounding by indication is carried through untouched: people "
 "treated for psychiatric illness receive these drugs more often, so "
 "part of the signal is the patient population rather than the drug. "
 "State alongside it that the negative controls are not zero.",

 "**데이터베이스 수와 접근 경로 수를 섞어 쓰면 안 되고, 우리가 계산한 층은 데이터베이스가 아니다.** 근거표의 source_db 문자열은 44 가지인데 그 중 40 가지가 외부 경로이고 4 가지는 여기서 계산한 파생 층이다. T1 은 자료원 22 개를 45 경로로 적는데, 그것은 같은 외부 데이터베이스 20 개의 40 경로에 우리 파생 층 4 경로와 과제가 준 화학물질 목록 1 경로를 더한 것이다. 보고서는 20 과 40 을 쓴다. 22 와 44 로 쓰면 우리 계산과 과제가 준 파일을 데이터베이스로 세는 것이고, 44 를 데이터베이스 수로 적으면 더 부풀리는 것이 된다. openFDA 는 T1 에서 FAERS 와 동물용 이상사례와 라벨 셋으로 나뉘므로 20 중 셋이지 하나가 아니다":
 "**The count of databases and the count of access routes are not "
 "interchangeable, and a layer computed in this project is not a "
 "database.** The evidence table holds 44 distinct source_db strings: "
 "40 of them are external access routes and 4 are derived layers "
 "computed here. T1 lists 22 data sources across 45 routes, which is "
 "those same 20 external databases on 40 routes, plus this project's "
 "derived layer on 4 and the chemical list the course supplied on 1. "
 "The report writes 20 and 40. Writing 22 and 44 counts our own "
 "derivation and a file the course supplied as databases, and writing "
 "44 as a count of databases inflates the claim further. openFDA is "
 "three of the 20 and not one, because T1 splits it into FAERS, the "
 "veterinary adverse-event endpoint and the drug labels.",

 "**예측이지 측정이 아니다.** 어느 실험도 이 두 물질을 한 접시에 섞지 않았다. 가산은 귀무모형이므로 이 수치는 상승작용의 근거가 **아니며**, 오히려 상승작용 없이도 혼합 효과가 나온다는 진술이다. 최대효과 높이가 최대 56.4%p 차이나므로 역치 수준을 넘겨 외삽하면 안 된다":
 "**This is a prediction, not a measurement.** No experiment placed "
 "these two substances in the same dish. Additivity is the null model, "
 "so the figure is **not** evidence of synergy; it states that a "
 "mixture effect follows even without synergy. Maximum-effect heights "
 "differ by up to 56.4 percentage points, so do not extrapolate above "
 "threshold level.",

 "**이 가드는 전사가 바뀌었는지를 잡지, 처음 전사가 옳았는지를 증명하지 않는다.** 독립적인 두 번째 전사는 하지 않았다":
 "**These guards detect a change to the transcription; they do not "
 "establish that the first transcription was right.** No independent "
 "second transcription was made.",

 "**이 수치를 혼합 독성의 근거로 쓰면 안 된다.** 두 무리는 같은 제품에 성분 하나를 더한 것이 아니라 서로 다른 상품이다. 성분 수가 제형·농도·경로와 엉켜 있고 분모가 없다. 아래 음성 주장이 이 수치를 직접 반박한다":
 "**Do not use this figure as evidence of mixture toxicity.** The two "
 "groups are different products, not one product with an ingredient "
 "added. Ingredient count is entangled with formulation, concentration "
 "and route, and there is no denominator. The negative claim below "
 "contradicts this figure directly.",

 "25쌍을 159쌍으로 불리면서 질문을 바꿔치기하는 것이 이 자료로 가장 저지르기 쉬운 과장이다. 폭 확인용으로만 인용한다":
 "Inflating 25 pairs into 159 by substituting a different question is "
 "the easiest overstatement to make with this file. Cite it only to "
 "show breadth.",

 "60 번의 숫자는 어느 것도 60b 의 판정을 확인하기 전에 인용하면 안 된다. 60_victim_auc_ratio_range.csv 의 범위는 검수 **전** 값이라 페치딘(대사체 값)이 아직 들어가 있다":
 "This range is the extract as it stood before review, so it still "
 "carries pethidine, whose figure is for a metabolite. Only the "
 "reviewed values carry a citation.",

 "ACC 는 assay 의 활성 판정 역치이지 사람의 노출 농도가 아니다. 계통은 쥐 1차 피질세포 배양이며 성인 사람이 아니다":
 "An activity concentration cutoff is the assay's threshold for "
 "calling a substance active, not a human exposure concentration. The "
 "system is primary rat cortical culture, not an adult person.",

 "CYP3A4 의 활성 부위는 크고 여러 리간드를 받으므로 '같은 포켓에 들어간다' 만으로는 약한 주장이다. 잔기 수를 제시하되 포즈가 틀렸을 수 있다는 것을 같이 적는다. 측정된 공통 결합은 50_bindingdb_affinity.csv 에 있고 그쪽이 본론이다":
 "The CYP3A4 active site is large and accommodates several ligands, so "
 "'both enter the same pocket' is on its own a weak claim. Give the "
 "residue count, and state alongside it that the pose may be wrong. "
 "The measured co-binding is in 50_bindingdb_affinity.csv, and that is "
 "the stronger argument.",

 "DrugComb 는 접속 자체가 거부되어 0 이 아니라 **미상**으로 적혀 있다. 네 자원 모두 0 이라고 쓰려면 다른 날 한 번 더 시도해야 한다":
 "DrugComb refused the connection, so it is recorded as **unknown**, "
 "not as zero. Writing that all four resources returned zero would "
 "require another attempt on another day.",

 "SCN3A 한 종을 빼고 '나트륨채널도 0' 이라고 쓰면 과장이다. 그리고 어느 팔에 유전자족이 없다는 것은 검색된 기록이 그것을 적지 않았다는 뜻이지 상호작용이 없다는 뜻이 아니다":
 "Writing that sodium channels are also at zero, while leaving out the "
 "one SCN3A entry, is an overstatement. And a gene family being absent "
 "from an arm means the retrieved records do not mention it, not that "
 "no interaction exists.",

 "attempts_log #122 의 '독립 재현' 은 같은 환자였다. 이 행은 그 주장을 되살리는 것이 아니라 묻는 것이다":
 "What was taken for independent replication proved to be the same "
 "patient, so this row retires that claim rather than reviving it.",

 "hit_count 는 Europe PMC 가 보고한 전체 건수이고 retrieved 는 실제로 받아 읽은 수다. 둘을 같은 것처럼 쓰면 읽지 않은 논문을 읽은 것처럼 말하게 된다":
 "hit_count is the total Europe PMC reported; retrieved is the number "
 "actually fetched and read. Treating them as the same thing claims "
 "papers as read that were never read.",

 "감사하지 않은 99 행을 감사한 것처럼 인용하면 안 된다. 그 99 행에 대해 말할 수 있는 것은 근거 문장에 결과 동사가 적어도 하나 있다는 것뿐이다":
 "Of the 99 unaudited rows nothing is established beyond their "
 "supporting sentence carrying a result verb.",

 "결측이 정보를 갖는다는 것은 **완결 사례만 분석하면 편향된다**는 뜻이다. 반대로 결측 자체가 중증도를 뜻한다고 단정해서도 안 된다. 보고자가 중한 사례에 더 자세히 적었을 수도, 덜 적었을 수도 있다":
 "Informative missingness means **a complete-case analysis is "
 "biased.** It does not license the converse, that absence itself "
 "marks severity: a reporter may have written more about a severe "
 "case, or less.",

 "공유 표적은 결합 효과가 아니다. 어떤 DB 도 이 두 물질을 함께 기록하지 않았으므로 이 연결은 전부 분석자의 제안이다":
 "A shared target is not a combined effect. No database records these "
 "two substances together, so the link is entirely the analyst's "
 "proposal.",

 "구조 유사도가 낮다는 것은 표적을 공유하지 않는다는 증명이 아니다. 이 프로젝트의 두 팔 자체가 구조가 아니라 유전자 기호로 이어져 있다":
 "Low structural similarity does not establish that targets are not "
 "shared. The two arms of this project are joined by gene symbols, not "
 "by structure.",

 "그러나 **순위는 견고하지 않다.** ChEMBL 을 빼면 1위 쌍이 바뀌고 최대 공유가 48에서 14로 내려간다. 수렴의 존재와 1위 쌍의 정체는 다른 주장이며, 본문이 1위 쌍을 내세울 때 이 단서가 필요하다":
 "But **the ranking is not robust.** Dropping ChEMBL changes which "
 "pair ranks first and lowers the maximum overlap from 48 to 14. That "
 "convergence exists and which pair leads it are separate claims, and "
 "the body text needs this caveat wherever it names the leading pair.",

 "기대와 어긋난 기록이다. 본문에서 빼면 안 된다":
 "This record runs against expectation. Do not drop it from the body "
 "text.",

 "기본 성분마다 답이 반대면 일관된 효과가 아니다. 이것은 상승작용이 없다는 증명이 아니라, 이 자료로는 보이지 않는다는 뜻이다":
 "When the answer reverses from one base ingredient to the next, the "
 "effect is not consistent. This is not proof that no synergy exists; "
 "it means none is visible in this data.",

 "기준선을 고른 것은 분석자이지 자료가 아니다. 결과가 갈렸다는 사실 자체가 결과다. 행 수(8)는 모형 수(4)가 아니다":
 "The analyst chose the baseline, not the data. That the results "
 "diverge is itself the result. The row count (8) is not the model "
 "count (4).",

 "기하평균만 단독으로 그림에 올리면 안 된다. 그리고 3-PBA 는 여러 피레트로이드가 공유하는 대사체이자 환경 분해산물이므로 어느 한 모물질의 농도가 아니다. 이 요약값은 CDC 발표값이 아니라 우리가 계산한 것이고 층·PSU 를 무시해 신뢰구간이 없다":
 "3-PBA is shared by several pyrethroids and is also an environmental "
 "breakdown product, so it is not the concentration of any one parent "
 "compound. The geometric mean is computed here rather than published, "
 "ignores strata and sampling units, and carries no confidence "
 "interval.",

 "두 관측을 분석자가 붙인 배치다. 어느 자료도 이 두 물질을 함께 투여한 결과를 재지 않았다. 그럼직함이지 상호작용의 측정이 아니며, 노출 농도 추정이 없다":
 "This is an arrangement in which the analyst placed two observations "
 "side by side. No source measured the result of giving these two "
 "substances together. It is plausibility, not a measurement of "
 "interaction, and there is no exposure estimate.",

 "두 독립 경로가 같은 25쌍을 냈다는 것이 이 주장의 힘이다. '더 찾으면 나올 것' 이라고 적으면 안 된다 - 전체 공간을 봤다":
 "The strength of this claim is that two independent routes returned "
 "the same 25 pairs. Do not write that more would appear with further "
 "searching: the whole space was examined.",

 "두 번째 문장을 빼면 안 된다. 스케줄로 MEA 공백까지 설명하면 자료가 하지 않은 말이 된다. n=32 로는 스케줄과 분자의 나이·상업적 입수성을 가를 수 없다는 한계도 같이 적는다":
 "Scheduling does not account for the MEA gap: at n = 32 scheduling "
 "cannot be separated from a molecule's age and its commercial "
 "availability.",

 "두 팔에 같은 DB 가 있다는 것은 패널 공유와 **일관**될 뿐 같은 assay 를 썼다는 증명은 아니다. 행을 세는 것이지 유전자를 세는 것이 아니라는 점도 적는다":
 "The same database appearing on both arms is **consistent with** a "
 "shared panel but does not establish that the same assay was run. "
 "State also that this counts rows, not genes.",

 "두 한계를 반드시 같이 적는다: EFSA CAG 는 농약만이고 의약품은 그 우주에 없다('using exclusively the active substances included in the CAGs'), 그리고 피프로닐은 GABA-A 복합체 차단제인 반면 디아제팜은 같은 복합체의 양성 알로스테릭 조절제로 방향이 반대다":
 "Two limitations stand together here: the EFSA cumulative assessment "
 "groups cover pesticides only, and medicines are not in that universe "
 "('using exclusively the active substances included in the CAGs'); "
 "and fipronil blocks the GABA-A complex whereas diazepam is a "
 "positive allosteric modulator of the same complex, so the directions "
 "are opposite.",

 "방향이 일관된다는 것이지 결합이 일어난다는 측정이 아니다. 거리도 예측에서 나온 값이므로 소수점까지 주장하지 않는다. 위 검증 실패 주장과 반드시 같은 문단에 둔다":
 "This is a consistent orientation, not a measurement that binding "
 "occurs. The distances come from a prediction too, so do not argue "
 "them to the decimal. Keep this in the same paragraph as the "
 "validation-failure claim above.",

 "배제 사유는 전부 58_mea_gaps.csv 에 남아 있다. 조용히 사라진 행은 없다":
 "Every exclusion carries a recorded reason; no row was dropped "
 "silently.",

 "부재를 세는 주장이므로 격자 이름 대조가 옳았는지가 전제다. 처음 쓴 접미사 패턴은 32 종 중 22 종을 놓쳤고(#200), 지금은 32 개 이름을 직접 대조한다":
 "This claim counts absences, so it rests on the grid names matching. "
 "An earlier suffix pattern missed 22 of the 32 substances; the 32 are "
 "now matched by name directly.",

 "생존 4건도 교란이 남아 있다. 보고당 약물 수 중앙값이 [10.0, 12.5, 29.0, 38.0] 이고 제3의 중추억제제가 함께 적힌 비율이 56% 이상이다. 네 팔이 없으므로 상승작용이라고 부를 수 없다":
 "Confounding remains even in the 4 surviving signals. The median "
 "number of drugs per report is 10.0, 12.5, 29.0 and 38.0, and a third "
 "CNS depressant is co-reported in at least 56% of cases. Without four "
 "arms this cannot be called synergy.",

 "순위만 읽는다. IC50 을 AUC 비로 옮기려면 간 입구 비결합 농도, 피해 약물의 CYP3A 분율(fm), 저해 기전이 필요한데 PBO 는 셋 다 없다":
 "Read the ordering only. Converting an IC50 into an AUC ratio needs "
 "the unbound concentration at the liver inlet, the victim drug's "
 "fraction metabolised by CYP3A, and the inhibition mechanism; PBO has "
 "none of the three.",

 "실패한 검사는 지워진 자료가 아니라 제외된 자료다. 제외 사유가 본문에 남아야 한다":
 "Data that failed a check is excluded data, not deleted data. The "
 "exclusion reason belongs in the body text.",

 "약물 쪽 역할은 라벨 문장에서 뽑은 것이고 살충제 쪽 방향은 CTD 가 적은 것이다. 두 관측을 붙인 배치이지 상호작용의 측정이 아니며, CYP3A 라벨을 CYP3A4 에 맞춘 넓힘이 들어 있다":
 "The drug-side role is drawn from label sentences and the "
 "insecticide-side direction is what CTD records. This is an "
 "arrangement of two observations, not a measurement of interaction, "
 "and it contains a widening in which a CYP3A label was matched to "
 "CYP3A4.",

 "어느 값도 이 프로젝트가 재지 않았다. 한 논문이 여러 계를 보고할 때 어느 값이 어느 짝의 것인지는 본문 안의 **근접성**으로 정해졌고, 근접성은 진실이 아니다. 인용 전에 metric_value_context 를 읽어야 한다":
 "This project measured none of these values. Where one paper reports "
 "several systems, which value belongs to which pairing was decided by "
 "**proximity** in the text, and proximity is not truth. Read "
 "metric_value_context before citing.",

 "여기 적힌 Bliss 수치는 **가정에서 나온 민감도**이지 결과가 아니다. 가정이 예측을 얼마나 흔드는지로만 적고, 측정으로는 적지 않는다":
 "The Bliss figures here are **a sensitivity analysis built on an "
 "assumption**, not a result. State them only as the size of that "
 "assumption effect on the prediction, never as a measurement.",

 "역가 순위를 노출 관련성 진술로 옮기면 안 된다. 없는 것은 우리 검색이 아니라 문헌 자체다":
 "A potency ordering is not a statement about exposure relevance. What "
 "is missing is the literature itself, not the search for it.",

 "이 값은 쌍 수·유전자 수의 집계이지 결합 효과의 측정이 아니다":
 "This value is a tally of pairs and genes, not a measurement of a "
 "combined effect.",

 "이 두 행은 fda.gov 가 이 저장소의 클라이언트를 거부해 에이전트 웹 열람 도구로 읽은 것이라, 파이프라인을 다시 돌려도 재현되지 않는다. retrieval_note 를 같이 인용해야 한다":
 "These two rows were read through a web-reading tool after the "
 "regulator's site refused this project's client, so re-running the "
 "pipeline does not reproduce them.",

 "이 부재는 질의 방식의 문제가 아니라 자원들이 종양학 약물쌍을 위해 지어졌기 때문이다. 그래도 '없음' 은 '찾지 못함' 이다":
 "This absence is not a fault in how the query was written: these "
 "resources were built for oncology drug pairs. Even so, 'none' means "
 "'none found'.",

 "이 수치를 혼합 독성의 근거로 옮겨 쓰면 데이터가 하지 않은 말을 하는 것이다":
 "Carrying this figure over as evidence of mixture toxicity says "
 "something the data does not.",

 "이 주장은 ② 를 약하게 만드는 것이 아니라 올바른 자리에 놓는 것이다. '유전자가 수렴한다' 고 쓰면 조성 보정 1.295배와 GABR 0종에 바로 반박당한다":
 "This claim does not weaken the convergence argument; it puts it in "
 "its proper place. Writing simply that genes converge is answered at "
 "once by the 1.295-fold composition correction and by zero shared "
 "GABA receptor subunits.",

 "이 주장을 빼고 아래 두 주장만 쓰면 과장이다. 렌더링한 입체 포즈 그림을 실으면 안 되고, 잔기별 거리도 적지 않는다. 공유 잔기를 **세어서** 보이는 것은 된다 - 그것은 기하 주장이 아니라 개수다":
 "Using the two claims below without this one is an overstatement. No "
 "rendered three-dimensional pose and no per-residue distance follows "
 "from this layer. A **count** of shared residues is still available: "
 "that is a tally, not a claim about geometry.",

 "이 주장을 빼면 귀무모형 선택이 무비판적으로 보인다. 반드시 EFSA 의 완화 기준과 함께 서술한다":
 "Without this claim the choice of null model looks uncritical. Always "
 "state it together with EFSA's relaxation criteria.",

 "이 프로젝트의 체외 역가 순위는 이 판단을 뒤집지 못한다. PBO 를 사람에서 임상적으로 유의한 CYP3A4 저해제라고 쓰면 규제기관이 이미 반대로 판단한 것을 무시하는 것이 된다":
 "This project's in vitro potency ordering does not overturn that "
 "determination. Describing PBO as a clinically significant CYP3A4 "
 "inhibitor in humans would set aside a regulator's finding to the "
 "contrary.",

 "이 한계를 적지 않으면 격자 전체에 대한 진술로 읽힌다. 한 약물이다":
 "Without this limitation the sentence reads as a statement about the "
 "whole grid. It concerns one drug.",

 "이 행들은 **격자 밖 약물**이 상대인 경우가 대부분이다. 포유류에서 기전이 작동한다는 것까지만 말하고, 이 프로젝트의 32 종 중추억제제와 PBO 를 같이 잰 측정은 여전히 없다. 둘을 섞어 쓰면 과장이다. 그리고 수치는 남이 잰 것이고 초록에서 읽은 문장이다. 68 의 `sentence_role` 과 `regex_role_is_result` 는 정규식 판정이라 인용 근거가 아니다 - 68b 의 `audit_verdict` 가 ok 인 행만 쓴다. 그리고 ok 인 행도 그냥 쓰면 안 된다: 종, 모화합물인지 대사체인지, 용량 문턱이 붙는지, 유의성이 적혀 있는지가 행마다 다르고 68b 의 `usable_as` 에 그 단서가 적혀 있다. 독립 검토에서 이 주장이 '마우스'를 '쥐'로 적고 있었던 것이 잡혔다":
 "Most of these rows pair PBO with a drug outside this grid. The "
 "mechanism operates in mammals; no measurement places PBO together "
 "with any of this project's 32 CNS depressants, and reporting the two "
 "together overstates it. The values were measured by others and read "
 "from abstracts, and only the hand-checked rows carry a citation: "
 "species, parent compound against metabolite, whether a dose "
 "threshold applies and whether significance is stated all vary row by "
 "row. An independent review caught this claim describing a mouse "
 "result as a rat result.",

 "이 행은 처음에 additivity 로 기록되어 보고서의 농도가산 논증을 떠받쳤으나, 저장된 근거가 초록의 **설계 문장**이었다(#197). 그러므로 '유일한 포유류 측정이 우리 귀무모형을 지지한다' 는 문장은 어디에도 쓰면 안 된다. 반대로 '상승작용이 측정됐다' 로 뒤집어도 안 된다 - 초록은 가산이 아니었다고만 하고 방향은 말하지 않는다. 그리고 클로르디아제폭시드는 ASR 에서 효과가 없었으므로 그 종점에서는 네 팔이 성립하지 않는다":
 "This row was first recorded as additivity and propped up the "
 "concentration-addition argument, but the stored evidence proved to "
 "be the abstract's design sentence. So no sentence may say the only "
 "mammalian measurement supports the null model, and none may reverse "
 "it into synergy measured: the abstract reports only that the result "
 "was not additive and gives no direction. Chlordiazepoxide had no "
 "effect on acoustic startle response, so the four arms do not stand "
 "at that endpoint.",

 "이것은 **보고 빈도의 차이이지 발생률의 차이가 아니다.** 자발보고에는 분모가 없으므로 남성이 더 자주 겪는다는 뜻으로 읽으면 안 된다. 처방 양상, 보고 행태, 적응증이 모두 섞여 있다":
 "This is **a difference in reporting frequency, not in incidence.** "
 "Spontaneous reports have no denominator, so it must not be read as "
 "men experiencing the event more often. Prescribing pattern, "
 "reporting behaviour and indication are all mixed into it.",

 "이것은 FAERS 안에서의 결론이다. 상승작용이 존재하지 않는다는 뜻이 아니라 이 자료로는 보이지 않는다는 뜻이다":
 "This is a conclusion within FAERS. It does not mean no synergy "
 "exists; it means none is visible in this data.",

 "이것은 세어서 나온 음성이지 추정이 아니다. 'EFSA 틀이 우리 쌍을 덮는다' 고 쓰면 거짓이 된다":
 "This is a negative arrived at by counting, not by estimation. "
 "Writing that the EFSA framework covers this project's pairs would be "
 "false.",

 "이것은 이 프로젝트의 탐색 실패를 스스로 적는 주장이다. Discussion 은 '아무도 재지 않았다' 와 '우리가 그 어휘로 찾지 않았다' 를 구별해 써야 하고, 후자를 전자로 적으면 거짓이 된다":
 "This claim records a search failure of this project's own. The "
 "discussion must distinguish 'nobody measured it' from 'we did not "
 "search with that vocabulary'; writing the second as the first is "
 "false.",

 "이것은 코드의 한계가 아니라 자료의 성질이므로 discussion 에 적는다. 58 의 숫자를 인용할 때마다 따라붙어야 하는 단서다":
 "This is a property of the data rather than a failure of this "
 "project's code, and it qualifies every number drawn from the MEA "
 "layer.",

 "이것이 DB 다양성이 필요한 **이유**다. 숫자를 늘리려는 것이 아니라 한 출처의 침묵을 물질의 침묵으로 읽지 않기 위해서다":
 "This is **why** database diversity is needed: not to raise a count, "
 "but so that one source's silence is not read as the substance's "
 "silence.",

 "인용은 축자여야 하고 문서 식별자를 같이 적는다. 공백 정규화 외에 손대지 않았다는 것이 각 행 limitation 에 있다":
 "Quote verbatim and give the document identifier with it. Each row's "
 "limitation records that nothing beyond whitespace normalisation was "
 "changed.",

 "일치도가 낮다는 것은 방법들이 서로 다른 것을 재고 있다는 뜻이지 하나가 틀렸다는 뜻이 아니다. 10번 비교이므로 개별 p 값은 다중비교 보정 없이 읽으면 안 된다":
 "Low agreement means the methods measure different things, not that "
 "one of them is wrong. There are 10 comparisons, so individual p "
 "values must not be read without correction for multiplicity.",

 "임계값 없이 공유 노드 수를 인용하면 안 된다(attempts_log #12). 가장 엄격한 등급에서 0 이라는 사실을 같이 적어야 한다":
 "A shared-node count means nothing without its threshold: at the "
 "strictest evidence grade the count is 0.",

 "자발보고이고 노출 분모가 없다. 비율은 보고 중의 비율이지 발생률이나 위험이 아니다. 종이 사람이 아니다":
 "These are spontaneous reports with no exposure denominator. A "
 "proportion here is a proportion of reports, not an incidence or a "
 "risk. The species is not human.",

 "작용기가 그려져 있다는 것은 그 작용을 한다는 뜻이 아니다. EPA 는 바로 이 기전을 검토하고 사람 노출 수준에서는 정량하지 않기로 했으며, 그 결정은 EPA 738-R-06-004 에 있고 본문에서는 (EPA, EPA 738-R-06-004) 로 인용한다. 이 프로젝트에는 PBO 의 인체 노출 농도가 없다(63 레이어). 구조는 기전을 설명하지 위험을 증명하지 않는다":
 "A functional group being drawn does not mean the function occurs. "
 "EPA reviewed this mechanism and decided not to quantify it at human "
 "exposure levels, in (EPA, EPA 738-R-06-004). This project holds no "
 "human exposure concentration for PBO. Structure explains a "
 "mechanism; it does not establish a risk.",

 "잘 검정된 음성이다. 기전을 나트륨채널·GABA 축으로 좁혀 준다. 'assay 가 있다' 와 '활성이다' 는 다르다":
 "This is a well-tested negative. It narrows the mechanism onto the "
 "sodium channel and GABA axis. 'An assay exists' and 'the substance "
 "is active' are different statements.",

 "재현 불가 사유가 데이터 출처 쪽에 있으므로 discussion 에 적는다. 우리 코드 문제로 적으면 거짓이다":
 "The reason this cannot be reproduced lies with the data source, so "
 "it belongs in the discussion. Recording it as a fault in this "
 "project's code would be false.",

 "적응증에 의한 교란이다. 중추억제제가 그 보고에 있는 이유는 중독이 심했기 때문이다. 인과를 뒤집어 읽기 가장 쉬운 자리다":
 "This is confounding by indication: the CNS depressant is in the "
 "report because the poisoning was severe. It is the easiest place in "
 "this project to read causation backwards.",

 "쥐이고 진정·수면 종점이다. 사람도 아니고 호흡 종점도 아니다. 우리 격자의 두 물질이라는 점이 값진 것이지, 우리가 잰 것은 아니다":
 "The species is rat and the endpoint is sedation and sleep, neither "
 "human nor respiratory. What makes it valuable is that both "
 "substances are in this project's grid, not that this project "
 "measured it.",

 "지문 묶기는 근사다. 같은 나이·성별의 다른 환자가 한 사례로 묶일 수 있고, 그 방향은 보수적이다(사례 수를 적게 센다)":
 "Fingerprint grouping is an approximation. Different patients of the "
 "same age and sex can be grouped as one case, and that direction is "
 "conservative, since it undercounts cases.",

 "지문 묶기는 근사이고 보수적이다. FAERS 동시보고는 여전히 동시복용이 아니다":
 "Fingerprint grouping is an approximation and a conservative one. "
 "Co-reporting in FAERS is still not co-administration.",

 "짝 대조가 버틴다 해도, 한 사례가 CNS 억제제 제조사들에 걸쳐 복제된 경우와 상승작용을 가르지 못한다(attempts_log #124, #140)":
 "Even where the paired comparison holds, it cannot separate synergy "
 "from one case duplicated across the manufacturers of CNS "
 "depressants.",

 "체외 효소 억제 농도다. 사람이 실제 노출에서 그 농도에 이르는지는 이 값이 말하지 않는다. 노출 추정 없이 상호작용의 크기로 읽으면 안 된다":
 "This is an in vitro enzyme inhibition concentration. It says nothing "
 "about whether a person reaches that concentration at real exposure. "
 "Without an exposure estimate it must not be read as the size of an "
 "interaction.",

 "출처 귀속을 틀리게 적는 것은 과제 규칙상 자료 품질을 떨어뜨리는 일이다. 질의하지 않은 기관을 DB 목록에 올리면 안 된다":
 "Attributing a source wrongly degrades data quality under the "
 "assignment's own rule. Do not list an organisation among the "
 "databases if it was never queried.",

 "탈락 행은 지우지 않고 사유와 함께 남겼다. 한 초록에 두 이름이 같이 있다는 것은 시험된 조합이라는 뜻이 아니다":
 "Dropped rows were kept with their reason rather than deleted. Two "
 "names appearing in one abstract does not mean the combination was "
 "tested.",

 "희귀도 순 목록의 길이이지 상호작용의 개수가 아니다. 상위는 중복 보고로 무너졌다(attempts_log #123, #140)":
 "This is the length of a list ordered by rarity, not a count of "
 "interactions, and the top of that list collapsed under duplicate "
 "reporting.",

 "**격자를 고른 것은 분석자다.** 국제 규제 목록에 있다는 것이 임상적 중요도나 사용량을 뜻하지 않는다. 목록에 없는 중추억제제는 이 연구가 통째로 침묵하는 대상이고, 살충제 15 종도 가정용 제품 성분이지 농약 전체가 아니다":
 "**The analyst chose the grid.** Presence on an international control "
 "list is not a measure of clinical importance or of how much a "
 "substance is used. Every CNS depressant not on those lists is "
 "something this study is wholly silent about, and the 15 insecticides "
 "are household product ingredients rather than pesticides in general.",

 "**분석자가 제안한 연결을 데이터베이스가 기록한 관계처럼 적으면 안 된다.** 이 연구의 교차 연결은 거의 전부 제안 쪽이다 - 어떤 데이터베이스도 중추억제제와 살충제 성분을 함께 기록하지 않았다":
 "**Do not write an edge this analysis proposed as though a database "
 "had recorded it.** Almost every cross-domain link in this study is a "
 "proposal: no database records a CNS depressant together with an "
 "insecticide ingredient.",

 "**유전자를 공유한다는 것은 같은 분자를 함께 다룬다는 뜻이지 두 물질이 상호작용한다는 측정이 아니다.** 그리고 이것은 검색된 기록이 적은 것을 센 값이라, 한 팔이 다른 팔보다 훨씬 많이 측정된 사정이 그대로 들어 있다":
 "**Sharing a gene means both arms engage the same molecule; it is not "
 "a measurement that the two substances interact.** And this counts "
 "what the retrieved records state, so the fact that one arm is "
 "measured far more than the other is carried through untouched.",

 "**이 구분이 보고서 전체를 떠받친다.** 가산을 상승작용의 약한 형태로 적으면 안 되고, 혼합독성을 상승작용과 같은 말로 써도 안 된다. 네 팔 요구는 이 연구가 상승작용을 주장하지 못하는 이유 자체다":
 "**This distinction carries the whole report.** Do not write "
 "additivity as a weak form of synergy, and do not use mixture "
 "toxicity as a synonym for synergy. The four-arm requirement is "
 "itself the reason this study cannot claim synergy.",

 "어느 팔에 한 유전자족이 없다는 것은 **검색된 기록이 그것을 적지 않았다**는 뜻이지 그 팔이 그 족과 무관하다는 증명이 아니다. 공유가 한 종뿐인 족을 두고 '0 이다' 라고 쓰면 과장이다":
 "A gene family being absent from an arm means **the retrieved records "
 "do not mention it**, not that the arm has nothing to do with that "
 "family. Writing that a family with one shared member is at zero is "
 "an overstatement.",

 "이것은 **보고 빈도의 차이이지 발생률의 차이가 아니다.** 자발보고에는 분모가 없다. 그리고 연령대별로 처방되는 약도, 보고하는 사람도, 적응증도 다르다 - 소아 보고가 더 자주 호흡 억제를 적는 데에는 소아에게 보고가 더 선별적으로 올라간다는 사정이 섞여 있을 수 있다":
 "This is **a difference in reporting frequency, not in incidence.** "
 "Spontaneous reports have no denominator. The drugs prescribed, the "
 "people who report, and the indications all differ by age band: that "
 "reports about children mention respiratory depression more often may "
 "partly reflect reporting about children being more selective.",

 "한 행은 한 데이터베이스의 한 주장이지 서로 다른 사실 하나가 아니다. 행 수가 많다는 것은 자료가 많다는 뜻이지 근거가 강하다는 뜻이 아니다":
 "A row is one database's assertion, not one independent fact. A large "
 "row count means a large amount of material, not strong evidence.",

 "**판본을 적는 것은 재현을 위해서이지 목록이 최신이라는 뜻이 아니다.** INCB 는 판본마다 물질을 더하고 뺀다. 그리고 이 32 종은 판본 전체가 아니라 수업 자료가 골라 둔 부분집합이고, 국제 통제 목록은 대한민국 현행 마약류 목록과 같지 않다":
 "**The edition is recorded for reproducibility, not as a claim that "
 "the list is current.** INCB adds and removes substances with each "
 "edition. These 32 substances are a subset selected by the course "
 "material rather than the whole of either list, and the international "
 "control lists are not the same as any one country's own schedules.",

 "**지문 설정이 답을 바꾼다.** 반지름과 비트 수를 달리 잡으면 같은 두 분자의 유사도가 달라지므로, 이 수치는 이 설정 아래에서만 비교 가능하다. 그리고 구조 유사도는 작용의 유사성이 아니다 - 지문이 닮았다는 것은 부분구조가 겹친다는 뜻이다":
 "**The fingerprint settings change the answer.** A different radius "
 "or bit length gives the same two molecules a different similarity, "
 "so these values are comparable only under this setting. Structural "
 "similarity is also not similarity of action: a fingerprint match "
 "means overlapping substructures, nothing more.",

 "**이것은 정신질환 신호를 반박하는 것이 아니라 비교 기준을 바꾸라는 뜻이다.** 대조어가 함께 오르는 것은 이 격자의 보고가 FAERS 전체보다 전반적으로 많이 적힌다는 뜻이고, 그래서 이 연구는 대조 범위를 넘는 항목만 특이한 것으로 다룬다. 대조어 10 개는 결과를 보기 전에 골랐지만 10 개는 적은 수이고, '임상적으로 무관' 하다는 판단 자체가 분석자의 것이다":
 "**This does not refute the psychiatric signal; it changes the "
 "comparator the signal must be read against.** Control terms rising "
 "too means reports about this grid are written up more fully than "
 "FAERS as a whole, which is why this project treats only the terms "
 "above the entire control range as specific. The ten control terms "
 "were chosen before the result was seen, but ten is a small number, "
 "and judging them clinically unrelated was the analyst's own call.",

 "이 열 곳은 **증거표에 증거를 싣지 않는다** - 20개 외부 DB 와 40개 접근 경로는 증거를 싣는 DB 의 수이고 이 열 곳은 거기 들어가지 않는다. 등록 기록과 주석과 풀린 구조는 측정이 아니고, 이름이나 검색어로 맞춘 건수는 총계가 아니라 한계값이다. SIDER 4.1 은 2015년 배포본이라 2016년 오피오이드-벤조디아제핀 박스경고 이후가 반영돼 있지 않다":
 "These ten carry no evidence into the evidence table: the 20 external "
 "databases and 40 access routes are the count of databases that do "
 "carry it, and these ten are not among them. A registration, an "
 "annotation and a solved structure are not measurements, and a count "
 "matched by name or by search term is a bound rather than a total. "
 "SIDER 4.1 is the 2015 distribution, so it predates the 2016 "
 "opioid-benzodiazepine boxed warning.",

    '**일치한다는 것과 같은 물질이라는 것은 다르다.** CAS 로 맞춘 것은 이름으로 맞춘 것보다 강하지만, 염·수화물·입체이성질체를 가르지 않는다. 미확정이 한 건도 없다는 것은 이 32 종에 모호한 것이 없었다는 뜻이지 검토가 엄격했다는 증거가 아니다. 그리고 조회일이 32 중 5 행에만 있는 것은 과제가 요구한 항목에 미달한 것이다. 채워 넣지 말고 빠졌다고 적어라':
        'Matching is not identity. A CAS match is stronger than a name match, but it does not separate a salt, a hydrate or a stereoisomer. That no link was left undetermined means nothing in these 32 was ambiguous; it is not evidence that the review was strict. And a retrieval date on 5 of 32 rows falls short of what the course asked for, which is stated here rather than filled in.',

 '**이 최대값은 두 팔이 함께 측정된 정도가 아니라 두 팔이 함께 주석된 정도다.** 어느 쌍이 유전자를 많이 공유한다는 것은 두 물질이 같은 유전자에 대해 각각 기록을 가졌다는 뜻이지 누가 둘을 한 실험에 넣었다는 뜻이 아니다. 가장 어두운 칸은 양쪽이 잘 주석된 자리이지 상호작용이 측정된 자리가 아니다. 신경독성 참조 집합으로 좁힌 수는 이보다 작으므로 두 수를 섞어 쓰면 안 된다':
 'This maximum measures how far the two arms are annotated together, not how far they were measured together. A pair sharing many genes means each substance carries a record against the same gene; it does not mean anyone put the two into one experiment. The darkest cells are where both sides are well annotated, not where an interaction was measured. The count restricted to the neurotoxicity reference set is smaller, and the two must not be mixed.',

 '**이 수는 공유된 핵심사건의 수가 아니라 핵심사건을 공유하는 AOP 쌍의 수다.** 서로 다른 핵심사건은 그보다 훨씬 적고 한 핵심사건이 여러 쌍을 잇는다. 그리고 AOP 는 큐레이터가 문헌에서 엮어 둔 경로이므로, 핵심사건을 공유한다는 것은 두 물질을 함께 측정했다는 뜻이 아니라 둘이 같은 사건에 대해 각각 주석되었다는 뜻이다':
 'This is a count of pathway pairs that share a key event, not a count of shared key events. The distinct key events are far fewer, and one key event links several pairs. An adverse-outcome pathway is a route curators assembled from the literature, so sharing a key event does not mean the two substances were measured together; it means each was annotated against the same event.',

 "**활성 비율은 체외 assay 의 판정 비율이지 몸 안의 억제가 아니고, 여기 쓰인 농도는 사람의 용량이 아니다.** 공유 표적에서 비율이 떨어진다는 것은 공유 표적이 중요하지 않다는 증명이 아니라 두 팔이 만나는 표적이 약물 쪽에서 많이 선별되지 않았다는 뜻이다. 오피오이드의 공유 표적 결과는 몇 건뿐이라 신뢰구간이 0 에서 크게 벌어지므로, 그 비율이 0 인 것을 '활성 없음' 으로 읽으면 안 된다":
 'An active share is the proportion of in vitro assay calls, not inhibition in the body, and the concentrations behind it are not human doses. The share falling at the shared targets does not prove the shared targets are unimportant; it means the targets where the two arms meet were not often screened on the drug side. The opioid arm has only a handful of shared-target results, so its confidence interval runs from zero far upward, and a share of zero must not be read as no activity.',

 "**중복을 지운 수를 '사실의 수' 로 읽으면 안 된다.** 같은 유전자를 세 데이터베이스가 적으면 삼중 기록이지 세 가지 사실이 아니고, 중복을 지운 뒤의 수도 여전히 데이터베이스의 주장 수이지 독립적으로 확인된 사실의 수가 아니다":
 'A deduplicated count must not be read as a count of facts. Three databases recording the same gene is a triple record, not three facts, and the count after deduplication is still a count of what databases assert, not of what was independently confirmed.',

 '**행 수는 근거의 무게가 아니다.** A 등급이 한 관계 유형에 몰려 있다는 것은 그 유형을 공급한 데이터베이스가 규제기관이 인정하는 연관을 많이 적었다는 뜻이지 그 유형의 주장이 더 참이라는 뜻이 아니다. 등급은 주장의 종류를 가리키는 꼬리표이므로 세 등급을 합쳐 하나의 근거량으로 세면 안 된다':
 "A count of rows is not weight of evidence. Grade A massing in one relation type means the database that supplied that type recorded many associations a regulator recognises; it does not mean that type's assertions are more true. A grade is a label for the kind of claim, so the three grades must not be summed into one quantity of evidence.",

 '**중앙값의 차이는 특이성의 증명이 아니다.** 대조어의 중앙값이 1 이 아니라는 것은 이 격자의 보고 자체가 FAERS 전체보다 많이 적힌다는 뜻이므로, 비교 기준은 1 이 아니라 대조 분포다. 대조 범위를 넘는 항목만 특이한 것으로 다루고 나머지를 신호로 적으면 안 된다. ROR 은 위험비가 아니며 적응증 혼재가 그대로 들어 있다':
 "A difference in medians is not proof of specificity. The control median being above one means this grid's reports are written up more often than FAERS as a whole, so the comparator is the control distribution and not one. Only the terms that exceed the control range are treated as specific; the rest must not be written as signals. A reporting odds ratio is not a risk ratio, and confounding by indication is carried through unchanged.",

 '**이것은 임상 예측 모형이 아니다.** 결과 변수는 자발보고가 호흡 억제를 적었는가이지 환자가 호흡 억제를 겪었는가가 아니므로, 성능의 일부는 보고서의 완결성에서 온다. 노출 분모·용량·적응증·결과 확인이 모두 없다. 분할은 접수 연도로 했다 - 한 사례의 개정본이 사례 번호를 공유해 무작위 분할이면 훈련과 검정으로 새기 때문이다. 어떤 개인의 투약 결정에도 쓸 수 없다':
 "This is not a clinical prediction model. The outcome is whether a spontaneous report mentions respiratory depression, not whether the patient suffered it, so part of the skill comes from report completeness. There is no exposure denominator, no dose, no indication and no outcome ascertainment. The split is by receive year, because revisions of one case share a case id and a random split would leak them across train and test. It must not be used for any individual's medication decision.",
}
