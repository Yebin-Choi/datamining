# -*- coding: utf-8 -*-
"""Build the inputs the skill reads (facts / figures / tables) from the
project's own records.

Why they are generated
----------------------
Written by hand, these files are certain to go stale. That is what happened:
an older facts.json stated "10,704 evidence rows" where the figure is now
68,530, and the study it described was a different one altogether (180
opioid x benzodiazepine pairs). Every number is counted here instead.

Why claim numbers are not used
------------------------------
`claim_id` is assigned by position whenever the register is rebuilt, so adding
or removing a single claim shifts every number after it. Claims from an
earlier generation of the analysis are therefore filtered out by their content
and not by their number. The stable identifier is `claim_hash`, which is
carried into facts.json alongside each fact.
"""

import json
import io
import os
import sys

# A person reads this script's summary. On a cp949 console the Korean
# characters in these lines come out mangled, and the very line that has to be
# checked becomes unreadable. So the script pins its own output to UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import re

import pandas as pd

# The guard column is written in Korean in the register, yet it is a column
# the model writing the report reads. A Korean instruction must not reach an
# English report, so the English rendering is substituted here.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guard_en import GUARD_EN


HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PROJ = os.path.dirname(os.path.dirname(SKILL))
DATA = os.path.join(PROJ, "data")
EXP = os.path.join(PROJ, "experiment")
FIGD = os.path.join(PROJ, "report", "figures")
TABD = os.path.join(PROJ, "report", "tables")
OUT = os.path.join(SKILL, "inputs")

# The earlier generation of the analysis (27 substances, 180 pairs, methods
# M1-M4). These claims are not deleted; they are marked 'superseded'. The
# report does not use them, because they are numbers from a different grid.
# `reference/05_facts_and_guards.md` says the same. They are kept so that the
# record of the work survives, which is not the same as permission for the
# report to mention them.
HANGUL = re.compile("[\uac00-\ud7a3]")

missing_guards = []

SUPERSEDED = re.compile(
    r"180 pairs|27 grid|27 internationally|12 opioids|"
    r"15 benzodiazepines|Kendall|tau-b|"
    # The patterns below catch the earlier generation by its wording rather
    # than by a number. CL010 and CL025 did not match anything in the list
    # above and so were reported as result claims carrying no guard; reading
    # them showed they were about the four ranking methods (M1-M4) of the
    # 180-pair analysis.
    r"the same three thresholds|highest-ranked pairs|"
    r"pharmacovigilance method|mechanistic method|shared-node count|"
    r"ranking method", re.I)

# where_used -> the final section. The register's values mix section numbers
# with topic names, which is why the mapping is spelled out. The register
# assigns the section; this file does not guess at it.
#
# This file used to guess the section from a fragment of the sentence and from
# the name of the source file. It was wrong twice, both times for the same
# reason: a short fragment drags in somebody else's claim, and when one source
# file spans several sections the file rule herds all of them into a single
# section. Neither failure announced itself. Now add() in
# 95_claim_register.py writes the section at every call, and this file only
# reads that value and checks it is a section 02_structure_and_placement.md
# defines. Nothing guessed is nothing to get wrong.

# The sections 02_structure_and_placement.md defines. A value that is not here
# does not pass.
SECTIONS = {"0", "1.1", "1.2", "1.3", "2.1", "2.2", "2.3", "3.1", "3.2",
            "4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "5", "6"}



# Figure placement. (number, section, start of the file name, noun-phrase title)
FIGURES = [
    ("F1", "1.1", "F1_study_overview",
     "Study overview: two substance groups, the gene layer and the outcome"),
    ("F2", "2.1", "F2_coverage_by_database",
     "Records per substance and source database, grouped by substance class"),
    ("F3", "2.2", "F3_identifier_link_map",
     "Identifiers used for each join between data types"),
    ("F4", "2.3", "F4_db_relation_histogram",
     "Record counts per source database by relation type, and by evidence "
     "grade"),
    ("F5", "3.1", "F5_cross_grid",
     "Shared genes per cross pair across the grid, counting genes of any kind; the neurotoxicity reference subset is counted separately in section 4.2"),
    ("F6", "4.2", "F6_convergence_level",
     "Structural similarity by pair type, and gene-family membership by side"),
    ("F7", "4.2", "F7_neuro_targets",
     "Target-set overlap between depressant classes, and records per target"),
    ("F8", "4.3", "F8_cyp_bridge",
     "Records per cytochrome isoform, and per drug by species"),
    ("F9", "4.4", "F9_aop_links",
     "Substance-pathway links per side, and nervous-system share of shared "
     "key events"),
    ("F10", "4.5", "F10_concentration_addition",
     "Activity threshold concentrations per insecticide against the "
     "depressant range, and potency ratios"),
    ("F11", "4.6", "F11_assay_bias",
     "Assay results and active share, all targets against shared targets"),
    ("F12", "4.7", "F12_psych_individual",
     "Reporting odds ratios by reaction, and outcome mention by patient "
     "covariate"),
    # The owner said a table of database scale reads badly. The scale column
    # of T1 and the scale figures in T6 were coming through the body as a
    # string of numbers, so they were moved into a figure instead. Its number
    # is F13, but it is the third figure in document order - caption numbers
    # are reassigned by document order in 70_render_report.py.
    ("F13", "2.1", "F13_database_scale",
     "Database scale: usable records per database, evidence-carrying against "
     "queried-only"),
    # The owner asked for more here: the discussion had many limitations to
    # record but came out far too short, and they wanted another figure drawn
    # into it. This is the only figure that goes in section 5.
    ("F14", "5", "F14_claim_requirements",
     "What a synergy claim requires, and what these data reach"),
]

TABLES = [
    ("T1", "2.1", "T1_data_sources.csv",
     "Source databases, the question each answered and the records each "
     "gave"),
    # T2, the verification checklist, was taken out of the body on 2026-12-21.
    # The owner could not see why the table was there: it is not about the
    # databases and not about data scale either. The verification result is
    # now stated in one sentence in section 2.3, and the table itself remains
    # at report/tables/T2_verification.csv, with the body citing that path.
    ("T3", "3.2", "T3_null_models.csv",
     "Null models, their requirements and their computability here"),
    ("T4", "4.4", "T4_combination_evidence.csv",
     "Evidence for and against the named combination"),
    ("T5", "4.7", "T5_prediction_models.csv",
     "Prediction model performance by feature set"),
    # The owner asked for lists to be turned into tables wherever possible
    # rather than run on as prose. The ten databases that were queried but
    # that the report rests no claim on were being listed in the body as a
    # 192-word run of names. One mark of the grade counts them, and they were
    # in neither T1 nor the evidence table, so the list could not simply be
    # deleted either. It was moved into a table.
    ("T6", "2.1", "T6_queried_no_claim.csv",
     "Databases queried that returned rows the report rests no claim on"),
]


def check_prompt_is_english():
    """Count whether everything the model receives is in English.

    This check used to look only at the sentence and guard columns of
    facts.json. But those two are not all 60_run_solar.py sends the model: it
    hands over seventeen whole files - SKILL.md, the six reference files, the
    four input json files, the five table CSVs and the bibliography. Korean
    left in any one of them means the model is told to write an English report
    and handed Korean along with the instruction, which is exactly what
    happened before the guard translations were added. So the list checked
    here is the same list that is sent.
    """
    import glob as _glob
    hangul = re.compile("[\uac00-\ud7a3]")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proj = os.path.dirname(os.path.dirname(here))
    targets = ([os.path.join(here, "SKILL.md")]
               + sorted(_glob.glob(os.path.join(here, "reference", "*.md")))
               + sorted(_glob.glob(os.path.join(here, "inputs", "*.json")))
               + sorted(_glob.glob(os.path.join(proj, "report", "tables", "*.csv")))
               + [os.path.join(proj, "refs", "bibliography.md")])
    bad = []
    for fp in targets:
        if not os.path.exists(fp):
            continue
        n = len(hangul.findall(io.open(fp, encoding="utf-8-sig").read()))
        if n:
            bad.append((os.path.relpath(fp, proj), n))
    if bad:
        print("     [치명] 모델에게 가는 파일에 한글이 있다:")
        for rel, n in bad:
            print("        %-52s %d자" % (rel, n))
    print("  프롬프트 영문        파일 %d개 검사 / 한글 든 파일 %d개"
          % (len(targets), len(bad)))
    return bad


def build_facts():
    c = pd.read_csv(os.path.join(EXP, "claims.csv"), encoding="utf-8-sig")
    facts, n_sup, n_unmapped = [], 0, 0
    for _, r in c.iterrows():
        text = str(r.claim_text)
        if not text.strip() or text == "nan":
            continue
        where = str(r.where_used)
        # If the register wrote `report §superseded`, that is the answer.
        # Claims from the earlier generation used to be separated out by the
        # text regex alone, which made the marker the register had written
        # purely decorative: setting a claim's section to it in order to
        # retire that claim dropped it silently into unplaced, and the build
        # then stopped as a fatal. Removing a claim is the only way to cut the
        # length, and this marker is the one proper way to remove one.
        if where.strip() == "report §superseded" or SUPERSEDED.search(text):
            section, n_sup = "superseded", n_sup + 1
        elif where.startswith("F") and "_" in where:
            section = "figure_caption_legacy"
        else:
            # Read the section the register wrote, exactly as written. A value
            # that 02 does not define is not let through: it is dropped into
            # "unplaced" so that a person sees it and fixes it.
            mm0 = re.match(r"report §(.+)$", where)
            section = mm0.group(1).strip() if mm0 else None
            if section not in SECTIONS:
                section, n_unmapped = "unplaced", n_unmapped + 1
        guard = str(r.guard) if str(r.guard) != "nan" else ""
        guard = " ".join(guard.split())
        if HANGUL.search(guard):
            en = GUARD_EN.get(guard)
            if en is None:
                # Never emit the Korean quietly. The report is in English, so
                # this is a missing translation, and a missing translation is
                # only ever fixed if it is made visible.
                missing_guards.append((str(r.claim_id), guard))
                guard = ("UNTRANSLATED GUARD - this fact may not be used in "
                         "the report until an English rendering is added to "
                         "skill/neuro-mixture-toxicity-report/scripts/"
                         "guard_en.py")
            else:
                guard = " ".join(en.split())
        facts.append({
            "id": str(r.claim_id),
            "stable_id": str(r.claim_hash),
            "section": section,
            "kind": str(r.claim_kind),
            "is_result": str(r.claim_kind) in ("measurement", "derived"),
            "sentence": " ".join(text.split()),
            "source": str(r.origin),
            "rests_on": str(r.rests_on) if str(r.rests_on) != "nan" else "",
            "guard": " ".join(guard.split()),
        })
    doc = {
        "built_from": "experiment/claims.csv",
        "n_facts": len(facts),
        "note": "claim_id is positional and shifts when the register is "
                "rebuilt. Quote stable_id when you need to point at a fact "
                "from outside this file.",
        "facts": facts,
    }
    usable = [x for x in facts
              if x["section"] not in ("superseded", "figure_caption_legacy",
                                      "unplaced")]
    # A retired claim must not reach the model doing the writing.
    # facts.json used to carry all 100 claims, and build_base() at
    # `60_run_solar.py:1553` pasted that file into the prompt whole. Only the
    # checks and the length budget filtered the superseded ones out, so the
    # writing model was seeing 20 retired claims as live facts. That produced
    # paragraphs like CL030 and CL049, where the claim itself had been dropped
    # but its guard was left standing in the body - and a reader cannot tell
    # what "this" refers to. It is also why cutting the length changed nothing:
    # the material was all still there. The record is kept in superseded.json;
    # the claims are set aside, not destroyed.
    doc["facts"] = usable
    doc["note"] = (doc.get("note", "") +
                   " Retired claims are not in this file; they are kept in "
                   "superseded.json for the record and must not be written.")
    with open(os.path.join(OUT, "facts.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    retired = [x for x in facts if x not in usable]
    # The record is written outside inputs/. Everything inside inputs/ counts
    # as a file that goes to the model and is held to the English check, and
    # this is a file kept for the record rather than one that is sent.
    _rec = os.path.join(PROJ, "experiment", "superseded_claims.json")
    with open(_rec, "w", encoding="utf-8") as f:
        json.dump({"note": "\ubd84\ub7c9 \ub54c\ubb38\uc5d0 \uc77c\ubd80\ub7ec \ubbf8\ub41c \uc8fc\uc7a5\uc774\ub2e4. \ubcf8\ubb38\uc5d0 \uc4f0\uc9c0 \uc54a\ub294\ub2e4.",
                   "facts": retired}, f, ensure_ascii=False, indent=1)
    no_guard = [x for x in usable if not x["guard"] and x["is_result"]]
    ko_sent = [x for x in usable if HANGUL.search(x["sentence"])]
    print("  facts.json           %d 주장 (본론 %d / 옛세대 %d / 미배치 %d)"
          % (len(facts), len(usable), n_sup, n_unmapped))
    if no_guard:
        print("     [주의] 결과 주장인데 guard 가 비어 있음: %d건 - %s"
              % (len(no_guard), ", ".join(x["id"] for x in no_guard[:8])))
    # The report is in English. The sentence column becomes body text and the
    # guard becomes the limitation stated beside it, so no Korean may remain
    # in either of them.
    if ko_sent:
        print("     [치명] 본문이 될 문장에 한글이 남아 있다: %d건 - %s"
              % (len(ko_sent), ", ".join(x["id"] for x in ko_sent[:8])))
    if missing_guards:
        print("     [치명] guard 영문 번역 누락: %d건" % len(missing_guards))
        for cid, g in missing_guards[:5]:
            print("        %s  %s" % (cid, g[:70]))
    print("  영문 점검           문장 한글 %d건 / guard 번역 누락 %d건"
          % (len(ko_sent), len(missing_guards)))
    check_prompt_is_english()
    placed = sorted({f["section"] for f in facts if f["section"] != "superseded"})
    print("  절 배정             등록부가 지정한 %d개 절: %s"
          % (len(placed), ", ".join(placed)))
    # §0 and §6 are summary sections and own no facts of their own. Any other
    # empty section means the outline asked for content that has no evidence
    # behind it, so report it.
    empty = sorted(SECTIONS - set(placed) - {"0", "6"})
    if empty:
        print("     [치명] 개요에 있는데 사실이 하나도 없는 절: %s"
              % ", ".join(empty))
    # An unplaced claim must not end as a number in a summary line.
    # `05_facts_and_guards.md` states that the build fails visibly when an
    # unplaced claim appears, but in practice all it produced was one more
    # figure in the summary. Stop here, as that file says.
    if n_unmapped:
        print("     [치명] 절이 배정되지 않은 주장 %d건. 02 에 없는 절을 "
              "95_claim_register.py 의 add() 가 적었다는 뜻이다." % n_unmapped)
        sys.exit(1)
    check_db_subcounts()
    return facts


def check_db_subcounts():
    """Stop when a subcount written by hand into a guard disagrees with the
    evidence table.

    `01_required_content.md` and the §2.1 guard state openFDA 6 / CTD 5 /
    BindingDB 3. These values sit inside the guard strings, which are the keys
    of the translation table, so they cannot be generated dynamically - and
    that is precisely how they go stale without anyone noticing. They really
    had drifted to CTD 6 / BindingDB 4, and a critic caught it. The values
    stay fixed and a check is attached to them instead.
    """
    expect = {"openFDA": 6, "CTD": 5, "BindingDB": 3}
    p = os.path.join(DATA, "evidence_table.csv")
    if not os.path.exists(p):
        print("     [주의] evidence_table.csv 가 없어 하위 집계를 검사하지 못했다")
        return
    import csv as _csv
    seen = set()
    with open(p, encoding="utf-8-sig", newline="") as fh:
        for row in _csv.DictReader(fh):
            v = (row.get("source_db") or "").strip()
            if v:
                seen.add(v)
    bad = []
    for pre, want in expect.items():
        got = sum(1 for s in seen if s.startswith(pre))
        if got != want:
            bad.append("%s %d (guard 는 %d)" % (pre, got, want))
    # Checking the subcounts alone missed the 22, which was the number that
    # was actually wrong. This counts the whole split instead. The 20 and the
    # 40 the report uses are fixed inside the guards and so go stale quietly,
    # so both are recounted independently from two files and compared. Taking
    # our own derived layer and the list the course supplied out of T1 leaves
    # the external sources; taking derived: out of the evidence table leaves
    # the external sources as well.
    OURS = ("derived in this project", "Course chemical list")
    t1p = os.path.join(PROJ, "report", "tables", "T1_data_sources.csv")
    if os.path.exists(t1p):
        with open(t1p, encoding="utf-8-sig", newline="") as fh:
            t1 = list(_csv.DictReader(fh))
        key = list(t1[0])[0] if t1 else "database"
        ext = [r for r in t1 if (r.get(key) or "").strip() not in OURS]
        ext_routes = sum(int(r.get("access routes") or 0) for r in ext)
        all_routes = sum(int(r.get("access routes") or 0) for r in t1)
        ev_ext = sum(1 for s in seen if not s.startswith("derived:"))
        ev_der = sum(1 for s in seen if s.startswith("derived:"))
        want = {"T1 전체 행": (len(t1), 22), "T1 외부 행": (len(ext), 20),
                "T1 외부 경로": (ext_routes, 40), "T1 전체 경로": (all_routes, 45),
                "근거표 외부": (ev_ext, 40), "근거표 파생": (ev_der, 4)}
        for name, (got, exp) in want.items():
            if got != exp:
                bad.append("%s %d (guard 는 %d)" % (name, got, exp))
        # Comparing the two files means first making their membership match.
        # The 40 on each side is not the same 40. T1's 40 external routes
        # exclude the list the course supplied and include RCSB PDB; the
        # evidence table's external 40 does the opposite, including the
        # classroom workbook file and holding no RCSB PDB at all (only docking
        # structures came from it, so it has no evidence rows). There is one
        # discrepancy on each side, and they cancel, so the comparison reads
        # 40 = 40. Compared as they stand, the check would pass even with one
        # error on each side in opposite directions - a check that never
        # fires. So one entry is removed from each side and both are matched
        # at 39.
        pdb_routes = sum(int(r.get("access routes") or 0) for r in t1
                         if (r.get(key) or "").strip() == "RCSB PDB")
        course_file = sum(1 for s in seen
                          if "Insecticide_Ingredient_Combinations" in s)
        t1_side = ext_routes - pdb_routes
        ev_side = ev_ext - course_file
        if t1_side != ev_side:
            bad.append("구성원을 맞춘 뒤 T1 %d 와 근거표 %d 가 다르다"
                       % (t1_side, ev_side))
        elif t1_side != 39:
            bad.append("맞춘 값이 %d 다 (39 를 기대한다)" % t1_side)
    else:
        bad.append("T1_data_sources.csv 가 없다")
    if bad:
        print("     [치명] 접근 경로 하위 집계가 근거표와 다르다: %s. "
              "guard 문구와 01_required_content.md 를 고쳐라."
              % "; ".join(bad))
        sys.exit(1)
    print("  접근 경로 집계       source_db %d가지 / openFDA %d · CTD %d · "
          "BindingDB %d, guard 와 일치"
          % (len(seen), expect["openFDA"], expect["CTD"], expect["BindingDB"]))
    # The 20 and the 40 that were actually wrong went through without a word,
    # so these are printed even when the check passes.
    print("  자료원 분할         외부 DB 20 · 외부 경로 40 / T1 전체 22 행 45 "
          "경로 / 근거표 44 = 외부 40 + 파생 4, 구성원 맞춘 교차 39")


def build_figures():
    rows, missing = [], []
    for num, sec, stem, title in FIGURES:
        p = os.path.join(FIGD, stem + ".png")
        if not os.path.exists(p):
            missing.append(stem)
            continue
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(p)
        rows.append({
            "number": num,
            "section": sec,
            "file": "report/figures/%s.png" % stem,
            "title": title,
            "width_in_at_2000dpi": round(im.width / 2000.0, 2),
            "placement": "Place %s inside section %s. The sentence that "
                         "explains it goes immediately below it, never after "
                         "a run of other figures." % (num, sec),
        })
    with open(os.path.join(OUT, "figure_manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump({"n": len(rows), "figures": rows}, f, ensure_ascii=False,
                  indent=1)
    print("  figure_manifest.json %d 그림%s"
          % (len(rows), ("  [없음] " + ", ".join(missing)) if missing else ""))


def build_tables():
    rows, missing = [], []
    for num, sec, fname, title in TABLES:
        p = os.path.join(TABD, fname)
        if not os.path.exists(p):
            missing.append(fname)
            continue
        t = pd.read_csv(p, encoding="utf-8-sig")
        rows.append({
            "number": num,
            "section": sec,
            "file": "report/tables/%s" % fname,
            "title": title,
            "n_rows": len(t),
            "columns": list(t.columns),
            "placement": "Place %s inside section %s, with its explanation "
                         "immediately below it." % (num, sec),
        })
    with open(os.path.join(OUT, "table_manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump({"n": len(rows), "tables": rows}, f, ensure_ascii=False,
                  indent=1)
    print("  table_manifest.json  %d 표%s"
          % (len(rows), ("  [없음] " + ", ".join(missing)) if missing else ""))


def main():
    os.makedirs(OUT, exist_ok=True)
    build_facts()
    build_figures()
    build_tables()


if __name__ == "__main__":
    main()
