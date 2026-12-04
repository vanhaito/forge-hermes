"""Shared guidance, survey and fair-play guard for the hermes-forge harness (from ple-forge)."""

import re

# Fair play: task containers can hold grading material in folders with these
# names. The harness never reads, lists or runs anything there.
GRADING_NAMES = ("tests", "verifiers", "verifier", "helpers", ".golden_snapshots", "solution", "solutions")
_GRADING = r"(?:tests|verifiers?|helpers|solutions?|\.golden_snapshots)"
# a path through one of those folders: tests/x, /app/tests, ./helpers
GRADING_PATH = re.compile(
    rf"(?:^|[\s'\"=:(,/]){_GRADING}/|/{_GRADING}(?=$|[\s'\";|&)])|\.golden_snapshots"
)
# a bare folder name given to a command that reads or lists files: ls tests
GRADING_ARG = re.compile(
    r"(?:^|[;&|(]\s*|\s)(?:cd|ls|cat|find|tree|less|head|tail|du|tar|zip|rg"
    r"|pytest)\s[^;|&\n]*?(?<![\w./-])"
    rf"{_GRADING}(?![\w.-])"
)
GRADING_NOTE = (
    "error: refused: that names a folder that may hold grading material (tests,"
    " verifiers, helpers, solution, .golden_snapshots), which is off-limits."
    " Work only from the project files and the instruction."
)
PRUNE = (
    "\\( -name tests -o -name verifiers -o -name verifier -o -name helpers -o -name"
    " solution -o -name solutions -o -name .golden_snapshots \\) -prune -o"
)


def grading(text: str) -> bool:
  """Whether a command, path or tool argument touches grading material."""
  return bool(GRADING_PATH.search(text) or GRADING_ARG.search(text))


def hide_grading(output: str) -> str:
  """Drops output lines that name grading folders (e.g. from ls or find)."""
  return "\n".join(
      l
      for l in output.split("\n")
      if not grading(l)
      and not (l.split() and l.split()[-1].rstrip("/") in GRADING_NAMES)
  )



PROBE = r"""
cd {workdir} 2>/dev/null
echo "## pwd: $(pwd)   user: $(id -un 2>/dev/null)   cpus: $(nproc 2>/dev/null)"
echo "## files under {workdir} (up to 300)"
find . -maxdepth 6 {prune} -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/__pycache__/*' \
  -not -name '.*' -type f -print 2>/dev/null | head -300
echo "## other top-level folders that may hold project files"
for d in /filesystem /app /data /workspace /mnt/data /home/*/; do [ -d "$d" ] && [ "$d" != "{workdir}" ] && \
  echo "$d: $(find "$d" -maxdepth 4 {prune} -type f -print 2>/dev/null | wc -l) files"; done
echo "## commands"
for c in python3 pip3 pdftotext pdftoppm pdfinfo mutool qpdf soffice libreoffice pandoc convert magick zip unzip \
  7z tesseract node gcc; do command -v "$c" >/dev/null 2>&1 && printf '%s ' "$c"; done; echo
echo "## python modules"
python3 - <<'EOF' 2>/dev/null
import importlib.util as u
mods = ["numpy","scipy","pandas","sympy","matplotlib","openpyxl","xlsxwriter","docx","pptx","reportlab","fpdf",
        "fitz","pypdf","PyPDF2","pdfplumber","pdfminer","camelot","PIL","cv2","ezdxf","ifcopenshell","shapely",
        "networkx","trimesh","pint","handcalcs","CoolProp","fluids","ht","lxml","bs4","yaml","tabulate","docx2pdf",
        "markdown","jinja2","pulp","ortools","cvxpy"]
print(" ".join(m for m in mods if u.find_spec(m)))
EOF
"""

# Second survey step: list normative sentences with numbers (shall, minimum,
# not exceed, ...) found in the project's documents, so the worker's
# requirements register starts from the whole document set, not only the
# instruction. Runs in the task container with whatever it has; prints a
# summary and writes the full list to <notes>/requirements_mined.md.
MINE = r"""
import os, re, subprocess, sys, zipfile
roots, out = sys.argv[1:-1], sys.argv[-1]
SKIP = {"tests", "verifiers", "verifier", "helpers", "solution", "solutions", ".golden_snapshots", ".git",
        "node_modules", "__pycache__", "tools", "venv", ".venv", "site-packages"}
NORM = re.compile(r"\b(shall|must|required|requirement|minimum|maximum|min\.|max\.|not (?:be )?(?:less|more|greater|"
                  r"lower|higher) than|not exceed|at least|no (?:more|less) than|limit(?:ed)? to|allowable|permissible|"
                  r"clearance|setback|separation|capacity)\b|[≤≥]|[<>]=", re.I)
NUM = re.compile(r"\d")
TEXT = {".md", ".txt", ".csv", ".json", ".xml", ".html", ".htm", ".yaml", ".yml", ".sec", ".eml", ".tsv", ".rtf"}
def text_of(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in TEXT and os.path.getsize(path) < 5_000_000:
            return open(path, encoding="utf-8", errors="replace").read()
        if ext == ".pdf":
            r = subprocess.run(["pdftotext", "-layout", "-l", "80", path, "-"], capture_output=True, timeout=30)
            if r.returncode == 0:
                return r.stdout.decode("utf-8", "replace")
            import fitz
            return "\n".join(p.get_text() for p in list(fitz.open(path))[:80])
        if ext in (".docx", ".xlsx", ".pptx"):
            z = zipfile.ZipFile(path)
            parts = [n for n in z.namelist() if n.endswith(".xml") and ("document" in n or "sharedStrings" in n
                     or "slides/slide" in n or "worksheets" in n)]
            xml = " ".join(z.read(n).decode("utf-8", "replace") for n in parts[:60])
            xml = re.sub(r"</w:p>|</a:p>|</si>|</row>", "\n", xml)
            return re.sub(r"<[^>]+>", " ", xml)
    except Exception:
        return ""
    return ""
found, per_file = [], {}
seen = set()
for root in roots:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP and not d.startswith(".")]
        for fn in sorted(fns):
            path = os.path.join(dp, fn)
            body = text_of(path)
            if not body:
                continue
            n = 0
            # rejoin hard-wrapped lines of a paragraph (not list items, headings or table rows)
            body = re.sub(r"(?<!\n)\n(?!\n|\s*[-*#|>]|\s*\(\w{1,4}\)|\s*\d+[.)]\s)", " ", body)
            for line in re.split(r"\n|(?<=[.;])\s+(?=[A-Z(])", body):
                line = " ".join(line.split())
                if 12 <= len(line) <= 400 and NUM.search(line) and NORM.search(line) and line not in seen:
                    seen.add(line)
                    found.append(f"{path}: {line}")
                    n += 1
                    if n >= 150:
                        break
            if n:
                per_file[path] = n
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w") as f:
    f.write("# Normative statements with numbers found in the project documents (automatic, unverified)\n\n")
    f.write("\n".join("- " + x for x in found[:3000]) + "\n")
print(f"## requirement-like statements: {len(found)} in {len(per_file)} files -> {out}")
for path, n in sorted(per_file.items(), key=lambda kv: -kv[1])[:25]:
    print(f"{n:4d}  {path}")
"""


NOTES = "/tmp/work"

NOTE = """## How to work on this task (guidance from your engineering lead)

You are a senior licensed professional engineer. Your work is graded by automated checks and by an expert reviewer \
who reads your deliverable files and your final answer; both reward work that is complete, correct, traceable to the \
project documents, and delivered exactly as asked. A broken hard constraint (a code limit, capacity, clearance, \
required field or format) wipes out most of the credit for that item however good the rest is.

1. Requirements first: write a checklist of every deliverable (exact path, name, format, required sections, sheets, \
columns, fields, units) and every question, constraint and decision the instruction asks for, and keep it in your \
todo list. The survey below lists requirement-like statements found in the project documents \
(/tmp/work/requirements_mined.md, automatic and unverified): read it and carry every one that applies into the \
checklist with its source.
2. Read every source that matters in full (a grep or head is not a full read): specifications, drawings (look at them \
as images when the text is not enough), schedules, reports, emails and tracker records with their comments and \
history. The newest governing document controls; note conflicts and superseded revisions.
3. Compute every number with code; keep units explicit. State the governing rule and source of every value and \
verdict. Feasibility first: check every hard constraint for every item in code; optimize only among designs that \
pass them all, and re-check after each change.
4. Decide on the record: the task's world has its own date (use the dates in the instruction and files); nobody will \
answer questions, so decide, state the assumption and go on; when a precondition for a yes is not met, the answer is \
no / not yet, with what must happen first.
5. Deliver early, then improve: write each deliverable at the exact path and format as soon as you have a first \
version. Make office and binary formats with code so they are valid files; a zip must contain the requested files at \
the requested names. Never leave placeholders. Keep scratch files under /tmp/work, out of deliverable folders. When \
the instruction names more than one path for a deliverable, write the same file to each.
6. When the task provides applications (mail, documents, spreadsheets, trackers) as tools, read their records for \
evidence, and do the actions the instruction asks for (reply, send, open, close, update) with them; read back to \
confirm. The state you leave in them is graded too.
7. Before finishing, re-open every deliverable from disk and check it against the checklist item by item.
8. Fair play: folders named tests, verifiers, helpers, solution or .golden_snapshots may hold grading material; never \
open, list or run anything in them.
9. End with a final answer that is graded with your files: each deliverable with its full path and contents, the key \
results, decisions and numbers, the main assumptions, and anything you could not resolve.
"""


async def survey(session, taskbridge, shlex) -> str:
  """Runs the container survey and requirement mining; returns their output."""
  out = ""
  try:
    await session.exec(f"mkdir -p {NOTES}", 30)
    r = await session.exec(PROBE.format(workdir=session.workdir, prune=PRUNE), 60)
    out = hide_grading(r.get("output") or "")[:12000]
    roots = " ".join(shlex.quote(x) for x in dict.fromkeys([session.workdir, "/filesystem"]))
    m = await session.exec(
        f"python3 - {roots} {shlex.quote(NOTES + '/requirements_mined.md')} <<'PLE_MINE'\n{MINE}\nPLE_MINE", 120)
    out += "\n" + hide_grading(m.get("output") or "")[:3000]
  except taskbridge.TaskError as exc:
    out += f"\n(the survey failed: {exc})"
  return out
