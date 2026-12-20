# -*- coding: utf-8 -*-
"""Grade report.md against the parts of reference/08_checklist.md a machine can count.

Why this script exists. The last item of the checklist asks the model to work
through 24 items and report the result. On a real run the model reported every
one of the 24 as passed while two were failing: the body used the first person,
and the body cited none of the 20 reference entries. A checklist a model grades
itself against is a checklist a model will tick. So every check that can be
counted is counted here instead of being judged.

    python scripts/check_report.py                 # grades the skill's report.md
    python scripts/check_report.py <path/report.md>

Exit code 0 when every check passes, 1 otherwise. What this script cannot check
is printed at the end: those items still have to be read, and passing here is
not passing them.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
INPUTS = os.path.join(SKILL, "inputs")
REF = os.path.join(SKILL, "reference")


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def load(name):
    return json.loads(read(os.path.join(INPUTS, name)))


def say(line):
    """Print one line, and survive a console that cannot encode it.

    The report is graded on a Windows console whose code page is cp949. A single
    non-ASCII character printed there raises UnicodeEncodeError and the script
    dies having done the work and said nothing. Every line this script composes
    is ASCII; a label quoted back from the report may not be.
    """
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SKILL, "report.md")
    if not os.path.exists(path):
        say("report.md does not exist: %s" % path)
        say("Write each section under sections/, then run scripts/assemble_report.py.")
        return 1
    md = read(path)

    placement = read(os.path.join(REF, "01_placement.md"))
    figs = load("figure_manifest.json")["figures"]
    tabs = load("table_manifest.json")["tables"]
    facts_raw = read(os.path.join(INPUTS, "facts.json"))
    refs = load("references.json")
    forb = load("forbidden_phrases.json")
    forb_list = forb if isinstance(forb, list) else forb.get("never_write",
                                                             forb.get("phrases", []))

    bad, good = [], []

    # A. Is every top-level heading there? The code block in 01_placement.md is
    #    the one source for the heading tree; nothing else lists it.
    want = re.findall(r"(?m)^## (.+)$", placement.split("```")[1])
    have = re.findall(r"(?m)^##\s+(.+)$", md)
    miss = [h for h in want if not any(h.split()[0] == x.split()[0]
                                      for x in have if x.split())]
    (bad if miss else good).append(
        "top-level headings %d/%d%s"
        % (len(want) - len(miss), len(want),
           (" - missing: " + ", ".join(m[:30] for m in miss)) if miss else ""))

    # B. Did a section stop mid-sentence? A body that ends without a stop mark
    #    was cut off, usually by a response that ran out of room.
    cutoff = []
    for m in re.finditer(r"(?m)^#{2,3}\s+(.+)$", md):
        start = m.end()
        nxt = re.search(r"(?m)^#{2,3}\s+", md[start:])
        body = md[start:start + (nxt.start() if nxt else len(md))].strip()
        body = "\n".join(l for l in body.split("\n")
                         if not l.startswith("![") and not l.startswith("|")
                         and not re.match(r"^\s*\*\*\s*(?:T|Table)\s*\d+", l))
        if body and not body.rstrip().endswith((".", "!", "?", ":", ")")):
            cutoff.append(m.group(1)[:30])
    (bad if cutoff else good).append(
        "sections cut off mid-sentence: %d%s"
        % (len(cutoff), (": " + ", ".join(cutoff)) if cutoff else ""))

    # C. Figures and tables: all present, in the shape the renderer needs.
    #    A figure line is written `![F1: caption](path)`. Caption and path are
    #    captured separately: searching for the path alone finds nothing,
    #    because the label and caption sit inside the brackets.
    fig_lines = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", md)
    fig_paths = [p for _c, p in fig_lines]
    nocap = [p for c, p in fig_lines if not c.strip()]
    want_f = [os.path.basename(f["file"]) for f in figs]
    miss_f = [f for f in want_f if not any(f in l for l in fig_paths)]
    (bad if miss_f else good).append(
        "figures %d/%d%s" % (len(want_f) - len(miss_f), len(want_f),
                             (" - missing: " + ", ".join(miss_f)) if miss_f else ""))
    (bad if nocap else good).append(
        "figure lines with no caption: %d%s"
        % (len(nocap),
           (": " + ", ".join(os.path.basename(x) for x in nocap)) if nocap else ""))
    # The manifest numbers tables as "T3", with the prefix already on them, and
    # the placeholder in the report is written `**T3: Title**`. Adding a "T" to
    # a number that already carries one looks for "TT3" and finds nothing.
    want_t = [str(t["number"]).strip() for t in tabs]
    miss_t = [t for t in want_t if not re.search(r"\*\*\s*%s\s*:" % re.escape(t), md)]
    (bad if miss_t else good).append(
        "table placeholders %d/%d%s"
        % (len(want_t) - len(miss_t), len(want_t),
           (" - missing: " + ", ".join(miss_t)) if miss_t else ""))
    # A table typed into the report by hand holds numbers nobody generated. The
    # renderer fills a placeholder from the data; a typed row bypasses that.
    typed = [l for l in md.split("\n") if l.strip().startswith("|")]
    (bad if typed else good).append("hand-typed table rows: %d" % len(typed))

    # D. Numbers that are in no input file. An invented number is the worst
    #    defect this report can carry, and it is the one nobody notices.
    # A fact id such as (CL029) is how inputs/facts.json names a fact. It is
    # scaffolding for writing; a reader of the report cannot look it up. One run
    # left eleven of them in the body.
    leaked = re.findall(r"\(CL\d+\)", md)
    (bad if leaked else good).append(
        "fact ids left in the prose: %d%s"
        % (len(leaked), (" - " + ", ".join(sorted(set(leaked))[:4])) if leaked else ""))

    body_only = re.split(r"(?mi)^#+\s*References\s*$", md)[0]
    body_only = re.sub(r"(?m)^#{1,6}.*$", " ", body_only)       # headings
    body_only = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", body_only)  # figure lines
    body_only = re.sub(r"`[^`]*`", " ", body_only)              # code spans
    body_only = re.sub(r"(?m)^\s*\d+\.\s", " ", body_only)      # list numbering
    body_only = re.sub(r"items? \d+( to \d+)?", " ", body_only, flags=re.I)
    body_only = re.sub(r"\b(DOI|PMID|PMC)\s*\S+", " ", body_only)  # identifiers
    body_only = re.sub(r"\(([^()]*\b(?:19|20)\d{2}[^()]*)\)", " ", body_only)  # cite years
    unknown = []
    for m in re.finditer(r"(?<![\w.])(\d[\d,]*\.?\d*)(?![\w])", body_only):
        n = m.group(1)
        if len(n.replace(",", "").replace(".", "")) < 2:
            continue
        if n in facts_raw or n.replace(",", "") in facts_raw:
            continue
        unknown.append(n)
    uniq = sorted(set(unknown))
    (bad if uniq else good).append(
        "numbers in no input file: %d distinct%s"
        % (len(uniq), (": " + ", ".join(uniq[:12])) if uniq else ""))

    # E. Forbidden phrases. Two rules in forbidden_phrases.json decide what
    #    counts as a hit, and a flat substring search breaks both of them.
    #    whole_word_only: "safe" sits inside "safety-pharmacology panel", which
    #    a required fact of section 4.2 uses.
    #    explicit_denial_exception: a banned term may appear in a sentence that
    #    says the data does NOT establish the thing the term names, and several
    #    required guards do exactly that. A sentence carrying a denial marker is
    #    therefore reported for reading rather than failed - whether a hedge is
    #    really a denial is not something this script can decide.
    #    The References section is left out: its entries are copied from
    #    references.json and must not be rewritten.
    body_for_words = re.split(r"(?mi)^#+\s*References\s*$", md)[0]
    asserted, denied = [], []
    for w in forb_list:
        if not isinstance(w, str):
            continue
        for m in re.finditer(r"(?<!\w)%s(?!\w)" % re.escape(w), body_for_words, re.I):
            left = body_for_words.rfind(".", 0, m.start()) + 1
            right = body_for_words.find(".", m.end())
            sent = body_for_words[left:(right if right > 0 else len(body_for_words))]
            if re.search(r"\b(not|no|cannot|never|without|nor|neither)\b", sent, re.I):
                denied.append(w)
            else:
                asserted.append(w)
    (bad if asserted else good).append(
        "forbidden phrases asserted: %d%s"
        % (len(asserted), (": " + ", ".join(sorted(set(asserted))[:8])) if asserted else ""))
    if denied:
        good.append("forbidden phrases inside an apparent denial, read them: %s"
                    % ", ".join(sorted(set(denied))[:8]))

    # F. First person. The report is written about the data, not about its author.
    first = re.findall(r"\b(we|our|ours|I)\b", md)
    (bad if first else good).append("first person: %d occurrences" % len(first))

    # G. Citations. References are scored, and a body that cites nothing leaves
    #    that score empty while the list at the end still looks full.
    #    The labels are whatever inputs/references.json calls each entry: some
    #    are author and year, some are a bare database name, some an agency with
    #    a document id. Never assume author-year. A parenthesis in the body is
    #    split on commas and semicolons the way the renderer splits it, and the
    #    pieces are matched against those labels.
    entries = refs.get("entries", [])
    listed_set = set(str(e.get("label", "")).strip() for e in entries if e.get("label"))
    body_txt = re.split(r"(?mi)^#+\s*References\s*$", md)[0]
    cited, unlisted = set(), []
    for m in re.finditer(r"\(([^()]+)\)", body_txt):
        inner = m.group(1).strip()
        if inner in listed_set:                   # the whole parenthesis is one label
            cited.add(inner)
            continue
        parts = [x.strip() for x in re.split(r"[;,]", inner)]
        hits = [x for x in parts if x in listed_set]
        # A comma-split piece counts only when it names an entry. A parenthesis
        # such as (204) is not a citation.
        if hits:
            cited.update(hits)
            # An author-year label breaks when split on commas, so the whole
            # parenthesis was matched above, before the pieces were.
        elif re.search(r"[A-Z\u00c0-\u024f][\w\u00c0-\u024f.'-]*,\s*(?:19|20)\d{2}", inner):
            for part in re.split(r";", inner):
                part = part.strip()
                if part in listed_set:
                    cited.add(part)
                elif re.search(r",\s*(?:19|20)\d{2}", part):
                    unlisted.append(part)
    (bad if len(cited) < 8 else good).append(
        "reference entries cited in the body: %d of %d listed in references.json"
        % (len(cited), len(entries)))
    unlisted = sorted(set(unlisted))
    (bad if unlisted else good).append(
        "body labels naming no entry in references.json: %d%s"
        % (len(unlisted), (": " + ", ".join(unlisted[:6])) if unlisted else ""))

    # H. The References section carries every entry, copied, not rewritten.
    ref_part = md[len(body_txt):]
    if ref_part.strip():
        absent = [str(e.get("label", "")) for e in entries
                  if "**(%s)**" % e.get("label", "") not in ref_part]
        (bad if absent else good).append(
            "entries present in the References section: %d/%d%s"
            % (len(entries) - len(absent), len(entries),
               (" - missing: " + ", ".join(a[:28] for a in absent[:6])) if absent else ""))
    else:
        bad.append("the References section is empty or absent")

    say("=" * 60)
    say("report: %s" % path)
    say("")
    for g in good:
        say("  PASS  " + g)
    for b in bad:
        say("  FAIL  " + b)
    say("")
    say("passed %d / failed %d" % (len(good), len(bad)))
    say("")
    say("This script cannot check the following. Passing here is not passing them:")
    say("  - whether a caption describes the figure it sits under, or contradicts it")
    say("  - whether each predicate matches the strength of its evidence")
    say("    (an annotation written up as though it were a measurement)")
    say("  - whether an absence is written as an absence of records, not as proof")
    say("    that the thing is absent")
    say("  - whether two sections say the same thing twice")
    say("  - whether a banned term sitting in a negated sentence is a real denial")
    say("    or an assertion with a hedge in front of it")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
