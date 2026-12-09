"""Shared guidance, survey and fair-play guard for the hermes-forge harness (from ple-forge)."""

import pathlib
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

import os as _os
# The engineering policy shown to the agent lives in policy.md next to this file, so the offline
# self-improvement loop can evolve it as text without touching code.
_POLICY = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "policy.md")
NOTE = open(_POLICY, encoding="utf-8").read()



async def survey(session, taskbridge, shlex) -> str:
  """Runs the container survey and requirement mining; returns their output."""
  out = ""
  try:
    await session.exec(f"mkdir -p {NOTES}/tools", 30)
    tools = await install_tools(session)
    r = await session.exec(PROBE.format(workdir=session.workdir, prune=PRUNE), 60)
    out = hide_grading(r.get("output") or "")[:12000]
    roots = " ".join(shlex.quote(x) for x in dict.fromkeys([session.workdir, "/filesystem"]))
    m = await session.exec(
        f"python3 - {roots} {shlex.quote(NOTES + '/requirements_mined.md')} <<'PLE_MINE'\n{MINE}\nPLE_MINE", 120)
    out += "\n" + hide_grading(m.get("output") or "")[:3000]
    if tools:
      out += "\n## Checking tools installed for you (standard Python; run them on your own outputs)\n" + tools
  except taskbridge.TaskError as exc:
    out += f"\n(the survey failed: {exc})"
  return out


TOOLS_DIR = pathlib.Path(__file__).resolve().parent / "tools"
TOOL_USES = {
    "xlsx_recalc.py": "stores computed values for workbook formulas (the harness also runs it on delivered workbooks)",
    "ifc_check.py": "independent IFC model check: units, raw placements, validation, classes and psets, containment,"
                    " box clashes, network connectivity (needs ifcopenshell)",
    "wait_for.py": "waits in one call (up to --max 170 s) for a background job: --pid N, --file PATH (appears),"
                   " or --log PATH --until REGEX; prints the log's last lines. Use it instead of repeated short polls",
}


async def install_tools(session) -> str:
  """Copies tools/*.py into the task container; returns one usage line per tool."""
  lines = []
  for path in sorted(TOOLS_DIR.glob("*.py")):
    try:
      await session.write_file(f"{NOTES}/tools/{path.name}", path.read_text())
    except Exception:  # a missing tool never blocks the task
      continue
    lines.append(f"- python3 {NOTES}/tools/{path.name} <file>: {TOOL_USES.get(path.name, 'see its docstring')}")
  return "\n".join(lines)



# Checks run in the task container after the agent stops: what it wrote and whether each file is a valid file of
# its type. Prints one problem per line (nothing when all is well).
GATE = r'''
import json, os, sys, zipfile, re
marker, roots = sys.argv[1], sys.argv[2:]
SKIP = {"tests", "verifiers", "verifier", "helpers", "solution", "solutions", ".golden_snapshots", ".git",
        "node_modules", "__pycache__", "tools", "venv", ".venv", "site-packages"}
since = os.path.getmtime(marker)
changed = []
for root in roots:
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP and not d.startswith(".")]
        if dp.startswith("/tmp/"):
            continue
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                if os.path.getmtime(p) > since and os.path.isfile(p):
                    changed.append(p)
            except OSError:
                pass
if not changed:
    print("NO DELIVERABLE: no file under the project folders was created or changed. Write every deliverable at the "
          "exact path the instruction gives.")
for p in changed[:400]:
    ext = os.path.splitext(p)[1].lower()
    try:
        size = os.path.getsize(p)
        if size == 0:
            print(f"EMPTY FILE: {p}"); continue
        if ext in (".docx", ".xlsx", ".pptx", ".zip"):
            z = zipfile.ZipFile(p); bad = z.testzip()
            if bad:
                print(f"CORRUPT ARCHIVE: {p} (member {bad})"); continue
            names = z.namelist()
            if ext == ".docx":
                xml = z.read("word/document.xml").decode("utf-8", "replace")
                text = re.sub(r"<[^>]+>", " ", xml)
                if len(text.split()) < 80:
                    print(f"STUB DOCUMENT: {p} has only {len(text.split())} words")
            if ext == ".xlsx":
                for n in names:
                    if n.startswith("xl/worksheets/") and n.endswith(".xml"):
                        xml = z.read(n).decode("utf-8", "replace")
                        errs = set(re.findall(r"#(?:REF!|DIV/0!|VALUE!|NAME\?|NUM!|N/A|NULL!)", xml))
                        if errs:
                            print(f"SPREADSHEET ERRORS: {p} {n} contains {', '.join(sorted(errs))}")
                        cells = re.findall(r"<c\b[^>]*>(.*?)</c>", xml, re.S)
                        blank = sum(1 for c in cells if "<f" in c and not re.search(r"<v>[^<]+</v>", c))
                        if blank:
                            print(f"UNCALCULATED FORMULAS: {p} {n} has {blank} formula cell(s) with no stored value; a "
                                  "reader that does not recalculate (most checkers) sees them as empty. Recalculate the "
                                  "workbook (LibreOffice headless if available) or write each computed value next to "
                                  "or instead of its formula.")
            if ext == ".zip" and not names:
                print(f"EMPTY ZIP: {p}")
        elif ext == ".pdf":
            if open(p, "rb").read(5) != b"%PDF-" or size < 800:
                print(f"INVALID PDF: {p}")
        elif ext == ".ifc":
            head = open(p, "rb").read(200); tail = open(p, "rb").read()[-200:]
            if b"ISO-10303-21" not in head or b"END-ISO-10303-21" not in tail:
                print(f"INVALID IFC: {p} (missing ISO-10303-21 header or END-ISO-10303-21 trailer)")
        elif ext == ".json":
            json.load(open(p))
        elif ext in (".md", ".txt", ".csv") and re.search(r"\b(TODO|TBD|PLACEHOLDER|lorem ipsum)\b", open(p, errors="replace").read(), re.I):
            print(f"PLACEHOLDER TEXT: {p} contains TODO/TBD/placeholder text")
    except Exception as exc:
        print(f"UNREADABLE: {p} ({type(exc).__name__}: {str(exc)[:120]})")
'''

CHECKPOINT_FOLLOWUP = """Checkpoint from the harness: about {used} min of work so far and about {left} min left, so you have \
time to continue (ignore the earlier wrap-up notice). First make sure every deliverable exists at the exact path the \
instruction gives, complete and valid (write a full first version now if one is missing). An automatic file check \
found: {problems}

Then continue the work where you stopped: check every requirement on your checklist against the files on disk, \
improve what is weak, and finish with your final summary (each deliverable with its full path and contents, key \
results, assumptions)."""

RESUME_NOTE = """## Resuming an interrupted session
An earlier session on this task stopped on a model-provider error and its conversation is lost. Everything it wrote \
is intact: start by listing the work directory and /tmp/work (notes, checklist, scripts, drafts), reuse what exists \
and do not redo finished analysis. Write or complete the deliverables early, then refine."""

GATE_FOLLOWUP = """A final check of the files you delivered found these problems:

{problems}

Fix every problem that is real (write the missing deliverables at the exact paths the instruction gives, make each \
file a valid file of its type, remove placeholder text), re-check the affected files from disk, then answer again \
with your final summary (each deliverable with its full path and contents, key results, assumptions)."""


async def mark_start(session) -> None:
  await session.exec(f"mkdir -p {NOTES} && touch {NOTES}/.ple_start", 30)


async def gate(session, taskbridge, shlex) -> str:
  """Returns the deliverable problems found after the agent stopped (empty when none)."""
  roots = " ".join(shlex.quote(x) for x in dict.fromkeys([session.workdir, "/filesystem", "/app"]))
  try:
    r = await session.exec(f"python3 - {NOTES}/.ple_start {roots} <<'PLE_GATE'\n{GATE}\nPLE_GATE", 120)
  except taskbridge.TaskError:
    return ""
  return hide_grading((r.get("output") or "").strip())[:6000]


# Stores computed values for workbook formulas the agent left uncalculated (tools/xlsx_recalc.py, standard library
# only), in delivered .xlsx files and in .xlsx members of delivered .zip files changed since the start. Formulas stay
# in place; only the cached values a non-recalculating reader sees are filled in.
_RECALC_SRC = (pathlib.Path(__file__).resolve().parent / "tools" / "xlsx_recalc.py").read_text()
_RECALC_SRC = _RECALC_SRC.split('\nif __name__ == "__main__":')[0]
RECALC = _RECALC_SRC + r'''

def _needs(blob):
  z = zipfile.ZipFile(io.BytesIO(blob))
  for n in z.namelist():
    if n.startswith("xl/worksheets/") and n.endswith(".xml"):
      for c in re.findall(r"<c\b[^>]*>(.*?)</c>", z.read(n).decode("utf-8", "replace"), re.S):
        if "<f" in c and not re.search(r"<v>[^<]+</v>", c):
          return True
  return False


def _drive():
  import io as _io
  marker, roots = sys.argv[1], sys.argv[2:]
  skip = {"tests", "verifiers", "verifier", "helpers", "solution", "solutions", ".golden_snapshots", ".git",
          "node_modules", "__pycache__", "tools", "venv", ".venv", "site-packages"}
  since = os.path.getmtime(marker)
  sys.setrecursionlimit(20000)
  for root in roots:
    for dp, dns, fns in os.walk(root):
      dns[:] = [d for d in dns if d not in skip and not d.startswith(".")]
      if dp.startswith("/tmp/"):
        continue
      for fn in fns:
        p = os.path.join(dp, fn)
        try:
          if os.path.getmtime(p) <= since:
            continue
          low = p.lower()
          if low.endswith(".xlsx") and _needs(open(p, "rb").read()):
            done, failed = recalc(p)
            print(f"recalculated {p}: {done} formula value(s) stored, {len(failed)} not evaluable")
          elif low.endswith(".zip"):
            with zipfile.ZipFile(p) as z:
              members = [i for i in z.infolist() if i.filename.lower().endswith(".xlsx")]
              todo = [i for i in members if _needs(z.read(i.filename))]
              if not todo:
                continue
              blobs = {i.filename: z.read(i.filename) for i in z.infolist()}
              infos = z.infolist()
            for i in todo:
              fd, tmp = tempfile.mkstemp(suffix=".xlsx")
              os.close(fd)
              open(tmp, "wb").write(blobs[i.filename])
              done, failed = recalc(tmp)
              blobs[i.filename] = open(tmp, "rb").read()
              os.remove(tmp)
              print(f"recalculated {p}::{i.filename}: {done} formula value(s) stored, {len(failed)} not evaluable")
            fd, tmp = tempfile.mkstemp(suffix=".zip", dir=os.path.dirname(p))
            os.close(fd)
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
              for i in infos:
                out.writestr(i, blobs[i.filename])
            shutil.move(tmp, p)
        except Exception as exc:  # never break a deliverable: report and move on
          print(f"recalculation skipped for {p}: {type(exc).__name__}: {str(exc)[:160]}")


import io
_drive()
'''


async def recalc(session, taskbridge, shlex) -> str:
  """Fills in uncalculated workbook formula values in the deliverables; returns what it did."""
  roots = " ".join(shlex.quote(x) for x in dict.fromkeys([session.workdir, "/filesystem", "/app"]))
  try:
    r = await session.exec(f"python3 - {NOTES}/.ple_start {roots} <<'PLE_RECALC'\n{RECALC}\nPLE_RECALC", 300)
  except taskbridge.TaskError:
    return ""
  return hide_grading((r.get("output") or "").strip())[:3000]
