# 데이터마이닝 기말 프로젝트 설계서 (국문 작업용)

작성 시작: 2026-12-01 · 상태: **설계 확정 전 초안 v0.1**
보고서(report/)만 영문. 이 문서와 skill·data·experiment는 국문 허용.

---

## 0. 한 줄 요약

> **코데인(마약)과 디아제팜(향정신)이 같은 부작용 — 호흡 억제 — 에 함께 관여할 가능성을,
> FDA 공식 표·라벨과 공개 데이터베이스를 식별자로 연결해 어디까지 설명할 수 있는가.**

---

## 1. 연구 질문과 AO 고정

### 1-1. AO (설명 대상 부작용) = **호흡 억제 (respiratory depression)**

AO를 하나로 좁히는 이유: "신경독성" 전체를 대상으로 하면 공통 유전자가 수천 개가 되어
두 물질이 아무 관계 없이도 "공통점"이 생긴다. AO를 하나로 고정하면 판단 기준이
"그 부작용으로 가는 경로의 **같은 사건**에 두 물질이 모두 연결되는가"로 명확해진다.

이 AO를 고른 결정적 이유: **FDA 공식 문서가 직접 이 부작용을 명명**한다.
- FDA Table of Pharmacogenetic Associations, Section 1, Codeine × CYP2D6 ultrarapid metabolizers:
  *"Results in higher systemic active metabolite concentrations and higher adverse reaction risk
  (life-threatening respiratory depression and death). Codeine is contraindicated in children
  under 12 years of age."* (페이지 표기 current as of 2026-09-10)
- FDA 2016 class-wide Boxed Warning: 오피오이드 + 벤조디아제핀 병용 시 심한 졸림·호흡 억제·사망

즉 AOP-Wiki에 해당 AOP가 없더라도 AO의 정의와 근거가 공신력 자료로 고정된다.
AOP-Wiki는 "해당 AO의 AOP 존재 여부"를 확인하고 **없으면 gap으로 기록**한다.

### 1-2. 연구 질문 (보고서 1쪽에 그대로 들어갈 문장)

1. 두 물질은 호흡 억제로 가는 경로에서 **어떤 노드를 공유**하는가?
2. 그 공유가 **상승·상가·길항** 중 무엇에 더 가까운가? (사람 보고 데이터로 시도)
3. 그 위험은 **사람마다 어떻게 달라지는가**? (CYP2D6 / CYP2C19 표현형)
4. 그 위험은 **정신질환 맥락에서 달라지는가**?

### 1-3. 가설 (입증이 아니라 시험 우선순위 가설)

- H1 (약동학): 두 물질은 **CYP3A4를 공유 기질 노드**로 가지며, 각자 별도로
  CYP2D6(코데인) / CYP2C19(디아제팜)에 의존한다 → 대사 경합 및 표현형 의존적 노출 변화.
- H2 (약력학): 두 물질은 서로 다른 수용체(MOR / GABA-A)를 통해 **같은 하류 결과(호흡 구동 감소)**
  로 수렴한다 → 공통 노드는 수용체가 아니라 **결과(AO)와 그 직전 사건**이다.
- H3 (개인차): CYP2D6 ultrarapid + CYP2C19 poor 조합 하위군에서 위험이 가장 크다.
- H4 (정신질환): 정신질환 적응증 보고 하위군에서 병용 보고의 중증도 비율이 더 높다.

---

## 2. 대상 물질 — 정체성 고정 (근거표 0행)

제공된 출발 데이터셋 `sample/INCB_PubChem_대조표.xlsx` 에서 가져온 값. 조회일 기록 필수.

| 역할 | 물질 | 목록 | 스케줄 | IDS 코드 | PubChem CID | 확인 상태 |
|---|---|---|---|---|---|---|
| A (마약) | **CODEINE** | Yellow List 65판 | Schedule II | NC 005 | 5284371 | 워크북 등재 |
| B (향정신) | **DIAZEPAM** | Green List 36판 | Schedule IV | PD 006 | 3016 | 워크북 등재 |

비교·대조용 보조 물질 (후보 순위 비교 그림에 필요):
OXYCODONE (NO 002, CID 5284603), MORPHINE (NM 009, CID 5288826),
FENTANYL (NF 001, CID 3345), METHADONE (NM 002, CID 4095),
ALPRAZOLAM (PA 004, CID 2118), MIDAZOLAM (PM 016), LORAZEPAM (PL 004),
CLONAZEPAM (PC 005), PHENOBARBITAL (PP 008), ZOLPIDEM (PZ 002)

→ 즉 **쌍 1개만 분석하지 않고, 오피오이드 N × 벤조디아제핀계 M 격자 전체에 점수를 매긴 뒤
코데인 × 디아제팜이 왜 상위로 올라오는지 보여주는 구조**로 간다. (배점 2·3번에 유리)

### 2-1. 선정 근거 — 데이터 풍부도 실측 (2026-12-01 확인)

| 물질 | PubChem assay AID 수 | ChEMBL activity 수 | iLINCS signature | FDA 라벨 boxed_warning / drug_interactions | FDA PGx 표 등재 |
|---|---|---|---|---|---|
| DIAZEPAM | **2,686** | **3,784** | **23** | 88 / 47 | Section 3 (CYP2C19 PM) |
| ALPRAZOLAM | 940 | 918 | 11 | 76 / 80 | 없음 |
| CODEINE | **815** | 0 * | 0 | 79 / 47 | **Section 1 + 2 (CYP2D6)** |
| OXYCODONE | 216 | 215 | 0 | **160 / 131** | 없음 |
| FENTANYL | — | 0 * | 0 | 13 / 13 | 없음 |

\* ChEMBL ID 해석 실패 가능성 — 재확인 필요 항목 (아래 §9 TODO)

**오피오이드는 iLINCS signature가 전부 0건** → 강의가 기록한 "마약류 LINCS 공백"과 일치.
gap으로 기록하고, 전사체 축은 디아제팜(23건)으로만 수행한다.

---

## 3. 데이터셋 설계 — 3층 구조

양질의 데이터셋 구축이 이 과제의 최우선 산출물. 층마다 `data/` 안에 CSV로 저장하고
수집 스크립트·조회일·원본 URL·행 수를 함께 남긴다.

### 층 1 — 정체성 (identity)
| 파일 | 내용 | 출처 | 상태 |
|---|---|---|---|
| `data/01_incb_targets.csv` | 대상 물질의 IDS 코드·스케줄·CAS·CID·SMILES·InChIKey·원본 PDF 페이지 | `sample/INCB_PubChem_대조표.xlsx` | 보유 |
| `data/01_incb_fulllist.csv` | Yellow 197행 + Green 176행 전체 (분모 보고용) | 동일 | 보유 |

규칙: 행 수는 고유 화합물 수가 아니다(스케줄 중복·식물·혼합물·CPS 통계코드 포함).
분모를 쓸 때 반드시 명시.

### 층 2 — 공신력 기관 표 (문헌 표 → 데이터셋)  ★ 이 과제의 차별 포인트
| 파일 | 내용 | 출처 | 접근 검증 |
|---|---|---|---|
| `data/02_fda_pgx_associations.csv` | 약물 × 유전자 × 하위군 × 설명, 섹션(1/2/3) 라벨 포함, 약 158행 | FDA Table of Pharmacogenetic Associations (2026-09-10) | HTML 표, **다운로드 파일 없음** → 표 추출 필요 |
| `data/02_fda_ddi_index.csv` | CYP isoform × index 기질 / strong·moderate 억제제 / 유도제 (표 1-1~3-2) | FDA Drug Development and Drug Interactions (2023-06-05) | HTML 표, 다운로드 파일 없음 |
| `data/02_fda_label_sections.csv` | 물질 × 라벨 섹션(boxed_warning, drug_interactions, clinical_pharmacology, use_in_specific_populations, overdosage) 전문 | openFDA `/drug/label.json` | **검증 완료** (oxycodone boxed_warning 4,767자) |
| `data/02_fda_label_tables.csv` | 라벨 안의 **구조화된 표** (`drug_interactions_table`, `clinical_pharmacology_table`) | 동일 | **검증 완료** (섹션 존재 확인) |
| `data/02_cdc_mme.csv` | 오피오이드 × morphine milligram equivalent 환산 계수 | CDC Opioid Prescribing Guideline | 미확인 |
| `data/02_benzo_dme.csv` | 벤조디아제핀 × diazepam 등가용량 | 공신력 가이드라인/문헌 (출처 명기) | 미확인 |
| `data/02_cyp_allele_freq.csv` | CYP2D6·CYP2C19 × 집단 × 표현형 빈도 | CPIC / ClinPGx | 부분 확인 |

**FDA DDI 표의 역할 주의:** 이 표는 *index 약물*만 싣는다. 코데인·디아제팜·옥시코돈·알프라졸람은
이 표에 없다. CYP3A 민감 기질은 midazolam·triazolam, CYP2C19 강력 억제제는 fluvoxamine,
CYP2D6 강력 억제제는 fluoxetine·paroxetine. 따라서 이 표는 **분류 틀과 기준 약물**을 제공하고,
우리 약물의 CYP 역할은 라벨 + PubChem assay + CTD에서 가져와 연결한다.

### 층 3 — 사람 데이터 (FAERS)
| 파일 | 내용 | 출처 | 접근 검증 |
|---|---|---|---|
| `data/03_faers_pair_counts.csv` | 물질 쌍 × 병용 보고 수 (오피오이드 N × 벤조 M 격자) | openFDA `/drug/event.json` | **검증 완료** |
| `data/03_faers_reaction_counts.csv` | 쌍 × 반응 용어(Respiratory depression / arrest / Seizure / Somnolence / Coma / Death) × 보고 수 | 동일 | **검증 완료** |
| `data/03_faers_reports.parquet` | 개별 보고 레코드 (개인차 분석용) | 동일 | **검증 완료** |

FAERS 레코드에서 쓸 수 있는 필드 (실측):
`patient.patientonsetage`, `patient.patientsex`, `patient.drug[].drugindication`,
`drugstructuredosagenumb/unit`, `drugdosagetext`, `drugadministrationroute`, `actiondrug`,
`patient.reaction[].reactionmeddrapt`, `reactionoutcome`, `serious`, `primarysourcecountry`,
`occurcountry`, `reporttype`, 그리고 한 보고의 약물 개수(병용약물 수 공변량).

**`patientweight`는 결측이 많다** → 체중 기반 allometry는 직접 적용 불가. 한계로 기록.

### 층 4 (보강) — 기전 데이터베이스
| 파일 | 내용 | 접근 검증 |
|---|---|---|
| `data/04_pubchem_assays.csv` | 물질 × AID × 타깃 × 종 × endpoint × 값 × 단위 × outcome | PUG REST, 검증 완료 |
| `data/04_chembl_activities.csv` | 물질 × assay × 타깃 × 종 × type/relation/value/units × confidence | ChEMBL API, 검증 완료 |
| `data/04_ctd_chem_gene.csv` | 물질 × 유전자 × action 문장 × 종 × PMID | **batchQuery HTML 반환 → 벌크 다운로드로 전환 필요** |
| `data/04_string_edges.csv` | 단백질 쌍 × 채널별 점수 × combined, full/physical 구분 | STRING API, 검증 완료 |
| `data/04_kegg_pathways.csv` | 유전자 × pathway ID, 화합물 × pathway 유무 | KEGG REST, 검증 완료 |
| `data/04_reactome_reactions.csv` | reaction stable ID × input/output/catalyst × PMID × 상위 pathway | ContentService, 검증 완료 |
| `data/04_clinpgx_annotations.csv` | 유전자 × 약물 × 임상 주석 × 근거 등급 | `api.clinpgx.org/v1` **페이징 파라미터 수정 필요** |
| `data/04_clinicaltrials.csv` | NCT ID × 조건 × 설계 × 적격성 × primary outcome × hasResults | ClinicalTrials v2, 검증 완료 (alprazolam 109건) |
| `data/04_uniprot_proteins.csv` | accession × 유전자 × 종 × 기능 × review status | 미확인 |
| `data/04_geo_psych.csv` | GSE208338 / GSE251778 의 타깃 유전자 발현 | GEOparse 보유 |

### 접근 검증 현황 요약 (2026-12-01)

| 소스 | 상태 | 비고 |
|---|---|---|
| openFDA `/drug/event` (FAERS) | ✅ | 단일·병용·반응별 건수 모두 집계됨 |
| openFDA `/drug/label` | ✅ | 섹션 + `*_table` 구조화 표 존재 |
| ClinicalTrials.gov API v2 | ✅ | `totalCount` 반환 |
| STRING API | ✅ | 채널 점수 TSV |
| KEGG REST | ✅ | `rest.kegg.jp/get/hsa:1576` |
| Reactome ContentService | ✅ | search/query |
| PubChem PUG REST | ✅ | CID·AID 목록 |
| ChEMBL API | ✅ | molecule search → activity count |
| pdfplumber PDF 표 추출 | ✅ | `vertical_strategy='text', horizontal_strategy='lines'` |
| FDA 표 HTML | ⚠️ | 페이지는 읽히지만 일반 스크립트 요청은 차단됨. 전용 fetch 경로 사용. 봇 차단 우회 금지 |
| ClinPGx API | ⚠️ | `/v1/data/chemical?name=` 동작. 페이징 파라미터(`_size` 아님) 수정 필요 |
| CTD batchQuery | ❌ | HTML 반환. `ctdbase.org/downloads` 벌크 파일로 전환 |
| AOP-Wiki 검색 | ❌ | 질의 파라미터 오류(모든 키워드가 같은 25개 반환). 재작성 필요 |

---

## 4. 근거표 스키마 (evidence row)

한 행 = 하나의 주장. 같은 두 노드라도 관계가 다르면 행을 나눈다.
`pipeline/evidence_table.csv`

| 컬럼 | 설명 | 예 |
|---|---|---|
| `claim_id` | 고유 ID | `E-001` |
| `source_db` | 출처 DB/기관 | `FDA_PGx_table` |
| `source_record_id` | 원본 레코드 ID (없으면 작성 중단) | `Section1 / Codeine / CYP2D6` |
| `source_url` | 추적 가능한 URL | ... |
| `retrieved_date` | 조회일 | `2026-12-01` |
| `source_version` | 판·릴리스 | `current as of 2026-09-10` |
| `node_from` | 시작 노드 (타입 접두사) | `CHEM:CODEINE(CID 5284371)` |
| `relation` | typed relation | `pgx_risk_in`, `assay_hit_on`, `member_of`, `metabolized_by`, `reported_with` |
| `node_to` | 도착 노드 | `GENE:CYP2D6(1565)` |
| `direction` | 방향 있음/없음 | `directed` |
| `species` | 레코드가 기록한 종 | `Homo sapiens` |
| `measure` | endpoint·지표 | `AC50`, `ROR`, `papers`, `n_reports` |
| `value` / `unit` / `relation_op` | 값·단위·부등호 | `0.5012` / `µM` / `=` |
| `evidence_type` | 측정 / 큐레이션 문헌 / 규제문서 / 예측 | `regulatory` |
| `evidence_grade` | 높음/보통/낮음 또는 섹션 등급 | `FDA Section 1` |
| `observed_or_inferred` | 관측(실선) / 추론(점선) | `observed` |
| `limitation` | 이 행 하나의 한계 1문장 | ... |
| `exclusion_reason` | 제외했다면 이유 | |

노드 ID 규칙: `CHEM:<name>(CID n)` / `GENE:<symbol>(GeneID n)` / `PROT:<UniProt>` /
`PATH:<KEGG|R-HSA>` / `EVENT:<AOP KE id>` / `AO:<name>` / `DIS:<MeSH>` / `VAR:<표현형>`

조인 키 (w8-2 규칙 그대로): **숫자 GeneID**. 모든 조인에서 종을 확인한다.
심볼 일치는 오솔로그 매핑이 아니다.

---

## 5. 혼합독성 예측 방법 (여러 방법을 시도하고 비교)

강의 기본 지표는 "공통 노드 연결 수" 하나이고, 상승·상가·길항 분류는
"현재 DB만으로는 어렵다"고 선을 그었다. 여기를 넘는 것이 차별 포인트.

| ID | 방법 | 입력 | 출력 | 한계 |
|---|---|---|---|---|
| **M1** | 공통 노드 수 (강의 기본) | 근거표 | 쌍별 공통 노드 개수 | 노드 수가 많은 약물에 유리(편향) |
| **M2** | 가중 중첩 지수 | 타깃 집합 A·B + 근거 유형 가중치 | Jaccard / overlap 계수 | 가중치가 임의적 → 민감도 분석 필요 |
| **M3** | **CYP 경합 지수** | FDA DDI 표 분류 틀 + 라벨 + PubChem/ChEMBL CYP assay | isoform별 (기질 × 억제제) 점수 합 | 대사 분율 추정치가 없으면 순서 척도에 머무름 |
| **M4** | **FAERS 상호작용 신호** ★ | 층 3 보고 집계 | ROR·PRR, 그리고 상가 모델 초과분(Ω 유형 지표) | 자발보고 → 발생률 아님. 보고 편향·교란·중복 |
| **M5** | **네트워크 근접성** | STRING 네트워크 + 두 타깃 집합 | 분리도 S_AB (<0이면 모듈 중첩) | 기능 연관 ≠ 결합. 네트워크 편향 |
| **M6** | 전사체 수렴 | iLINCS signature | concordance | 오피오이드 커버리지 0 → 반쪽 |
| **M7** | PK 노출 변화 | FDA 심사보고서 DDI 표(AUC·Cmax 비) + 필요시 figure 디지타이징 | 억제 시 노출 배수 | 조합 자체의 시험이 아니라 단일 억제제 연구의 외삽 |

**M4가 유형 분류(상승/상가/길항)를 실제로 시도할 수 있는 유일한 경로다.**
A 단독 / B 단독 / A+B 병용의 보고 비율을 비교해 상가 모델 기대값 초과를 본다
= Bliss 독립 기대값의 역학 버전. 약물감시 문헌의 표준 접근을 인용하되,
"신호 탐지이지 인과 추정이 아니다"를 반드시 명시.

### 핵심 산출물
**서로 독립적인 4개 방법(M1, M3, M4, M5)으로 오피오이드 × 벤조 격자의 쌍 순위를 각각 매기고,
순위가 일치하는지 보여주는 그림 1장.** 일치하면 가장 강한 논거, 불일치하면 그 자체가 고찰거리.

---

## 6. 정신질환 연관성 분석 (추가점수)

수업 정의: 정신질환을 **네트워크 노드로 추가해 공통 노드 수에 반영**한다.
소스는 CTD 질환문헌 + ClinicalTrials.gov 연구조건. 두 축으로 수행.

**(i) 기전 축** — 우리 유전자·물질이 정신질환과도 연결되는가
- CTD chemical–disease / gene–disease × 정신질환 MeSH
  (Schizophrenia D012559, Depressive Disorder D003866, Anxiety Disorders D001008,
  Substance-Related Disorders D019966)
- GEO: GSE208338 (인간 뇌 microarray, SCZ 68 · BD 15 · MDD 24 · 대조 62),
  GSE251778 (인간 혈액 RNA-seq, MDD 80 · 대조 89) 에서 타깃 유전자 발현 차이 확인
  → microarray 신호와 RNA-seq count는 분석 워크플로가 다르다 (혼용 금지)
- ClinicalTrials v2: intervention = codeine / diazepam, condition = 정신질환 → 등록 연구 집계

**(ii) 역학 축** — 정신질환 환자에서 이 조합의 위험이 더 큰가  ← 더 분석다움
- FAERS `drugindication` 으로 정신질환 적응증 보고 / 비정신질환 보고 층화
- 같은 쌍의 ROR을 층별로 계산 → 차이가 있으면 **효과 수정(effect modification)**
- 한계: 적응증 필드 결측, 보고 편향, 적응증 혼재

산출: 그림 1장 + 표 1장으로 제한 (분량 통제).

---

## 7. 개인별 부작용 차이 분석 (추가점수)

| 축 | 방법 | 데이터 | 상태 |
|---|---|---|---|
| **유전** | FDA PGx 표 Section 등급 × CYP2D6(코데인) / CYP2C19(디아제팜) 표현형, 집단별 대립유전자 빈도로 위험 하위군 비율 추산 | `data/02_fda_pgx_associations.csv` + `02_cyp_allele_freq.csv` | 1차 근거 확보 |
| **인구학** | 성별·연령 층별 분포 + 중증 결과 비율 | FAERS | 가능 |
| **공변량 보정** | **중대 결과(사망·입원) 여부 ~ 성별 + 연령 + 병용약물 수 + 투여경로 + (가능시 용량/MME)** 로지스틱 회귀 → 보정 오즈비 | FAERS + statsmodels | 가능 |
| **체중/allometry** | 청소율 ∝ 체중^0.75, 분포용적 ∝ 체중^1.0 — **체중 공변량의 근거와 소아·저체중 층화 정당화로만 인용** | `patientweight` 결측 과다 | 직접 적용 불가, 한계 기록 |
| (탐색) | `primarysourcecountry` × 집단별 CYP2D6 UM 빈도 생태학적 비교 | FAERS + 빈도표 | **생태학적 오류 위험 — 탐색적으로만, 한계 명시 필수** |

**중요한 해석 제약:** FAERS에는 분모(노출자 수)가 없다. 따라서
"부작용 발생률" 또는 "발생 예측"은 불가하며, **"보고된 사례 중 중대 결과의 비율과
그 연관성"** 으로만 서술한다.

산출: 그림 1장 + 표 1장.

---

## 8. 보고서 설계 (영문, 20쪽 이하 — 목표 12쪽)

동점 시 더 짧은 보고서가 유리. 글을 줄이고 그림·표로 전달.

### 필수 내용 5가지 (빠지면 감점)
1. 사용한 DB에서 추출한 정보 설명 — **표 1장** (DB · 질문 · 추출 레코드 수)
2. 서로 다른 데이터를 연결한 방법 — **연결 지도 그림** (식별자·조건 표기)
3. 최종 조합과 상호작용이 높은 이유 — 공통 노드 연결 + 근거 + 한계
4. DB 밖 논문·공신력 기관 자료 — 출처 필수 (블로그·출처 불명 금지)
5. 영문 작성

### 그림 목록 (6장 고정)
| # | 제목(주장형) | 유형 | 데이터 |
|---|---|---|---|
| F1 | 어느 DB가 어떤 질문에 답했는가 | 상태 매트릭스 (물질 × DB, 코드 `n`/`0`/`ID?`/`WAIT`) | 층1–4 전체 |
| F2 | 두 물질은 대사 노드에서 만난다 | 연결 지도(실선 관측 / 점선 추론), 선마다 식별자 | 근거표 |
| F3 | 네 가지 방법이 같은 조합을 상위로 뽑는가 | 격자 순위 비교 (M1·M3·M4·M5) | 방법별 점수 |
| F4 | 병용 보고는 상가 기대값을 넘는가 | FAERS 신호 (관측 vs 기대, 신뢰구간) | 층3 |
| F5 | 위험은 사람마다 다르다 | 표현형·연령·성별 층별 + 보정 오즈비 forest | 층2+3 |
| F6 | 정신질환 맥락에서 달라지는가 | 적응증 층화 ROR + 질환 노드 추가 네트워크 | 층3 + CTD |

### 그림 규약 (w4-2 규약 그대로 skill에 박아넣음)
1. 제목 = 주장형 한 문장(볼드)
2. 제목 아래 한 줄 scope 부제 (DB 버전 + 검색 방식 + 범위)
3. 그림 번호는 플롯 왼쪽에 별도 텍스트
4. 플롯 아래 **텍스트 기호 범례**: `0 = no record in this retrieval` / `ID? = identity unresolved` /
   `* = assay described, numeric absent` / `WAIT = download pending`
5. 그 아래 볼드 1줄 take-home message
6. 작은 글씨 caveat (집계 규칙·종·조직)
7. 맨 아래 provenance 푸터 (조회일 + 소스 표 참조)
8. **결측을 숨기지 않는다** — 빈칸 대신 이유 코드
9. 분모를 항상 표기 (measured n / total n)
10. 전체 행은 본문에서 자르지 말고 appendix에 전수 수록

### 표 목록 (4장)
T1 DB·질문·추출 레코드 수 / T2 근거표 발췌(대표 행) /
T3 시도·실수·배운 점·개선 결과 요약 / T4 주장 한계 (Observed / Can conclude / Still unknown)

### 섹션별 쪽 상한
Intro 1 · Data & Methods 3 · Results 5 · Discussion 2 · Limitations 1 · References 1 = **13쪽 이내**

---

## 9. 폴더 구조와 산출 파일

```
final/
  00_DESIGN_KO.md            이 문서
  README.md                  (영문) 재현 절차 — 채점자가 링크만 받고 따라올 수 있게
  requirements.txt   추가 설치 패키지 기록
  data/                      DB·기관 표 추출본 (CSV/Parquet) + 각 파일의 수집 메타
    _manifest.csv            파일명 · 출처 URL · 조회일 · 행 수 · 스크립트 · 해시
  pipeline/
    tools/                   수집·정규화 공용 코드
      fetch_openfda.py  fetch_pubchem.py  fetch_chembl.py  fetch_string.py
      fetch_kegg.py     fetch_reactome.py fetch_clinicaltrials.py
      extract_fda_tables.py   (HTML 표 → CSV)
      extract_pdf_tables.py   (pdfplumber, text/lines 전략)
      digitize.py             (figure 좌표 → 데이터, 축 보정 3점)
    01_build_identity.py
    02_build_regulatory_tables.py
    03_build_faers.py
    04_build_mechanism.py
    05_evidence_table.py
    06_methods_m1_m5.py
    07_faers_signal.py        (M4: ROR + 상가 초과)
    08_individual_difference.py
    09_psychiatric_context.py
    10_figures.py             (F1–F6, matplotlib)
    evidence_table.csv
    attempts_log.md           시도 · 실수 · 배운 점 · 개선 결과
  skill/
    neuro-mixture-toxicity-report/SKILL.md  Solar Pro4가 읽는 보고서 작성 지침
    neuro-mixture-toxicity-report/scripts/  반복 실행 코드(선택)
  report/
    final_report.docx|pdf     영문, 20쪽 이하
```

### TODO (접근 수정 필요)
- [ ] FDA PGx 표 158행 전체를 CSV로 확보 (전용 fetch 경로. 봇 차단 우회 금지)
- [ ] FDA DDI 표 1-1~3-2 전체를 CSV로 확보
- [ ] CTD → `ctdbase.org/downloads` 벌크 파일 경로로 전환
- [ ] ClinPGx 페이징 파라미터 확인 (`_size` 아님)
- [ ] AOP-Wiki 검색 질의 재작성 → 호흡 억제 관련 AOP 존재 여부 확인, 없으면 gap 기록
- [ ] ChEMBL codeine/fentanyl ID 해석 재확인 (0건이 진짜인지)
- [ ] CDC MME 환산표 · 벤조 등가용량 표 출처 확정
- [ ] CYP2D6/CYP2C19 집단별 빈도표 출처 확정

---

## 10. skill 설계 (배점 4번 = 재현성 20점)

채점자는 **GitHub 링크만** 에이전트에 전달한다. 보고서 문체가 어색하면
보고서 글을 직접 고치는 것이 아니라 **스킬의 프롬프트·코드를 고쳐 다시 생성**한다.

`skill/neuro-mixture-toxicity-report/SKILL.md` 에 반드시 들어갈 규칙:
```
---
name: neuro-mixture-toxicity-report
description: 기말 보고서를 data/ 와 pipeline/ 의 근거로만 작성할 때 사용한다.
---
- 원본 레코드 ID가 없으면 작성을 멈춘다.
- 관측과 추론을 구분한다. 추론은 "candidate" / "hypothesis"로 표기한다.
- 표와 그림마다 pipeline/ 의 생성 파일을 연결한다.
- 필수 내용 5가지를 빠짐없이 쓴다.
- 시도·실수·개선 결과를 표 한 장으로 요약한다.
- 보고서는 영문, 20쪽 이하. 표·그림을 먼저 두고 본문은 해석 1–2문장만 쓴다.
- 섹션마다 쪽 상한을 지킨다 (Intro 1 / Methods 3 / Results 5 / Discussion 2 / Limitations 1).
- 금지 주장 목록(§11)을 위반하는 문장을 쓰지 않는다.
- 분량이 늘면 이 스킬의 규칙을 고친다.
```
재현 판정 기준 (채점자 관점): 같은 조합·비슷한 순위 / 지지·반례 방향 / 핵심 결론 /
필수 내용 5가지 / 20쪽 이하 / 에이전트·모델 버전과 프롬프트 기록.

---

## 11. 금지 주장 목록 (강의 전체에서 수집 — skill에 그대로 넣는다)

**정체성·측정 계층**
- 화합물 페이지가 있다 ≠ assay 결과가 있다
- 이름·심볼 일치 ≠ 구조 동일성, ≠ 오솔로그 매핑
- 구조가 있다 ≠ 우리 물질이 결합한다 / 예측 구조 ≠ 실험 검증
- RNA ≠ 단백질 양 ≠ 효소 활성 ≠ 독성
- "발현 변화"를 "단백질 결합"으로 바꾸지 않는다
- 결합만 측정했다면 "결합"으로 적는다

**값·비교**
- AC50 ≠ IC50 / IC50은 측정된 assay 반응이지 사람 독성 용량이 아니다
- 서로 다른 타깃의 IC50을 한 줄로 순위 매기지 않는다 (같은 isoform·종·계·endpoint·단위일 때만)
- Active = assay call 이지 체내 억제 증거가 아니다
- pIC50 = −log10(M) 은 비교 가능한 맥락 안에서만 유효

**결측·분모**
- `0` / `ID?` / 레코드 없음 ≠ 생물학적 효과 없음
- Inactive ≠ 데이터 없음
- LINCS 978개에 없는 유전자 ≠ 변하지 않았다
- 결측 ≠ 0 (단 CNA의 0 = diploid)
- 행 간 레코드 수를 합산하기 전에 중복 ID 확인, 총계를 함부로 더하지 않는다
- 셀을 0이라 부르기 전에 request status와 pagination 확인

**네트워크·경로**
- STRING combined score는 확률이 아니고 물리적 결합이 아니다 (0.979 vs physical 0.597)
- KEGG pathway membership ≠ 활성화, ≠ 대사 증명
- Reactome candidate ≠ member
- 기능 연관 ≠ 결합 ≠ 화학물질 작용
- 공유 식별자 ≠ 기전, ≠ 상승작용
- AOP는 질문을 제공하지 채워진 측정값을 제공하지 않는다

**조합·인과**
- 공유 경로 ≠ 상승작용. 상승 주장에는 A 단독 · B 단독 · A×B · null 모델이 필요
  - **단, 과제 필수 내용 3번이 "왜 상승작용이 나타날 가능성이 있는지"를 직접 요구한다.**
    금지되는 것은 **입증 주장**("synergy occurs", "A potentiates B")이지 **가능성 논증**이 아니다.
    허용되는 형태: 기전상의 근거(공유 CYP 경로 / 호흡 구동의 서로 다른 지점 억제 /
    보고 수준의 초과 신호)를 제시하고, 각 근거마다 **아직 확인되지 않은 것**을 함께 적는다.
    영문 표현은 "plausible", "consistent with", "would be expected if" 를 쓰고
    "causes", "potentiates", "proves" 는 쓰지 않는다.
- FAERS 신호 = 신호 탐지, 인과·발생률 아님
- 같은 논문을 인용한 DB 두 곳은 독립 실험 두 건이 아니다
- 같은 TCGA의 두 처리판은 독립 코호트가 아니다
- 종·조직이 다르면 비교 자체가 달라진다

**과정**
- 저장된 파일이 증거이고, 에이전트의 최종 메시지는 증거가 아니다
- 실패한 단계는 추측하지 말고 실패로 기록한다
- 서로 다른 연구의 행을 병합하지 않는다
- 추적할 수 없는 근거는 쓰지 않는다

---

## 12. 안전 범위

공개 데이터·문헌만 사용한다. 통제물질의 구매·합성·취급·투여, 자가실험,
독성을 높이는 조합·용량의 탐색이나 실행은 포함하지 않는다.
분석의 목적은 **이상반응 위험의 식별과 예방**이며, 계산 결과는 치료법도 해독제도 아니고
실제 중독 관리나 개인 투약 결정에 사용될 수 없다.
INCB 국제 통제 목록은 대한민국 현행 법령과 동일하지 않다.

---

## 13. 환경 기록 (2026-12-01 확인)

Python 3.12 venv (`.venv`)
pandas 2.3.3 · numpy 2.5.5 · scipy 1.18.1 · statsmodels 0.14.6 · scikit-learn 1.9.1 ·
matplotlib 3.11.2 · seaborn 0.13.2 · networkx 3.7 · requests 2.34.2 ·
PyMuPDF 1.28.2 · **pdfplumber 0.11.11** · lxml 6.1.3 · beautifulsoup4 4.15.0 · **html5lib 1.1** ·
openpyxl 3.1.5 · xlrd 2.0.2 · **pyarrow 26.0.1** · **tabulate 0.10.0** ·
GEOparse 2.0.4 · pydeseq2 0.5.4 · rdkit 2026.9.2 · python-docx 1.2.0 ·
jupyterlab 4.6.6 · openai 2.54.0 · python-dotenv 1.2.4

이번 세션 추가 설치: pdfplumber, html5lib, pyarrow, tabulate

---

## 14. 작업 순서

1. **데이터셋 구축** (최우선) — 층1 → 층2 → 층3 → 층4, 각 단계마다 `_manifest.csv` 갱신
2. 근거표 작성 (`evidence_table.csv`), 관측/추론 구분
3. 방법 M1·M3·M4·M5 구현 및 격자 점수화
4. 개인차 · 정신질환 분석
5. 그림 F1–F6 생성
6. `skill/neuro-mixture-toxicity-report/SKILL.md` 작성 → Solar Pro4로 보고서 생성
7. 재현 시험: 깨끗한 폴더에서 링크만 전달해 결론이 비슷하게 나오는지 확인
8. 분량·필수 내용·금지 주장 점검
