# -*- coding: utf-8 -*-
"""Put this skill where opencode can find it with @.

The professor runs opencode with solar pro 4 attached and calls skills with @.
opencode looks for skills in two places:

    project  <working folder>/.opencode/skills/<name>/SKILL.md
    global   ~/.config/opencode/skills/<name>/SKILL.md

(opencode also reads .claude/skills, but that directory belongs to another
 tool and the two get mixed up there. This course already holds several
 skills built earlier, and when names collide the wrong one is summoned.
 That is why the name here is the long datamining-final-report.)

The repository that is handed in carries two more copies: one under `skill/`,
which the assignment asks for, and one under `.opencode/skills/`, so that
opencode finds the skill with @ in a freshly cloned folder without anyone
installing anything first.

    python scripts/install_opencode.py            # install every copy
    python scripts/install_opencode.py --global    # the global copy alone
    python scripts/install_opencode.py --check     # only check the copies match the source

Why --check exists: once a copy has been installed, editing only the source
means the professor is running the *old version*. A divergence like that is
invisible until the run itself, so the machine counts it instead. Every copy
is checked, because a copy left out of the check is exactly the one that goes
stale.
"""
import filecmp
import io
import os
import shutil
import sys
import tempfile

NAME = "datamining-final-report"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)


GLOBAL = os.path.join(os.path.expanduser("~"), ".config", "opencode",
                      "skills", NAME)


def targets(use_global):
    """Every place a copy of this skill has to be kept, as (label, path).

    Leaving one out of --check is how a copy goes stale without anyone
    noticing, so the default covers all of them."""
    if use_global:
        return [("global", GLOBAL)]
    # The project copy sits under the working folder opencode is started in.
    # Running this script from inside the skill folder makes cwd the skill
    # folder itself, so the skill gets copied into itself (this really
    # happened: .opencode/skills/.../.opencode/... nested five deep). When no
    # working folder is given, fall back to the course root (final).
    cwd = os.path.abspath(os.environ.get("OPENCODE_CWD") or os.getcwd())
    root = os.path.dirname(os.path.dirname(SRC))      # final
    if cwd == SRC or cwd.startswith(SRC + os.sep):
        cwd = root
        print("ran from inside the skill folder; installing under %s" % cwd)
    out = [("project", os.path.join(cwd, ".opencode", "skills", NAME)),
           ("global", GLOBAL)]
    # The handed-in repository, when it exists. It carries one copy only, in the
    # folder the assignment asks for; its `opencode.json` points opencode there,
    # so a second copy under `.opencode/` would only be the same files twice.
    sub = os.path.join(root, "submission")
    if os.path.isdir(sub):
        out.append(("submission/skill", os.path.join(sub, "skill", NAME)))
    return out


def walk(root):
    """Count only the files the skill itself carries. Traces left by running
    it (.pyc, __pycache__) are left out, because they differ between the
    source and the installed copy and would make --check fail on nothing."""
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".pyc"):
                continue
            p = os.path.join(base, f)
            yield os.path.relpath(p, root).replace("\\", "/")


def check(dst, label=""):
    if not os.path.isdir(dst):
        print("%s: no copy installed at %s" % (label, dst))
        return 1
    src_files, dst_files = set(walk(SRC)), set(walk(dst))
    bad = []
    for rel in sorted(src_files - dst_files):
        bad.append("missing from the copy: %s" % rel)
    for rel in sorted(dst_files - src_files):
        bad.append("in the copy but not in the source: %s" % rel)
    for rel in sorted(src_files & dst_files):
        if not filecmp.cmp(os.path.join(SRC, rel.replace("/", os.sep)),
                           os.path.join(dst, rel.replace("/", os.sep)),
                           shallow=False):
            bad.append("differs: %s" % rel)
    for b in bad:
        print("  " + b)
    if bad:
        print("%s: out of step with the source (%d), reinstall needed"
              % (label, len(bad)))
        return 1
    print("%s: same as the source (%d files): %s" % (label, len(src_files), dst))
    return 0


# What a run writes into the installed copy, which installing must not destroy.
# A section file is an hour of the model's work and exists nowhere else.
KEEP = ("sections", "report.md", "Datamining_report.docx", "Datamining_report.pdf")


def install(dst, label=""):
    saved = None
    if os.path.isdir(dst):
        # Carry the written work out of the way first. Installing deletes the
        # whole copy, and a run's sections used to go with it: the model wrote
        # eighteen sections, an install replaced the folder, and the sections
        # were gone with nothing to say so.
        saved = tempfile.mkdtemp(prefix="skill_keep_")
        for name in KEEP:
            p = os.path.join(dst, name)
            if os.path.exists(p):
                shutil.move(p, os.path.join(saved, name))
        # Delete the whole copy and lay it down again. Overwriting alone
        # leaves a file that was deleted from the source still sitting in the
        # installed copy, and the model then sees two sets of instructions.
        shutil.rmtree(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if saved:
        for name in os.listdir(saved):
            p = os.path.join(dst, name)
            if name == "sections" and os.path.isdir(p):
                # The source carries the folder's readme; keep it and add back
                # every section the run had written.
                for f in os.listdir(os.path.join(saved, name)):
                    shutil.move(os.path.join(saved, name, f), os.path.join(p, f))
            else:
                if os.path.exists(p):
                    os.remove(p)
                shutil.move(os.path.join(saved, name), p)
        shutil.rmtree(saved, ignore_errors=True)
        print("%s: kept the work a run had written (%s)" % (label, ", ".join(KEEP)))
    n = len(list(walk(dst)))
    print("%s: installed, %d files: %s" % (label, n, dst))
    # Without front matter opencode does not treat the folder as a skill at
    # all, so check it here, right after installing, rather than finding out
    # when the @ call turns up nothing.
    head = io.open(os.path.join(dst, "SKILL.md"), encoding="utf-8").read(400)
    for field in ("name: " + NAME, "description:"):
        if field not in head:
            print("  warning: SKILL.md front matter has no %r" % field)
            return 1
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    places = targets("--global" in args)
    doing = check if "--check" in args else install
    rc = 0
    for label, dst in places:
        rc |= doing(dst, label)
    print("%s: %d place%s, %s"
          % ("checked" if doing is check else "installed", len(places),
             "" if len(places) == 1 else "s",
             "all in step" if rc == 0 else "SOMETHING IS OUT OF STEP"))
    sys.exit(rc)
