"""Stores computed values for the formulas of an .xlsx workbook, in place (standard library only).

Libraries such as openpyxl write formulas without their results, so a reader that does not recalculate sees empty
cells. This script evaluates the formulas it understands (arithmetic, comparisons, &, cell and range references
across sheets, and the functions in FUNCS) and writes each result into the cell's cached value, leaving the formula
in place. Cells it cannot evaluate are listed and left unchanged.

Usage: python3 xlsx_recalc.py book.xlsx [more.xlsx ...]
"""

import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
CELL_RE = re.compile(r"<c\b([^>]*?)(/>|>(.*?)</c>)", re.S)


class XlError(Exception):
  pass


def col_num(letters):
  n = 0
  for ch in letters.upper():
    n = n * 26 + ord(ch) - 64
  return n


def col_letters(n):
  s = ""
  while n:
    n, r = divmod(n - 1, 26)
    s = chr(65 + r) + s
  return s


def unxml(s):
  return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


# ------------------------------------------------------------------ workbook reading

def load(z):
  names = z.namelist()
  shared = []
  if "xl/sharedStrings.xml" in names:
    xml = z.read("xl/sharedStrings.xml").decode("utf-8")
    for si in re.findall(r"<si>(.*?)</si>", xml, re.S):
      shared.append(unxml("".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S))))
  wb = z.read("xl/workbook.xml").decode("utf-8")
  rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
  target = {m.group(1): m.group(2) for m in re.finditer(r'<Relationship\b[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels)}
  target.update({m.group(2): m.group(1) for m in re.finditer(r'<Relationship\b[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', rels)})
  sheets = []
  for m in re.finditer(r"<sheet\b([^>]*)/?>", wb):
    attrs = m.group(1)
    name = unxml(re.search(r'name="([^"]*)"', attrs).group(1))
    rid = re.search(r'r:id="([^"]*)"', attrs).group(1)
    path = target[rid].lstrip("/")
    path = path if path.startswith("xl/") else "xl/" + path
    sheets.append((name, path))
  return shared, sheets


def parse_cells(xml, shared):
  """{ref: (value, formula)} for one sheet."""
  cells = {}
  for m in CELL_RE.finditer(xml):
    attrs, body = m.group(1), m.group(3) or ""
    ref = re.search(r'\br="([A-Z]+\d+)"', attrs)
    if not ref:
      continue
    t = re.search(r'\bt="([^"]+)"', attrs)
    t = t.group(1) if t else "n"
    f = re.search(r"<f\b[^>]*>(.*?)</f>", body, re.S)
    v = re.search(r"<v>(.*?)</v>", body, re.S)
    val = None
    if v:
      raw = unxml(v.group(1))
      if t == "s":
        val = shared[int(raw)]
      elif t == "b":
        val = raw == "1"
      elif t in ("str", "e"):
        val = raw
      else:
        try:
          val = float(raw)
        except ValueError:
          val = raw
    elif t == "inlineStr":
      val = unxml("".join(re.findall(r"<t[^>]*>(.*?)</t>", body, re.S)))
    cells[ref.group(1)] = (val, unxml(f.group(1)) if f else None)
  return cells


# ------------------------------------------------------------------ formula evaluation

TOKEN = re.compile(r"""\s*(?:
  (?P<num>\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)
 |(?P<str>"(?:[^"]|"")*")
 |(?P<ref>(?:(?:'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?)
 |(?P<bool>TRUE|FALSE)\b
 |(?P<func>[A-Za-z_][\w.]*)\s*\(
 |(?P<op><>|<=|>=|[-+*/^&=<>%(),:])
)""", re.X | re.I)


def tokenize(s):
  pos, out = 0, []
  s = s.strip()
  while pos < len(s):
    m = TOKEN.match(s, pos)
    if not m or m.end() == pos:
      raise XlError(f"cannot parse near {s[pos:pos + 20]!r}")
    kind = m.lastgroup
    out.append((kind, m.group(kind)))
    pos = m.end()
  return out


def flat(args):
  for a in args:
    if isinstance(a, list):
      yield from (x for row in a for x in (row if isinstance(row, list) else [row]))
    else:
      yield a


def nums(args, direct=True):
  out = []
  for a in args:
    if isinstance(a, list):
      out += [x for x in flat([a]) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    elif a is None:
      continue
    elif isinstance(a, bool):
      out.append(float(a))
    elif isinstance(a, (int, float)):
      out.append(a)
    elif direct:
      out.append(num(a))
  return out


def num(x):
  if isinstance(x, list):
    x = next(flat([x]), None)
  if x is None or x == "":
    return 0.0
  if isinstance(x, bool):
    return float(x)
  if isinstance(x, (int, float)):
    return float(x)
  try:
    return float(x)
  except ValueError:
    raise XlError("#VALUE!")


def rnd(x, d, mode):
  f = 10 ** int(d)
  v = num(x) * f
  if mode == 0:
    r = math.floor(abs(v) + 0.5)
  elif mode == 1:
    r = math.ceil(abs(v) - 1e-12)
  else:
    r = math.floor(abs(v) + 1e-12)
  return math.copysign(r, v) / f


def crit(c):
  """A predicate for a SUMIF-style criterion ("<>x", ">=5", "abc", 3)."""
  if isinstance(c, list):
    c = next(flat([c]), None)
  if isinstance(c, (int, float)) and not isinstance(c, bool):
    return lambda v: v is not None and not isinstance(v, str) and float(v) == float(c)
  c = text(c)
  m = re.match(r"(<>|<=|>=|<|>|=)?(.*)$", c, re.S)
  op, rhs = m.group(1) or "=", m.group(2)
  try:
    r = float(rhs)
    def f(v):
      if v is None or isinstance(v, str):
        try:
          v = float(v)
        except (TypeError, ValueError):
          return op == "<>"
      v = float(v)
      return {"=": v == r, "<>": v != r, "<": v < r, ">": v > r, "<=": v <= r, ">=": v >= r}[op]
    return f
  except ValueError:
    pat = re.compile("^" + re.escape(rhs.lower()).replace(r"\*", ".*").replace(r"\?", ".") + "$")
    if op == "<>":
      return lambda v: not pat.match(text(v).lower())
    return lambda v: bool(pat.match(text(v).lower()))


def cells(r):
  return list(flat([r])) if isinstance(r, list) else [r]


def multi(pairs):
  """Indices matching every (range, criterion) pair."""
  ranges = [(cells(r), crit(c)) for r, c in pairs]
  n = len(ranges[0][0])
  return [i for i in range(n) if all(i < len(vals) and f(vals[i]) for vals, f in ranges)]


def sumifs(total, *rc):
  vals = cells(total)
  return sum(num(vals[i]) for i in multi(list(zip(rc[::2], rc[1::2]))) if isinstance(vals[i], (int, float)))


def averageifs(total, *rc):
  vals = cells(total)
  pick = [num(vals[i]) for i in multi(list(zip(rc[::2], rc[1::2]))) if isinstance(vals[i], (int, float))]
  if not pick:
    raise XlError("#DIV/0!")
  return sum(pick) / len(pick)


def rows(r):
  return r if isinstance(r, list) and r and isinstance(r[0], list) else [[x] for x in cells(r)]


def match(v, rng, mode=1):
  vals, mode = cells(rng), num(mode)
  if mode == 0:
    f = crit(v) if isinstance(v, str) else (lambda x: x is not None and not isinstance(x, str) and float(x) == num(v))
    for i, x in enumerate(vals):
      if f(x):
        return float(i + 1)
    raise XlError("#N/A")
  best = None
  for i, x in enumerate(vals):
    if x is None or isinstance(x, str):
      continue
    if (mode > 0 and float(x) <= num(v)) or (mode < 0 and float(x) >= num(v)):
      best = i
  if best is None:
    raise XlError("#N/A")
  return float(best + 1)


def vlookup(v, table, col, approx=True):
  t = rows(table)
  first = [[r[0]] for r in t]
  i = int(match(v, first, 1 if (approx if isinstance(approx, bool) else num(approx)) else 0)) - 1
  return t[i][int(num(col)) - 1]


def index(rng, r, c=None):
  t = rows(rng)
  r = int(num(r)) if r is not None else 0
  c = int(num(c)) if c is not None else 0
  if len(t) == 1 and c == 0:
    return t[0][r - 1]
  return t[r - 1][(c or 1) - 1]


def sumproduct(*arrs):
  lists = [cells(a) for a in arrs]
  return sum(math.prod(num(x) if x is not None and not isinstance(x, str) else 0.0 for x in xs) for xs in zip(*lists))


FUNCS = {
    "SUM": lambda *a: sum(nums(a)),
    "AVERAGE": lambda *a: (lambda n: sum(n) / len(n) if n else (_ for _ in ()).throw(XlError("#DIV/0!")))(nums(a)),
    "MIN": lambda *a: min(nums(a) or [0.0]),
    "MAX": lambda *a: max(nums(a) or [0.0]),
    "COUNT": lambda *a: float(len(nums(a, direct=False))),
    "COUNTA": lambda *a: float(sum(1 for x in flat(a) if x not in (None, ""))),
    "PRODUCT": lambda *a: math.prod(nums(a)),
    "ABS": lambda x: abs(num(x)),
    "SQRT": lambda x: math.sqrt(num(x)),
    "POWER": lambda x, y: num(x) ** num(y),
    "EXP": lambda x: math.exp(num(x)),
    "LN": lambda x: math.log(num(x)),
    "LOG10": lambda x: math.log10(num(x)),
    "LOG": lambda x, b=10: math.log(num(x), num(b)),
    "PI": lambda: math.pi,
    "SIN": lambda x: math.sin(num(x)), "COS": lambda x: math.cos(num(x)), "TAN": lambda x: math.tan(num(x)),
    "ASIN": lambda x: math.asin(num(x)), "ACOS": lambda x: math.acos(num(x)), "ATAN": lambda x: math.atan(num(x)),
    "ATAN2": lambda x, y: math.atan2(num(y), num(x)),
    "RADIANS": lambda x: math.radians(num(x)), "DEGREES": lambda x: math.degrees(num(x)),
    "ROUND": lambda x, d=0: rnd(x, num(d), 0),
    "ROUNDUP": lambda x, d=0: rnd(x, num(d), 1),
    "ROUNDDOWN": lambda x, d=0: rnd(x, num(d), 2),
    "INT": lambda x: float(math.floor(num(x))),
    "MOD": lambda x, y: num(x) - num(y) * math.floor(num(x) / num(y)),
    "CEILING": lambda x, s=1: math.ceil(num(x) / num(s)) * num(s),
    "FLOOR": lambda x, s=1: math.floor(num(x) / num(s)) * num(s),
    "AND": lambda *a: all(bool(num(x)) if not isinstance(x, bool) else x for x in flat(a)),
    "OR": lambda *a: any(bool(num(x)) if not isinstance(x, bool) else x for x in flat(a)),
    "NOT": lambda x: not (x if isinstance(x, bool) else bool(num(x))),
    "CONCATENATE": lambda *a: "".join(text(x) for x in a),
    "CONCAT": lambda *a: "".join(text(x) for x in flat(a)),
    "TEXT": lambda x, fmt="": text(x),
    "UPPER": lambda x: text(x).upper(), "LOWER": lambda x: text(x).lower(),
    "LEN": lambda x: float(len(text(x))),
    "SUMIF": lambda r, c, t=None: sumifs(t if t is not None else r, r, c),
    "SUMIFS": sumifs,
    "COUNTIF": lambda r, c: float(len(multi([(r, c)]))),
    "COUNTIFS": lambda *rc: float(len(multi(list(zip(rc[::2], rc[1::2]))))),
    "AVERAGEIF": lambda r, c, t=None: averageifs(t if t is not None else r, r, c),
    "AVERAGEIFS": averageifs,
    "MATCH": match,
    "VLOOKUP": vlookup,
    "INDEX": index,
    "SUMPRODUCT": sumproduct,
}
LAZY = {"IF", "IFERROR"}


def text(x):
  if isinstance(x, list):
    x = next(flat([x]), None)
  if x is None:
    return ""
  if isinstance(x, bool):
    return "TRUE" if x else "FALSE"
  if isinstance(x, float):
    return repr(int(x)) if x.is_integer() else repr(x)
  return str(x)


class Book:
  def __init__(self, sheets):
    self.sheets = sheets  # {name: {ref: (value, formula)}}
    self.done, self.busy = {}, set()

  def value(self, sheet, ref):
    key = (sheet, ref)
    if key in self.done:
      return self.done[key]
    val, f = self.sheets.get(sheet, {}).get(ref, (None, None))
    if f is None:
      return val
    if key in self.busy:
      raise XlError("circular reference")
    self.busy.add(key)
    try:
      res = Parser(self, sheet, tokenize(f)).run()
      if isinstance(res, list):
        res = next(flat([res]), None)
    finally:
      self.busy.discard(key)
    self.done[key] = res
    return res


class Parser:
  """Recursive-descent evaluator: comparison < & < +- < */ < ^ < unary < % < primary."""

  def __init__(self, book, sheet, toks):
    self.book, self.sheet, self.toks, self.i = book, sheet, toks, 0

  def peek(self):
    return self.toks[self.i] if self.i < len(self.toks) else (None, None)

  def take(self):
    t = self.peek()
    self.i += 1
    return t

  def run(self):
    if self.peek() == ("op", "="):
      self.take()
    v = self.compare()
    if self.i != len(self.toks):
      raise XlError(f"unexpected {self.peek()[1]!r}")
    return v

  def compare(self):
    a = self.concat()
    while self.peek()[0] == "op" and self.peek()[1] in ("=", "<>", "<", ">", "<=", ">="):
      op = self.take()[1]
      b = self.concat()
      x, y = (num(a), num(b)) if not (isinstance(a, str) or isinstance(b, str)) else (text(a).lower(), text(b).lower())
      a = {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
    return a

  def concat(self):
    a = self.add()
    while self.peek() == ("op", "&"):
      self.take()
      a = text(a) + text(self.add())
    return a

  def add(self):
    a = self.mul()
    while self.peek()[0] == "op" and self.peek()[1] in "+-":
      op = self.take()[1]
      b = self.mul()
      a = num(a) + num(b) if op == "+" else num(a) - num(b)
    return a

  def mul(self):
    a = self.pow()
    while self.peek()[0] == "op" and self.peek()[1] in "*/":
      op = self.take()[1]
      b = self.pow()
      if op == "*":
        a = num(a) * num(b)
      else:
        if num(b) == 0:
          raise XlError("#DIV/0!")
        a = num(a) / num(b)
    return a

  def pow(self):
    a = self.unary()
    while self.peek() == ("op", "^"):
      self.take()
      a = num(a) ** num(self.unary())
    return a

  def unary(self):
    if self.peek()[0] == "op" and self.peek()[1] in "+-":
      op = self.take()[1]
      v = num(self.unary())
      return -v if op == "-" else v
    v = self.primary()
    while self.peek() == ("op", "%"):
      self.take()
      v = num(v) / 100
    return v

  def primary(self):
    kind, tok = self.take()
    if kind == "num":
      return float(tok)
    if kind == "str":
      return tok[1:-1].replace('""', '"')
    if kind == "bool":
      return tok.upper() == "TRUE"
    if kind == "ref":
      return self.ref(tok)
    if kind == "func":
      return self.call(tok.upper())
    if (kind, tok) == ("op", "("):
      v = self.compare()
      if self.take() != ("op", ")"):
        raise XlError("missing )")
      return v
    raise XlError(f"unexpected {tok!r}")

  def ref(self, tok):
    sheet = self.sheet
    if "!" in tok:
      sheet, tok = tok.rsplit("!", 1)
      sheet = sheet[1:-1].replace("''", "'") if sheet.startswith("'") else sheet
    tok = tok.replace("$", "").upper()
    if ":" not in tok:
      return self.book.value(sheet, tok)
    a, b = tok.split(":")
    ca, ra = re.match(r"([A-Z]+)(\d+)", a).groups()
    cb, rb = re.match(r"([A-Z]+)(\d+)", b).groups()
    c0, c1 = sorted((col_num(ca), col_num(cb)))
    r0, r1 = sorted((int(ra), int(rb)))
    if (c1 - c0 + 1) * (r1 - r0 + 1) > 200000:
      raise XlError("range too large")
    return [[self.book.value(sheet, f"{col_letters(c)}{r}") for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)]

  def args(self):
    """Raw token slices of each argument up to the closing parenthesis."""
    out, depth, start = [], 0, self.i
    while True:
      kind, tok = self.take()
      if kind is None:
        raise XlError("missing )")
      if kind == "func" or (kind, tok) == ("op", "("):
        depth += 1
      elif (kind, tok) == ("op", ")"):
        if depth == 0:
          if self.i - 1 > start or out:
            out.append(self.toks[start:self.i - 1])
          return out
        depth -= 1
      elif (kind, tok) == ("op", ",") and depth == 0:
        out.append(self.toks[start:self.i - 1])
        start = self.i

  def sub(self, toks):
    if not toks:
      return None
    return Parser(self.book, self.sheet, toks).run_expr()

  def run_expr(self):
    v = self.compare()
    if self.i != len(self.toks):
      raise XlError(f"unexpected {self.peek()[1]!r}")
    return v

  def call(self, name):
    raw = self.args()
    if name == "IF":
      cond = self.sub(raw[0])
      cond = cond if isinstance(cond, bool) else bool(num(cond))
      branch = raw[1] if cond else (raw[2] if len(raw) > 2 else None)
      return self.sub(branch) if branch is not None else (False if not cond else 0.0)
    if name == "IFERROR":
      try:
        return self.sub(raw[0])
      except (XlError, ZeroDivisionError, ValueError, OverflowError):
        return self.sub(raw[1])
    fn = FUNCS.get(name)
    if fn is None:
      raise XlError(f"function {name} not supported")
    return fn(*[self.sub(t) for t in raw])


# ------------------------------------------------------------------ writing back

def cached(v):
  """(t attribute or None, <v> text) for a result."""
  if isinstance(v, bool):
    return "b", "1" if v else "0"
  if isinstance(v, float):
    if math.isnan(v) or math.isinf(v):
      return "e", "#NUM!"
    return None, repr(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)
  if v is None:
    return None, "0"
  return "str", escape(str(v))


def recalc(path):
  with zipfile.ZipFile(path) as z:
    shared, sheets = load(z)
    xmls = {p: z.read(p).decode("utf-8") for _, p in sheets}
    book = Book({name: parse_cells(xmls[p], shared) for name, p in sheets})
    infos = z.infolist()
    blobs = {i.filename: z.read(i.filename) for i in infos}
  done, failed = 0, []
  for name, p in sheets:
    def fix(m):
      nonlocal done
      attrs, body = m.group(1), m.group(3) or ""
      if "<f" not in body:
        return m.group(0)
      ref = re.search(r'\br="([A-Z]+\d+)"', attrs).group(1)
      try:
        v = book.value(name, ref)
      except (XlError, ZeroDivisionError, ValueError, OverflowError, RecursionError) as exc:
        failed.append(f"{name}!{ref}: {str(exc) or type(exc).__name__}")
        return m.group(0)
      t, vtext = cached(v)
      attrs = re.sub(r'\s+t="[^"]*"', "", attrs) + (f' t="{t}"' if t else "")
      fpart = re.search(r"<f\b[^>]*/>|<f\b[^>]*>.*?</f>", body, re.S).group(0)
      done += 1
      return f"<c{attrs}>{fpart}<v>{vtext}</v></c>"
    xmls[p] = CELL_RE.sub(fix, xmls[p])
  for p, xml in xmls.items():
    blobs[p] = xml.encode("utf-8")
  # make Excel/LibreOffice recalculate on open as well
  if "xl/workbook.xml" in blobs:
    wbx = blobs["xl/workbook.xml"].decode("utf-8")
    if "<calcPr" in wbx:
      wbx = re.sub(r"<calcPr\b", '<calcPr fullCalcOnLoad="1"', wbx, count=1) if "fullCalcOnLoad" not in wbx else wbx
    else:
      wbx = wbx.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
    blobs["xl/workbook.xml"] = wbx.encode("utf-8")
  fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=os.path.dirname(os.path.abspath(path)))
  os.close(fd)
  with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
    for i in infos:
      if i.filename in blobs:
        out.writestr(i, blobs[i.filename])
  shutil.move(tmp, path)
  return done, failed


def main():
  if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(2)
  sys.setrecursionlimit(20000)
  for path in sys.argv[1:]:
    done, failed = recalc(path)
    print(f"{path}: stored values for {done} formula cell(s); {len(failed)} could not be evaluated")
    for f in failed[:30]:
      print("  ", f)


if __name__ == "__main__":
  main()
