"""Independent checker for an IFC model (needs ifcopenshell; numpy optional).

Reports what a reviewer or an automated checker would look at first:
  - schema, length unit and its scale to metres, raw placement coordinates as stored in the file
  - EXPRESS/schema validation messages (ifcopenshell.validate)
  - element counts by class, PredefinedType and ObjectType; property sets and their properties per class
  - spatial containment: elements not contained in any spatial element, and where elements are contained
  - geometry: bounding boxes in metres, hard clashes between elements (bounding-box overlap deeper than --tol),
    reported separately for pairs within one system/run (joints) and pairs across different elements
  - connectivity of distribution elements per system (or per Name prefix when no system is assigned): elements are
    linked when their boxes touch within --gap or their ports are connected; isolated pieces are listed

Bounding boxes over-approximate round and sloped solids, so a box clash is a candidate to inspect, not proof.

Usage: python3 ifc_check.py model.ifc [--tol 0.002] [--gap 0.005] [--max 25]
"""

import argparse
import collections
import re
import sys


def load_geometry(f):
  import ifcopenshell.geom
  settings = ifcopenshell.geom.settings()
  settings.set(settings.USE_WORLD_COORDS, True)
  boxes = {}
  it = ifcopenshell.geom.iterator(settings, f, include=f.by_type("IfcProduct"))
  if not it.initialize():
    return boxes
  while True:
    shape = it.get()
    v = shape.geometry.verts
    if v:
      xs, ys, zs = v[0::3], v[1::3], v[2::3]
      boxes[shape.id] = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    if not it.next():
      break
  return boxes


def overlap(a, b):
  """Smallest penetration depth along the three axes (negative = gap)."""
  return min(min(a[3], b[3]) - max(a[0], b[0]), min(a[4], b[4]) - max(a[1], b[1]), min(a[5], b[5]) - max(a[2], b[2]))


def pairs_within(boxes, ids, reach):
  """Candidate pairs whose boxes come within `reach` (sweep along x)."""
  order = sorted(ids, key=lambda i: boxes[i][0])
  out = []
  for k, i in enumerate(order):
    bi = boxes[i]
    for j in order[k + 1:]:
      bj = boxes[j]
      if bj[0] > bi[3] + reach:
        break
      if overlap(bi, bj) > -reach:
        out.append((i, j))
  return out


def label(e):
  name = getattr(e, "Name", None) or ""
  return f"#{e.id()} {e.is_a()}{(' ' + repr(name)) if name else ''}"


def group_of(e, systems):
  if e.id() in systems:
    return systems[e.id()]
  name = getattr(e, "Name", None) or ""
  m = re.match(r"[A-Za-z]+[-_ ]?\d*", name)
  return f"name prefix {m.group(0)!r}" if m else "(no system, no name)"


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("path")
  ap.add_argument("--tol", type=float, default=0.002, help="clash depth tolerance in metres")
  ap.add_argument("--gap", type=float, default=0.005, help="touch distance for connectivity in metres")
  ap.add_argument("--max", type=int, default=25, help="items listed per finding")
  a = ap.parse_args()

  import ifcopenshell
  import ifcopenshell.util.element as uel
  import ifcopenshell.util.unit as uunit

  f = ifcopenshell.open(a.path)
  print(f"# {a.path}\nschema: {f.schema}")
  scale = uunit.calculate_unit_scale(f)
  units = [u for u in f.by_type("IfcSIUnit") if u.UnitType == "LENGTHUNIT"]
  print(f"length unit: {units[0].Prefix or ''}{units[0].Name if units else '?'} (1 file unit = {scale} m)"
        if units else f"length unit: not an SI unit (scale {scale})")
  pts = []
  for lp in f.by_type("IfcLocalPlacement")[:2000]:
    rel = lp.RelativePlacement
    loc = getattr(rel, "Location", None)
    if loc is not None and getattr(loc, "Coordinates", None):
      pts.append(loc.Coordinates)
  if pts:
    for axis, name in enumerate("xyz"):
      vals = [p[axis] for p in pts if len(p) > axis]
      if vals:
        print(f"raw placement {name} (file units, relative): {min(vals):.4g} .. {max(vals):.4g}")

  print("\n## validation")
  try:
    import ifcopenshell.validate as val
    import logging

    class Collect(logging.Handler):
      def __init__(self):
        super().__init__()
        self.msgs = []

      def emit(self, record):
        self.msgs.append(record.getMessage())

    h = Collect()
    log = logging.getLogger("ifc_check_validate")
    log.addHandler(h)
    log.setLevel(logging.DEBUG)
    log.propagate = False
    try:
      val.validate(f, log, express_rules=True)
    except TypeError:
      val.validate(f, log)
    print(f"{len(h.msgs)} message(s)")
    for m in h.msgs[:a.max]:
      print("  ", m[:300])
  except Exception as exc:
    print(f"validation not run: {type(exc).__name__}: {exc}")

  products = [e for e in f.by_type("IfcProduct") if not e.is_a("IfcSpatialElement") and not e.is_a("IfcAnnotation")
              and not e.is_a("IfcGrid") and not e.is_a("IfcPort")]
  spatial = collections.Counter(e.is_a() for e in f.by_type("IfcSpatialElement"))
  print("\n## spatial structure: " + (", ".join(f"{n} {c}" for c, n in sorted(spatial.items())) or "none"))
  print(f"\n## elements ({len(products)})")
  counts = collections.Counter()
  for e in products:
    pt = getattr(e, "PredefinedType", None)
    ot = getattr(e, "ObjectType", None)
    counts[(e.is_a(), pt, ot if pt in (None, "USERDEFINED", "NOTDEFINED") else None)] += 1
  for (cls, pt, ot), n in sorted(counts.items(), key=lambda x: (x[0][0], str(x[0][1]), str(x[0][2]))):
    print(f"  {n:5d}  {cls}" + (f" / {pt}" if pt else "") + (f" / ObjectType {ot!r}" if ot else ""))

  print("\n## property sets by class")
  psets = collections.defaultdict(lambda: collections.defaultdict(set))
  for e in products:
    for pname, props in (uel.get_psets(e) or {}).items():
      psets[e.is_a()][pname] |= {k for k in props if k != "id"}
  for cls in sorted(psets):
    for pname in sorted(psets[cls]):
      print(f"  {cls}: {pname} [{', '.join(sorted(psets[cls][pname]))[:300]}]")
  missing = sorted({e.is_a() for e in products} - set(psets))
  if missing:
    print(f"  classes with no property set: {', '.join(missing)}")

  print("\n## spatial containment")
  where = collections.Counter()
  loose = []
  for e in products:
    c = uel.get_container(e)
    if c is None and not uel.get_aggregate(e):
      loose.append(e)
    else:
      where[c.is_a() if c is not None else "aggregated part"] += 1
  for k, n in where.most_common():
    print(f"  {n:5d} in {k}")
  print(f"  {len(loose)} element(s) neither contained nor aggregated" + (":" if loose else ""))
  for e in loose[:a.max]:
    print("    ", label(e))

  print("\n## geometry")
  try:
    boxes = load_geometry(f)
  except Exception as exc:
    print(f"geometry not processed: {type(exc).__name__}: {exc}")
    return
  ids = [e.id() for e in products if e.id() in boxes]
  print(f"{len(ids)} of {len(products)} elements have geometry")
  if ids:
    lo = [min(boxes[i][k] for i in ids) for k in range(3)]
    hi = [max(boxes[i][k + 3] for i in ids) for k in range(3)]
    print("model extent (m): " + ", ".join(f"{n} {l:.3f}..{h:.3f}" for n, l, h in zip("xyz", lo, hi)))

  systems = {}
  for rel in f.by_type("IfcRelAssignsToGroup"):
    g = rel.RelatingGroup
    if g.is_a("IfcSystem") or g.is_a("IfcGroup"):
      for o in rel.RelatedObjects:
        systems.setdefault(o.id(), f"{g.is_a()} {g.Name!r}")
  ent = {e.id(): e for e in products}
  clashes, joints = [], 0
  for i, j in pairs_within(boxes, ids, 0.0):
    d = overlap(boxes[i], boxes[j])
    if d <= a.tol:
      continue
    if group_of(ent[i], systems) == group_of(ent[j], systems) and ent[i].is_a("IfcDistributionElement") \
        and ent[j].is_a("IfcDistributionElement"):
      joints += 1
      continue
    clashes.append((d, i, j))
  clashes.sort(reverse=True)
  print(f"\nbox clashes deeper than {a.tol} m between different elements: {len(clashes)}"
        f" (plus {joints} overlaps inside one distribution system, usually joints)")
  for d, i, j in clashes[:a.max]:
    print(f"   {d * 1000:8.1f} mm  {label(ent[i])}  x  {label(ent[j])}")

  # networks: elements assigned to a system, plus segments and fittings (runs) even without one
  dist = [i for i in ids if i in systems or ent[i].is_a("IfcFlowSegment") or ent[i].is_a("IfcFlowFitting")
          or any(ent[i].is_a(c) for c in ("IfcPipeSegment", "IfcDuctSegment", "IfcCableCarrierSegment",
                                          "IfcCableSegment", "IfcPipeFitting", "IfcDuctFitting",
                                          "IfcCableCarrierFitting", "IfcCableFitting"))]
  if dist:
    print("\n## connectivity of distribution elements")
    parent = {i: i for i in dist}

    def find(x):
      while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
      return x

    byg = collections.defaultdict(list)
    for i in dist:
      byg[group_of(ent[i], systems)].append(i)
    for g, members in byg.items():
      for i, j in pairs_within(boxes, members, a.gap):
        parent[find(i)] = find(j)
    for rel in f.by_type("IfcRelConnectsPorts"):
      try:
        pa = rel.RelatingPort
        pb = rel.RelatedPort
        ea = [r.RelatedElement for r in getattr(pa, "ContainedIn", []) or []] + \
             [r.RelatingObject for r in getattr(pa, "Nests", []) or []]
        eb = [r.RelatedElement for r in getattr(pb, "ContainedIn", []) or []] + \
             [r.RelatingObject for r in getattr(pb, "Nests", []) or []]
        for p in ea:
          for q in eb:
            if p.id() in parent and q.id() in parent:
              parent[find(p.id())] = find(q.id())
      except Exception:
        pass
    for g, members in sorted(byg.items()):
      comps = collections.defaultdict(list)
      for i in members:
        comps[find(i)].append(i)
      sizes = sorted((len(v) for v in comps.values()), reverse=True)
      print(f"  {g}: {len(members)} element(s) in {len(comps)} connected piece(s); sizes {sizes[:10]}")
      if len(comps) > 1:
        for v in sorted(comps.values(), key=len)[:min(5, len(comps) - 1)]:
          print("     isolated:", ", ".join(label(ent[i]) for i in v[:4]) + (" ..." if len(v) > 4 else ""))


if __name__ == "__main__":
  sys.exit(main())
