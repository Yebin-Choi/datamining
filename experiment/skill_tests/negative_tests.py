# -*- coding: utf-8 -*-
"""§2d 의 음성 시험. 각 결함을 일부러 넣고 해당 검사가 **뜨는지** 본다.
뜨지 않는 검사는 있으나 마나다 - 이 프로젝트에서 실제로 여러 번 그랬다."""
import io, json, os, re, sys, importlib.util
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gen", "scripts/60_run_solar.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
facts = json.load(open(os.path.join(g.INP, "facts.json"), encoding="utf-8"))["facts"]
figs = json.load(open(os.path.join(g.INP, "figure_manifest.json"), encoding="utf-8"))["figures"]
forb = json.load(open(os.path.join(g.INP, "forbidden_phrases.json"), encoding="utf-8"))
tabs = json.load(open(os.path.join(g.INP, "table_manifest.json"), encoding="utf-8"))["tables"]
BASE = io.open(os.path.join(HERE, "faithful_draft.md"), encoding="utf-8").read()
tnums = g.table_numbers()

def tail(md, extra):
    """본문 끝(참고문헌 앞)에 넣는다. 문서 맨 끝은 검사 대상이 아니다."""
    parts = re.split(r"^### References", md, maxsplit=1, flags=re.M)
    if len(parts) == 1:
        return md + extra
    return parts[0].rstrip() + extra + "\n\n### References" + parts[1]


def run(md):
    return {i["check"] for i in g.check(md, facts, figs, forb, tnums, tabs)[0]}

BASELINE = run(BASE)
print("baseline issues:", ", ".join(sorted(BASELINE)) or "none")

def rm_images(md):
    return re.sub(r"!\[[^\]]*\]\([^)]+\)", "[Figure: see report/figures]", md)

CASES = [
 ("C1_invented_numbers", lambda m: m.replace("## 5 Discussion",
     "## 5 Discussion\n\nThe grid holds 7,412 unreported crossings.\n")),
 ("C2_forbidden_phrases", lambda m: tail(m, "\n\nCo-exposure causes respiratory depression.\n")),
 ("C4_structure", lambda m: re.sub(r"^## 4\.4 .*$", "## Combination", m, flags=re.M)),
 ("C5_figures", lambda m: m.replace(figs[6]["file"], "report/figures/NOPE.png")
                            .replace(figs[6]["number"], "Fx")),
 ("C5b_figures_not_referenced", lambda m: re.sub(r"^F7\. .*$", "", re.sub(
     r"The figure is read in the sentences above \(F7\)\.", "", m), flags=re.M)),
 ("C5f_figure_not_embedded", rm_images),
 ("C5c_tables_missing", lambda m: m.replace("**T4:", "T4 (see appendix):")),
 ("C5e_tables_not_referenced", lambda m: m.replace(
     "T4 gives the rows this section reads.", "")),
 ("C5g_table_typed_as_markdown", lambda m: m.replace("**T3:",
     "| null model | basis |\n|---|---|\n| dose addition | EPA |\n\n**T3:")),
 ("C5h_figure_in_wrong_section", lambda m: m.replace(
     "![%s: " % figs[13]["number"], "MOVED![%s: " % figs[13]["number"], 1).replace(
     "MOVED![", "![").replace("## 4.6 ", "## 4.6 ZZZ ") if False else
     _move_fig(m)),
 ("C7b_repeated_sentence", lambda m: tail(m, "\n\nAcross the whole literature layer no measurement "
                     "places the two arms together. Across the whole literature "
                     "layer no measurement places the two arms together.\n")),
 ("C12_non_keyboard_characters", lambda m: tail(m, "\n\nThe two arms meet \u2014 at one enzyme.\n")),
 ("C14_scaffolding_in_prose", lambda m: tail(m, "\n\nLimitation: the grid is small.\n")),
 ("C15_abstract_missing", lambda m: re.sub(r"^## 0 Abstract\b.*$", "## Summary", m, flags=re.M)),
 ("C16_inflated_source_count", lambda m: tail(m, "\n\nThis study drew on 44 databases.\n")),
 ("C17_sentinel_in_draft", lambda m: tail(m, "\n\nUNTRANSLATED GUARD\n")),
 ("C18_no_external_citation", lambda m: _strip_43_ids(m)),
 ("C21_too_long", lambda m: tail(m, "\n\nfiller" * 2000)),
 ("C26_references_missing", lambda m: re.split(r"^### References", m, maxsplit=1, flags=re.M)[0]),
 ("C27_hangul_in_draft", lambda m: tail(m, "\n\n\uc774 \ubb38\uc7a5\uc740 \ud55c\uae00\uc774\ub2e4.\n")),
 ("C29_synergy_claimed", lambda m: tail(m, "\n\nThe measured record demonstrates synergy between the two arms.\n")),
 ("C30_combination_not_named", lambda m: _blank_44(m)),
 ("C31_proportion_read_as_incidence", None),
 ("C32_absence_softened", lambda m: tail(m,
     "\n\nThe cross-axis picture rests on limited evidence.\n")),
 ("C33_absence_not_separated", lambda m: re.sub(
     r"^## 5 .*$", "## 5 Discussion\n\nNobody has measured the two arms "
     "together, and that settles it.", m, flags=re.M)),
 ("C34_toxic_unit_as_result", lambda m: tail(m,
     "\n\nThe toxic-unit sum shows that the pairs exceed the threshold.\n")),
 ("C35_claim2_unrestricted", lambda m: m.replace(
     "## 6 Conclusion", "## 6 Conclusion\n\nThe two arms converge on shared "
     "genes across the grid.", 1)),
 ("C36_queried_unused_dbs_absent", lambda m: _strip_21(m)),
 ("C37_required_identifier_not_cited",
  lambda m: m.replace("10.7270/Q22806DV", "REMOVED")),   # baseline 에서 이미 뜬다(산문 없음)
]

def _strip_21(m):
    """2.1 절에서 열 개 DB 이름을 지운다. C36 이 뜨는지 보려는 것이다."""
    out, inside = [], False
    for ln in m.split("\n"):
        if re.match(r"^## 2\.1\b", ln):
            inside = True
            out.append(ln)
            continue
        if ln.startswith("## "):
            inside = False
        if inside:
            ln = re.sub(r"DDInter|TWOSIDES|SIDER|ClinicalTrials", "a registry", ln)
        out.append(ln)
    return "\n".join(out)


def _move_fig(m):
    """F14 를 4.6 에서 4.5 로 옮긴다. 번호는 그대로 둔다."""
    line = "![%s: %s](%s)" % (figs[13]["number"], figs[13]["title"], figs[13]["file"])
    if line not in m:
        return m
    m = m.replace(line + "\n\n", "", 1)
    return m.replace("## 4.5 ", line + "\n\n## 4.5 ", 1)

def _strip_43_ids(m):
    s43 = g.check.__globals__  # noqa
    out, inside = [], False
    for ln in m.split("\n"):
        if re.match(r"^## 4\.3\b", ln):
            inside = True
        elif ln.startswith("## "):
            inside = False
        if inside:
            ln = re.sub(r"\b(PMID|DOI)\b[^\s,;)]*", "ref", ln)
            ln = re.sub(r"\((EPA|WHO|EFSA)[^)]*\)", "(source)", ln)
            ln = re.sub(r"\([A-Z][A-Za-z'-]+,\s*(19|20)\d{2}\)", "(source)", ln)
        out.append(ln)
    return "\n".join(out)

def _blank_44(m):
    out, inside = [], False
    for ln in m.split("\n"):
        if re.match(r"^## 4\.4\b", ln):
            inside = True; out.append(ln); continue
        if ln.startswith("## "):
            inside = False
        if inside:
            ln = re.sub(r"piperonyl butoxide|\bPBO\b", "the synergist", ln, flags=re.I)
            ln = re.sub(r"CYP3A\w*", "the enzyme", ln)
        out.append(ln)
    return "\n".join(out)

fired = noise = missed = 0
for name, mut in CASES:
    if mut is None:
        ok = name in BASELINE
        print("  %-36s %s (baseline noise)" % (name, "FIRED" if ok else "MISSED"))
        noise += 1
        continue
    got = run(mut(BASE))
    if name in got and name not in BASELINE:
        print("  %-36s FIRED" % name); fired += 1
    elif name in BASELINE:
        print("  %-36s already in baseline" % name); noise += 1
    else:
        print("  %-36s *** MISSED ***   (got: %s)" % (name, ", ".join(sorted(got - BASELINE)) or "nothing new"))
        missed += 1
print("\n%d fired / %d baseline-noise / %d MISSED" % (fired, noise, missed))

# **거짓 양성도 시험한다.** 한 팔 안의 측정된 상승작용은 4.6 절의 필수 내용인데
# C29 의 첫 판이 그걸 치명으로 잡았다. 다시 그러면 바로 알아야 한다.
print("\nfalse-positive guards (these must stay clean):")
CLEAN = [
 ("C29_synergy_claimed",
  "Measured synergy does exist, but within one arm: midazolam with morphine, "
  "rat, isobolographic, interaction coefficient 3.70."),
 ("C29_synergy_claimed",
  "Synergy was measured within one arm, not across the two."),
 ("C35_claim2_unrestricted",
  "This study asks whether the two arms converge on the same genes."),
]
fp = 0
for name, sent in CLEAN:
    got = run(tail(BASE, "\n\n" + sent + "\n"))
    bad = name in got and name not in BASELINE
    print("  %-36s %s | %s"
          % (name, "*** FALSE POSITIVE ***" if bad else "clean", sent[:58]))
    fp += bad
print("%d false positive(s)" % fp)
sys.exit(1 if (missed or fp) else 0)
