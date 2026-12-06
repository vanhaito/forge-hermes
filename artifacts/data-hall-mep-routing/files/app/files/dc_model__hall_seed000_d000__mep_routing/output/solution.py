#!/usr/bin/env python3
"""Coordinated MEP model of DATA HALL 1 (dc_model hall_seed000_d000) -- IFC4, millimetres.

Self-contained: every value below was read off the seven drawing sheets (A-101, A-301, A-601,
A-602, M-101, E-101, F-101) and is baked in as a literal; the PNGs are never opened here.

Usage:  python3 solution.py [out.ifc]      (default: model.ifc next to this script)

Coordinate system: origin = south-west interior corner of the hall (A-101 note 3), +X east,
+Y north (A-601 note 4: NORTH = +Y), Z = elevation relative to finished floor FFL +-0
(top of the 35 mm access-floor panel, A-301 note 1 / A-602 general construction data).

Background rebuilt: 128 racks (IfcFurniture/USERDEFINED/"Rack"), 6 structural columns, 18 in-row
+ 4 perimeter CRAHs, 6 PDUs, access floor, cold-aisle containment (roofs + end doors) and all 79
sprinkler heads.  Routed services (straight, axis-aligned segments, one element per segment):
  * CT-1 telecom cable tray 603 x 127  - overhead, upper tier   (top +3090)
  * CHW-1 chilled water DN100, OD 114.3 + 25.4 insulation = 165.1 - overhead, lower tier (CL +2730)
  * BW-1 power busway 128 x 147        - under-floor plenum      (top -150)
All three enter at the west-wall entry marked on M-101 / E-101 (x=0, y=9900).
"""
import json
import math
import os
import sys
import uuid

import numpy as np
import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.guid

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "model.ifc")

# ----------------------------------------------------------------------------------------------
# 1. DRAWING DATA (literals)
# ----------------------------------------------------------------------------------------------
HALL_X, HALL_Y = 27000.0, 21000.0          # A-101 / M-101: 45 x 35 tiles of 600
TILE = 600.0                               # A-101 note 3, A-602 access floor panel 600 tile
FFL = 0.0                                  # A-602: finished floor +-0 (top of access-floor panel)
FLOOR_THK = 35.0                           # A-602 / A-301 note 6: 35 mm panel
SLAB_TOP = -900.0                          # A-602: top of structural slab -900 (plenum)
SOFFIT = 3600.0                            # A-602 / A-301: ceiling slab soffit +3600
MIN_CLEAR = 2600.0                         # A-602 / A-301: minimum clear height 2600
DEFLECTOR_BELOW_SOFFIT = 25.4              # A-301: deflector plane 25.4 below soffit
STANDOFF = 460.0                           # A-602 / A-301 / F-101 note 5: 460 clear below deflector
CEIL_DEFLECTOR = SOFFIT - DEFLECTOR_BELOW_SOFFIT          # 3574.6
STANDOFF_PLANE = CEIL_DEFLECTOR - STANDOFF                # 3114.6
INAISLE_DEFLECTOR = 1890.0                 # A-301: in-aisle head +1890 (hangs from roof soffit)
UNDERFLOOR_CLEAR = 20.0                    # A-301 note 3: 20 min below underside of floor panel
PDU_DEDICATED = 1800.0                     # E-101 note 7 / M-101 note 5 (NFPA 70 110.26(E))
TRAY_BUSWAY_SEP = 300.0                    # E-101 note 6 / A-602 CT-1 "300 from power"

# Structural grid (A-101 dims 8400 c/c, columns 600 sq, FFL -> soffit, A-301 note 4)
COL_X = (8400.0, 16800.0, 25200.0)
COL_Y = (8400.0, 16800.0)
COL_SIZE = 600.0

# Cabinet type schedule (A-601)
CAB_TYPES = {
    "C1": dict(width=600.0, depth=1200.0, ru=42, desc="SERVER CABINET, 600 WIDE", symbol="STANDARD OUTLINE"),
    "N1": dict(width=800.0, depth=1200.0, ru=42, desc="DISTRIBUTOR CABINET, 800 WIDE", symbol="HEAVY OUTLINE"),
}
CAB_HEIGHT = 2000.0
CAB_KW = 8.0
CAB_LOAD_KG = 1363.0
CROSS_AISLE_EAST = 11400.0   # A-101 note 6: cross-aisle east edge common to every row (CA term)

# Cabinet schedule (A-601): first tile (SW corner) / last tile / bay sequence west->east / facing
ROWS = [
    # row, first, last, qty, sequence, front faces
    ("A", "D05", "AF05", 22, "4C1·CU·3C1·N1·3C1·CU·CA·6C1·SP·CU·5C1", "SOUTH"),
    ("B", "D10", "AG10", 23, "4C1·CU·5C1·2N1·CU·CA·7C1·SP·CU·5C1", "NORTH"),
    ("C", "D14", "AF14", 18, "3C1·CU·6C1·2—600·CU·CA·N1·4C1·CU·SP·C1·2—600·3C1", "SOUTH"),
    ("D", "D19", "AG19", 23, "4C1·CU·3C1·2N1·2C1·CU·CA·7C1·SP·CU·5C1", "NORTH"),
    ("E", "D23", "AF23", 22, "4C1·CU·5C1·N1·C1·CU·CA·6C1·SP·CU·5C1", "SOUTH"),
    ("F", "D28", "AG28", 20, "4C1·CU·5C1·2—600·CU·CA·2N1·5C1·SP·—600·CU·4C1", "NORTH"),
]

# CRAH schedule (A-601)
CRAH_INROW = dict(width=600.0, depth=1200.0, height=2000.0, kw=50.0, airflow=9000.0, chw="DN50")
CRAH_PERIM = dict(width=1200.0, depth=900.0, height=2000.0, kw=100.0, airflow=20000.0, chw="DN100",
                  tiles=("B01", "P01", "AC01", "AQ01"), faces="NORTH")

# PDU schedule (A-601) + E-101: 762 x 813 x 1959, 225 kVA, front flush with the row front face;
# west face = row east end + 1800 (E-101 / A-101 plan positions).
PDU = dict(width=762.0, depth=813.0, height=1959.0, kva=225.0, front_clear=900.0, offset=1800.0,
           tiles=("AJ05", "AK10", "AJ14", "AK19", "AJ23", "AK28"))

# Cold-aisle containment schedule (A-602) + A-101 contained-aisle-end marks + F-101
CONT = dict(roof_width=1400.0, roof_thk=55.5, roof_underside=2000.0, door_thk=60.0, door_h=2055.5,
            aisles=(("CAC-BC", "B", "C"), ("CAC-DE", "D", "E")),
            segments=((1800.0, 10200.0), (11400.0, 19800.0)))

# Pathway section schedule (A-602) + E-101 / M-101 notes
TRAY_W, TRAY_H = 603.0, 127.0              # CT-1 telecom cable tray, ladder, 603 W x 127 H outside
BUS_W, BUS_H = 128.0, 147.0                # BW-1 busway 128 W x 147 H, supports <= 1500
PIPE_OD, INSUL = 114.3, 25.4               # CHW-1 DN100 steel, OD 114.3, insulation 25.4 min
PIPE_ENV_D = PIPE_OD + 2 * INSUL           # 165.1 envelope used for the solid (insulation counts)

# Service entry (M-101 CHW S&R entry; E-101 busway feed + telecom riser entry) - west wall
ENTRY = (0.0, 9900.0)

# Sprinklers (F-101): ceiling grid 3000 x 3000 from 1500; heads at columns relocated clear
CEIL_GRID_X = [1500.0 + 3000.0 * i for i in range(9)]
CEIL_GRID_Y = [1500.0 + 3000.0 * j for j in range(7)]
HEAD_RELOCATED = {(16500.0, 16500.0): (16440.0, 16500.0), (25500.0, 16500.0): (25500.0, 16440.0)}
HEAD_DIA = 80.0

# ----------------------------------------------------------------------------------------------
# 2. ROUTING DESIGN (tiers + plan paths)
# ----------------------------------------------------------------------------------------------
TRAY_TOP = 3090.0                          # <= standoff plane 3114.6 (24.6 margin)
TRAY_Z = TRAY_TOP - TRAY_H / 2             # 3026.5 centreline
CHW_Z = 2730.0                             # envelope 2647.45 .. 2812.55 (>= 2600 headroom)
BUS_TOP = -150.0                           # <= -55 (20 below panel underside)
BUS_Z = BUS_TOP - BUS_H / 2                # -223.5 centreline
TRUNK_X = 1490.0                           # N-S trunks in the west service strip (A-101 key note 2)
BRANCH_Y = {"AB": 4500.0, "CD": 9900.0, "EF": 15300.0}   # over hot-aisle centres (1500 to both rows)
BRANCH_END_X = 17200.0                     # >= 83 % of every row length covered in projection
PERIM_Y = 1650.0                           # CHW perimeter header: centre of the south cold aisle
PERIM_END_X = 24800.0                      # reaches CRAH-P04 (1562 plan / 2330 3-D to mid-height centre)


def tile_to_xy(tile):
    """Tile address -> SW corner (A-101 note 3: columns lettered A.. eastward, rows numbered northward)."""
    letters = "".join(ch for ch in tile if ch.isalpha())
    num = int("".join(ch for ch in tile if ch.isdigit()))
    col = 0
    for ch in letters:
        col = col * 26 + (ord(ch) - 64)
    return (col - 1) * TILE, (num - 1) * TILE


def xy_to_tile(x, y):
    col = int(math.floor(x / TILE)) + 1
    s = ""
    while col > 0:
        col, r = divmod(col - 1, 26)
        s = chr(65 + r) + s
    return "%s%02d" % (s, int(math.floor(y / TILE)) + 1)


def parse_row(row, first, last, qty, seq, faces):
    x0, y0 = tile_to_xy(first)
    depth = 1200.0
    bays = []
    x = x0
    for term in seq.split("·"):
        term = term.strip()
        n = 1
        k = 0
        while k < len(term) and term[k].isdigit():
            k += 1
        if k:                                   # leading count repeats the term (A-601 note 3)
            n = int(term[:k])
            term = term[k:]
        for _ in range(n):
            if term in CAB_TYPES:
                w = CAB_TYPES[term]["width"]
                bays.append(("RACK", term, x, w))
            elif term == "CU":
                w = CRAH_INROW["width"]
                bays.append(("CRAH", "CU", x, w))
            elif term == "SP":
                w = 600.0
                bays.append(("SPARE", "SP", x, w))
            elif term.startswith("—"):
                w = float(term[1:])
                bays.append(("OMIT", term, x, w))
            elif term == "CA":
                w = CROSS_AISLE_EAST - x
                bays.append(("CROSS", "CA", x, w))
            else:
                raise ValueError(term)
            x += w
    racks = [b for b in bays if b[0] == "RACK"]
    assert len(racks) == qty, (row, len(racks), qty)
    lx, ly = tile_to_xy(last)
    assert lx <= racks[-1][2] < lx + TILE and ly <= y0 < ly + TILE, (row, racks[-1][2], last)
    return dict(row=row, y0=y0, y1=y0 + depth, yc=y0 + depth / 2, x0=x0, x1=x, faces=faces, bays=bays,
                first=first, last=last, qty=qty, seq=seq)


ROWDATA = [parse_row(*r) for r in ROWS]
ROW = {r["row"]: r for r in ROWDATA}


def build_routes():
    """Return {service: [segment dict]} with exact centreline end points (mm)."""
    def seg(p, q):
        return dict(p=tuple(float(v) for v in p), q=tuple(float(v) for v in q))

    nets = {}
    for svc, z in (("TRAY", TRAY_Z), ("BUSWAY", BUS_Z), ("CHW", CHW_Z)):
        e = (ENTRY[0], ENTRY[1], z)
        j = (TRUNK_X, BRANCH_Y["CD"], z)
        s = [
            seg(e, j),                                                        # entry -> trunk node
            seg(j, (BRANCH_END_X, BRANCH_Y["CD"], z)),                        # C/D branch
            seg(j, (TRUNK_X, BRANCH_Y["AB"], z)),                             # trunk south
            seg(j, (TRUNK_X, BRANCH_Y["EF"], z)),                             # trunk north
            seg((TRUNK_X, BRANCH_Y["AB"], z), (BRANCH_END_X, BRANCH_Y["AB"], z)),   # A/B branch
            seg((TRUNK_X, BRANCH_Y["EF"], z), (BRANCH_END_X, BRANCH_Y["EF"], z)),   # E/F branch
        ]
        s[0]["role"] = "ENTRY + C/D BRANCH (WEST)"
        s[1]["role"] = "C/D BRANCH - SERVES ROWS C, D"
        s[2]["role"] = "TRUNK SOUTH (WEST SERVICE STRIP)"
        s[3]["role"] = "TRUNK NORTH (WEST SERVICE STRIP)"
        s[4]["role"] = "A/B BRANCH - SERVES ROWS A, B"
        s[5]["role"] = "E/F BRANCH - SERVES ROWS E, F"
        s[0]["serves"] = "ENTRY"
        s[1]["serves"] = "C,D"
        s[2]["serves"] = ""
        s[3]["serves"] = ""
        s[4]["serves"] = "A,B"
        s[5]["serves"] = "E,F"
        if svc == "CHW":
            a = (TRUNK_X, BRANCH_Y["AB"], z)
            b = (TRUNK_X, PERIM_Y, z)
            s.append(dict(seg(a, b), role="TRUNK SOUTH EXTENSION TO PERIMETER HEADER", serves=""))
            s.append(dict(seg(b, (PERIM_END_X, PERIM_Y, z)),
                          role="PERIMETER HEADER - CRAH-P01..P04 AND ROW A", serves="A,P01,P02,P03,P04"))
        nets[svc] = s
    return nets


ROUTES = build_routes()

# ----------------------------------------------------------------------------------------------
# 3. IFC HELPERS
# ----------------------------------------------------------------------------------------------
NS = uuid.UUID("6f1c2b9e-1d0a-4c55-9a3e-3b6a51d0c000")


def gid(key):
    return ifcopenshell.guid.compress(uuid.uuid5(NS, key).hex)


f = ifcopenshell.api.project.create_file(version="IFC4")
f.header.file_name.name = os.path.basename(OUT_PATH)
f.header.file_name.time_stamp = "2026-12-05T00:00:00"
f.header.file_name.author = ("MEP coordinator",)
f.header.file_name.organization = ("Meridian Data Center - Phase 1",)
f.header.file_name.preprocessor_version = "IfcOpenShell %s" % ifcopenshell.version
f.header.file_name.originating_system = "solution.py (dc_model hall_seed000_d000)"
f.header.file_name.authorization = "none"
f.header.file_description.description = ("ViewDefinition [DesignTransferView]",)

project = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="MERIDIAN DATA CENTER - DATA HALL 1")
project.GlobalId = gid("project")
project.Description = "Coordinated overhead/under-floor MEP model rebuilt from drawing set A-101..F-101"
length_unit = f.createIfcSIUnit(None, "LENGTHUNIT", "MILLI", "METRE")          # project unit: millimetre
area_unit = f.createIfcSIUnit(None, "AREAUNIT", None, "SQUARE_METRE")
vol_unit = f.createIfcSIUnit(None, "VOLUMEUNIT", None, "CUBIC_METRE")
angle_unit = f.createIfcSIUnit(None, "PLANEANGLEUNIT", None, "RADIAN")
project.UnitsInContext = f.createIfcUnitAssignment([length_unit, area_unit, vol_unit, angle_unit])
ctx_model = ifcopenshell.api.context.add_context(f, context_type="Model")
ctx_body = ifcopenshell.api.context.add_context(f, context_type="Model", context_identifier="Body",
                                                target_view="MODEL_VIEW", parent=ctx_model)
ctx_axis = ifcopenshell.api.context.add_context(f, context_type="Model", context_identifier="Axis",
                                                target_view="GRAPH_VIEW", parent=ctx_model)

ORIGIN3 = f.createIfcCartesianPoint((0.0, 0.0, 0.0))
DIR_Z = f.createIfcDirection((0.0, 0.0, 1.0))
DIR_X = f.createIfcDirection((1.0, 0.0, 0.0))
_dirs = {}


def direction(v):
    v = tuple(float(round(c, 9)) for c in v)
    if v not in _dirs:
        _dirs[v] = f.createIfcDirection(v)
    return _dirs[v]


def axis3(pt, z=(0.0, 0.0, 1.0), x=(1.0, 0.0, 0.0)):
    return f.createIfcAxis2Placement3D(f.createIfcCartesianPoint(tuple(float(c) for c in pt)),
                                       direction(z), direction(x))


def local_placement(rel, pt, xdir=(1.0, 0.0, 0.0)):
    return f.createIfcLocalPlacement(rel, axis3(pt, (0.0, 0.0, 1.0), xdir))


site = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSite", name="MERIDIAN DATA CENTER SITE")
site.GlobalId = gid("site")
building = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuilding", name="MERIDIAN DATA CENTER")
building.GlobalId = gid("building")
storey = ifcopenshell.api.root.create_entity(f, ifc_class="IfcBuildingStorey", name="DATA HALL LEVEL (FFL +-0)")
storey.GlobalId = gid("storey")
storey.Elevation = 0.0
space = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSpace", name="DATA HALL 1")
space.GlobalId = gid("space")
space.LongName = "DATA HALL 1 - PHASE 1 (27000 x 21000, FFL +-0, soffit +3600)"
space.PredefinedType = "INTERNAL"
ifcopenshell.api.aggregate.assign_object(f, products=[site], relating_object=project)
ifcopenshell.api.aggregate.assign_object(f, products=[building], relating_object=site)
ifcopenshell.api.aggregate.assign_object(f, products=[storey], relating_object=building)
ifcopenshell.api.aggregate.assign_object(f, products=[space], relating_object=storey)
for _rel in f.by_type("IfcRelAggregates"):          # deterministic GUIDs for API-made relations
    _rel.GlobalId = gid("agg:%s" % _rel.RelatingObject.GlobalId)
# placements are created after the aggregation calls (the API may rebuild placements on assignment)
SITE_PL = f.createIfcLocalPlacement(None, axis3((0, 0, 0)))
BUILDING_PL = f.createIfcLocalPlacement(SITE_PL, axis3((0, 0, 0)))
STOREY_PL = f.createIfcLocalPlacement(BUILDING_PL, axis3((0, 0, 0)))
SPACE_PL = f.createIfcLocalPlacement(STOREY_PL, axis3((0, 0, 0)))
site.ObjectPlacement = SITE_PL
building.ObjectPlacement = BUILDING_PL
storey.ObjectPlacement = STOREY_PL
space.ObjectPlacement = SPACE_PL

ELEMENTS = []          # contained in storey
PSETS = []             # (product, name, props)


def prop_value(v, kind=None):
    if kind == "len":
        return f.createIfcLengthMeasure(round(float(v), 3))
    if isinstance(v, bool):
        return f.createIfcBoolean(v)
    if isinstance(v, int):
        return f.createIfcInteger(v)
    if isinstance(v, float):
        return f.createIfcReal(round(v, 3))
    s = str(v)
    return f.createIfcText(s) if len(s) > 255 else f.createIfcLabel(s)


LEN_KEYS = ("Width", "Depth", "Height", "Length", "Elevation", "Thickness", "Diameter", "Clearance", "X", "Y",
            "Z", "Size", "Space", "Spacing", "Offset")


def add_pset(product, name, props):
    PSETS.append((product, name, props))


def flush_psets():
    for i, (product, name, props) in enumerate(PSETS):
        hp = []
        for k, v in props.items():
            if v is None:
                continue
            kind = "len" if (isinstance(v, (int, float)) and not isinstance(v, bool)
                             and any(t in k for t in LEN_KEYS) and not k.endswith("Count")) else None
            hp.append(f.createIfcPropertySingleValue(k, None, prop_value(v, kind), None))
        ps = f.createIfcPropertySet(gid("pset:%s:%s" % (product.GlobalId, name)), None, name, None, hp)
        f.createIfcRelDefinesByProperties(gid("rdp:%s:%s" % (product.GlobalId, name)), None, None, None,
                                          [product], ps)


def body_rep(items):
    return f.createIfcProductDefinitionShape(None, None, [
        f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", items)])


def rect_solid(w, d, h, z0=0.0, cx=0.0, cy=0.0):
    """Box w (local X) x d (local Y) x h, base at z0, centred on (cx, cy) in the element's local frame."""
    prof = f.createIfcRectangleProfileDef("AREA", None,
                                          f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None),
                                          float(w), float(d))
    return f.createIfcExtrudedAreaSolid(prof, axis3((cx, cy, z0)), DIR_Z, float(h))


CATEGORY = {"IfcFurniture": "RACK", "IfcUnitaryEquipment": "CRAH", "IfcElectricDistributionBoard": "PDU",
            "IfcColumn": "COLUMN", "IfcSlab": "ACCESS FLOOR", "IfcBuildingElementProxy": "CONTAINMENT",
            "IfcFireSuppressionTerminal": "SPRINKLER HEAD", "IfcCableCarrierSegment": "CABLE TRAY",
            "IfcCableSegment": "BUSWAY", "IfcPipeSegment": "CHILLED WATER PIPE"}


def make_product(cls, key, name, predefined=None, object_type=None, tag=None, description=None):
    e = f.create_entity(cls, GlobalId=gid(key), Name=name)
    add_pset(e, "Pset_DCM_Element", {"Category": CATEGORY.get(cls, object_type or cls), "Tag": tag or name,
                                     "IfcClass": cls, "PredefinedType": predefined or "NOTDEFINED",
                                     "ObjectType": object_type or "", "Model": "dc_model hall_seed000_d000"})
    if description:
        e.Description = description
    if object_type:
        e.ObjectType = object_type
    if predefined:
        e.PredefinedType = predefined
    if tag is not None and hasattr(e, "Tag"):
        e.Tag = tag
    ELEMENTS.append(e)
    return e


FACING_XDIR = {"NORTH": (1.0, 0.0, 0.0), "SOUTH": (-1.0, 0.0, 0.0),
               "EAST": (0.0, -1.0, 0.0), "WEST": (0.0, 1.0, 0.0)}
FACING_ANGLE = {"NORTH": 0.0, "SOUTH": 180.0, "EAST": -90.0, "WEST": 90.0}
FRONT_DIR = {"NORTH": "+Y", "SOUTH": "-Y", "EAST": "+X", "WEST": "-X"}


def place_box(e, xc, yc, w, d, h, faces):
    """Footprint w (along X) x d (along Y) centred on (xc, yc); local +Y = equipment front.
    Facing rotation is about the footprint centre (placement origin = footprint centre)."""
    e.ObjectPlacement = local_placement(STOREY_PL, (xc, yc, 0.0), FACING_XDIR[faces])
    if faces in ("NORTH", "SOUTH"):
        lw, ld = w, d
    else:
        lw, ld = d, w
    e.Representation = body_rep([rect_solid(lw, ld, h)])


# ----------------------------------------------------------------------------------------------
# 4. BACKGROUND MODEL
# ----------------------------------------------------------------------------------------------
# 4.1 access floor (35 mm panel, top at FFL +-0, room outline)
floor = make_product("IfcSlab", "accessfloor", "ACCESS FLOOR (35 THK PANEL, FFL +-0)", "FLOOR", "AccessFloor",
                     tag="AF-1")
floor.ObjectPlacement = local_placement(STOREY_PL, (0.0, 0.0, FFL - FLOOR_THK))
floor.Representation = body_rep([rect_solid(HALL_X, HALL_Y, FLOOR_THK, 0.0, HALL_X / 2, HALL_Y / 2)])
add_pset(floor, "Pset_DCM_AccessFloor", {
    "PanelThickness": FLOOR_THK, "TileSize": TILE, "TopElevation": FFL, "UndersideElevation": FFL - FLOOR_THK,
    "StructuralSlabTopElevation": SLAB_TOP, "PlenumDepth": FFL - FLOOR_THK - SLAB_TOP,
    "GridOrigin": "SW interior corner; columns lettered A.. eastward, rows numbered northward",
    "Source": "A-602 general construction data; A-301 note 6; A-101 note 3"})
add_pset(floor, "Pset_SlabCommon", {"IsExternal": False, "LoadBearing": False})

# 4.2 structural columns (FFL -> soffit, hard obstructions at every elevation)
for i, cx in enumerate(COL_X):
    for j, cy in enumerate(COL_Y):
        tag = "COL-%d%s" % (i + 1, "AB"[j])
        c = make_product("IfcColumn", "col:%s" % tag, "STRUCTURAL COLUMN %s" % tag, "COLUMN", "StructuralColumn",
                         tag=tag)
        c.ObjectPlacement = local_placement(STOREY_PL, (cx, cy, 0.0))
        c.Representation = body_rep([rect_solid(COL_SIZE, COL_SIZE, SOFFIT - FFL)])
        add_pset(c, "Pset_DCM_Column", {"Tag": tag, "GridX": cx, "GridY": cy, "SizeX": COL_SIZE, "SizeY": COL_SIZE,
                                        "BaseElevation": FFL, "TopElevation": SOFFIT,
                                        "Source": "A-101 structural grid 8400 c/c; A-301 note 4"})
        add_pset(c, "Pset_ColumnCommon", {"Reference": tag, "LoadBearing": True, "IsExternal": False})

# 4.3 rows: racks + in-row CRAHs
RACKS = []
CRAHS = []
for r in ROWDATA:
    nrack = ncrah = 0
    for kind, term, x, w in r["bays"]:
        xc = x + w / 2
        if kind == "RACK":
            nrack += 1
            tag = "RACK-%s%02d" % (r["row"], nrack)
            t = CAB_TYPES[term]
            e = make_product("IfcFurniture", "rack:" + tag, tag, "USERDEFINED", "Rack", tag=tag,
                             description=t["desc"])
            place_box(e, xc, r["yc"], t["width"], t["depth"], CAB_HEIGHT, r["faces"])
            add_pset(e, "Pset_DCM_Rack", {
                "Tag": tag, "RackId": tag, "Row": r["row"], "CabinetType": term, "BayIndex": nrack,
                "FrontFaces": r["faces"], "Facing": r["faces"], "FrontDirection": FRONT_DIR[r["faces"]],
                "FacingAngle": FACING_ANGLE[r["faces"]], "Width": t["width"], "Depth": t["depth"],
                "Height": CAB_HEIGHT, "RackUnits": t["ru"], "TileAddress": xy_to_tile(x, r["y0"]),
                "FootprintMinX": x, "FootprintMaxX": x + w, "FootprintMinY": r["y0"], "FootprintMaxY": r["y1"],
                "CentreX": xc, "CentreY": r["yc"], "DesignLoad_kW": CAB_KW, "DesignWeight_kg": CAB_LOAD_KG,
                "Symbol": t["symbol"], "Source": "A-601 cabinet schedule + cabinet type schedule; A-101"})
            RACKS.append(dict(tag=tag, row=r["row"], x0=x, x1=x + w, y0=r["y0"], y1=r["y1"], xc=xc, yc=r["yc"]))
        elif kind == "CRAH":
            ncrah += 1
            tag = "CRAH-%s%02d" % (r["row"], ncrah)
            e = make_product("IfcUnitaryEquipment", "crah:" + tag, tag, "USERDEFINED", "CRAH", tag=tag,
                             description="IN-ROW CRAH (CU bay), CHILLED-WATER CONSUMER")
            place_box(e, xc, r["yc"], CRAH_INROW["width"], CRAH_INROW["depth"], CRAH_INROW["height"], r["faces"])
            add_pset(e, "Pset_DCM_CRAH", {
                "Tag": tag, "Placement": "IN-ROW", "Row": r["row"], "FrontFaces": r["faces"],
                "FacingAngle": FACING_ANGLE[r["faces"]], "Width": CRAH_INROW["width"],
                "Depth": CRAH_INROW["depth"], "Height": CRAH_INROW["height"],
                "CoolingCapacity_kW": CRAH_INROW["kw"], "Airflow_m3h": CRAH_INROW["airflow"],
                "ChilledWaterConnection": CRAH_INROW["chw"], "TileAddress": xy_to_tile(x, r["y0"]),
                "CentreX": xc, "CentreY": r["yc"], "Source": "A-601 CRAH schedule; bay sequence CU term"})
            CRAHS.append(dict(tag=tag, x0=x, x1=x + w, y0=r["y0"], y1=r["y1"], xc=xc, yc=r["yc"]))

# 4.4 perimeter CRAH gallery (south wall, front faces NORTH)
for k, tile in enumerate(CRAH_PERIM["tiles"]):
    tag = "CRAH-P%02d" % (k + 1)
    x0, y0 = tile_to_xy(tile)
    w, d = CRAH_PERIM["width"], CRAH_PERIM["depth"]
    xc, yc = x0 + w / 2, y0 + d / 2
    e = make_product("IfcUnitaryEquipment", "crah:" + tag, tag, "USERDEFINED", "CRAH", tag=tag,
                     description="PERIMETER CRAH, CHILLED-WATER CONSUMER")
    place_box(e, xc, yc, w, d, CRAH_PERIM["height"], CRAH_PERIM["faces"])
    add_pset(e, "Pset_DCM_CRAH", {
        "Tag": tag, "Placement": "PERIMETER", "Row": "", "FrontFaces": CRAH_PERIM["faces"],
        "FacingAngle": FACING_ANGLE[CRAH_PERIM["faces"]], "Width": w, "Depth": d,
        "Height": CRAH_PERIM["height"], "CoolingCapacity_kW": CRAH_PERIM["kw"],
        "Airflow_m3h": CRAH_PERIM["airflow"], "ChilledWaterConnection": CRAH_PERIM["chw"], "TileAddress": tile,
        "CentreX": xc, "CentreY": yc, "Source": "A-601 CRAH schedule (tiles B01 P01 AC01 AQ01); M-101"})
    CRAHS.append(dict(tag=tag, x0=x0, x1=x0 + w, y0=y0, y1=y0 + d, xc=xc, yc=yc))

# 4.5 PDUs (front flush with row front face, west face = row east end + 1800)
PDUS = []
for k, r in enumerate(ROWDATA):
    tag = "PDU-%02d" % (k + 1)
    w, d = PDU["width"], PDU["depth"]
    x0 = r["x1"] + PDU["offset"]
    if r["faces"] == "SOUTH":
        y0 = r["y0"]
    else:
        y0 = r["y1"] - d
    xc, yc = x0 + w / 2, y0 + d / 2
    assert xy_to_tile(x0, y0) == PDU["tiles"][k], (tag, xy_to_tile(x0, y0))
    e = make_product("IfcElectricDistributionBoard", "pdu:" + tag, tag, "USERDEFINED", "PDU", tag=tag,
                     description="POWER DISTRIBUTION UNIT %d kVA SERVING ROW %s" % (PDU["kva"], r["row"]))
    place_box(e, xc, yc, w, d, PDU["height"], r["faces"])
    add_pset(e, "Pset_DCM_PDU", {
        "Tag": tag, "ServesRow": r["row"], "FrontFaces": r["faces"], "FacingAngle": FACING_ANGLE[r["faces"]],
        "Width": w, "Depth": d, "Height": PDU["height"], "Rating_kVA": PDU["kva"],
        "TileAddress": PDU["tiles"][k], "CentreX": xc, "CentreY": yc,
        "DedicatedElectricalSpaceAbove": PDU_DEDICATED,
        "DedicatedSpaceTopElevation": PDU["height"] + PDU_DEDICATED,
        "FrontWorkingClearance": PDU["front_clear"],
        "Source": "A-601 PDU schedule; E-101 notes 7-8; A-101 note 8"})
    PDUS.append(dict(tag=tag, x0=x0, x1=x0 + w, y0=y0, y1=y0 + d, top=PDU["height"]))

# 4.6 cold-aisle containment: roof per segment + end doors (A-602)
CONTAINMENT = []
for ctag, ra, rb in CONT["aisles"]:
    ya, yb = ROW[ra]["y1"], ROW[rb]["y0"]          # aisle between the two front faces
    yc = (ya + yb) / 2
    for si, (sx0, sx1) in enumerate(CONT["segments"]):
        seg_tag = "%s-%s" % (ctag, "WE"[si])
        e = make_product("IfcBuildingElementProxy", "cont:roof:" + seg_tag, "%s ROOF" % seg_tag, "USERDEFINED",
                         "Containment", tag=seg_tag + "-R", description="COLD-AISLE CONTAINMENT ROOF")
        e.ObjectPlacement = local_placement(STOREY_PL, ((sx0 + sx1) / 2, yc, CONT["roof_underside"]))
        e.Representation = body_rep([rect_solid(sx1 - sx0, CONT["roof_width"], CONT["roof_thk"])])
        add_pset(e, "Pset_DCM_Containment", {
            "Tag": seg_tag, "Aisle": ctag, "Rows": "%s,%s" % (ra, rb), "Component": "ROOF",
            "RoofWidth": CONT["roof_width"], "RoofThickness": CONT["roof_thk"],
            "RoofUndersideElevation": CONT["roof_underside"], "RoofTopElevation": CONT["roof_underside"] + CONT["roof_thk"],
            "AisleWidth": yb - ya, "SegmentStartX": sx0, "SegmentEndX": sx1,
            "Source": "A-602 cold-aisle containment schedule; A-101 contained aisle ends"})
        CONTAINMENT.append(dict(tag=seg_tag + "-R", x0=sx0, x1=sx1, y0=yc - CONT["roof_width"] / 2,
                                y1=yc + CONT["roof_width"] / 2, z0=CONT["roof_underside"],
                                z1=CONT["roof_underside"] + CONT["roof_thk"]))
        for end, (dx0, dx1) in (("W", (sx0 - CONT["door_thk"], sx0)), ("E", (sx1, sx1 + CONT["door_thk"]))):
            dtag = "%s-D%s" % (seg_tag, end)
            d = make_product("IfcBuildingElementProxy", "cont:door:" + dtag, "%s END DOOR" % dtag, "USERDEFINED",
                             "Containment", tag=dtag, description="COLD-AISLE CONTAINMENT END DOOR")
            d.ObjectPlacement = local_placement(STOREY_PL, ((dx0 + dx1) / 2, yc, 0.0))
            d.Representation = body_rep([rect_solid(dx1 - dx0, yb - ya, CONT["door_h"])])
            add_pset(d, "Pset_DCM_Containment", {
                "Tag": dtag, "Aisle": ctag, "Rows": "%s,%s" % (ra, rb), "Component": "END DOOR",
                "DoorThickness": CONT["door_thk"], "DoorHeight": CONT["door_h"], "DoorWidth": yb - ya,
                "Source": "A-602 cold-aisle containment schedule (door 60 x 2055.5)"})
            CONTAINMENT.append(dict(tag=dtag, x0=dx0, x1=dx1, y0=ya, y1=yb, z0=0.0, z1=CONT["door_h"]))

# 4.7 sprinkler heads (F-101): 63 ceiling + 16 in-aisle
HEADS = []


def add_head(tag, x, y, deflector, top, kind, relocated=False):
    e = make_product("IfcFireSuppressionTerminal", "head:" + tag, tag, "SPRINKLER", "SprinklerHead", tag=tag,
                     description="%s PENDENT SPRINKLER" % kind)
    e.ObjectPlacement = local_placement(STOREY_PL, (x, y, deflector))
    prof = f.createIfcCircleProfileDef("AREA", None,
                                       f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None),
                                       HEAD_DIA / 2)
    e.Representation = body_rep([f.createIfcExtrudedAreaSolid(prof, axis3((0, 0, 0)), DIR_Z, float(top - deflector))])
    add_pset(e, "Pset_DCM_Sprinkler", {
        "Tag": tag, "HeadType": kind, "X": x, "Y": y, "DeflectorElevation": deflector,
        "StandoffClearance": STANDOFF, "StandoffZoneBottomElevation": deflector - STANDOFF,
        "Relocated": relocated, "Source": "F-101 sprinkler grid; A-301 deflector plane / in-aisle head"})
    HEADS.append(dict(tag=tag, x=x, y=y, deflector=deflector, kind=kind))


n = 0
for j, y in enumerate(CEIL_GRID_Y):
    for i, x in enumerate(CEIL_GRID_X):
        n += 1
        rx, ry = HEAD_RELOCATED.get((x, y), (x, y))
        add_head("SPK-C%02d" % n, rx, ry, CEIL_DEFLECTOR, SOFFIT, "CEILING", (rx, ry) != (x, y))
n = 0
for ctag, ra, rb in CONT["aisles"]:
    yc = (ROW[ra]["y1"] + ROW[rb]["y0"]) / 2
    for sx0, sx1 in CONT["segments"]:
        xs = np.linspace(sx0 + 500.0, sx1 - 500.0, 4)
        for x in xs:
            n += 1
            add_head("SPK-A%02d" % n, float(round(x, 1)), yc, INAISLE_DEFLECTOR, CONT["roof_underside"], "IN-AISLE")

# ----------------------------------------------------------------------------------------------
# 5. ROUTED SERVICES
# ----------------------------------------------------------------------------------------------
SERVICE_DEF = {
    "TRAY": dict(cls="IfcCableCarrierSegment", pdt="CABLETRAYSEGMENT", ot="CableTray", tag="CT-1",
                 name="TELECOM CABLE TRAY", w=TRAY_W, h=TRAY_H, zone="OVERHEAD", tier="OVERHEAD-UPPER",
                 system="COMMUNICATION"),
    "BUSWAY": dict(cls="IfcCableSegment", pdt="BUSBARSEGMENT", ot="Busway", tag="BW-1",
                   name="POWER BUSWAY", w=BUS_W, h=BUS_H, zone="UNDERFLOOR", tier="UNDERFLOOR-PLENUM",
                   system="ELECTRICAL"),
    "CHW": dict(cls="IfcPipeSegment", pdt="RIGIDSEGMENT", ot="ChilledWaterPipe", tag="CHW-1",
                name="CHILLED WATER PIPE DN100", w=PIPE_ENV_D, h=PIPE_ENV_D, zone="OVERHEAD",
                tier="OVERHEAD-LOWER", system="CHILLEDWATER"),
}
SEGMENTS = []
for svc, segs in ROUTES.items():
    sd = SERVICE_DEF[svc]
    members = []
    for k, s in enumerate(segs):
        p, q = np.array(s["p"]), np.array(s["q"])
        v = q - p
        L = float(np.linalg.norm(v))
        axis_i = int(np.argmax(np.abs(v)))
        assert L > 0 and abs(L - abs(v[axis_i])) < 1e-6, "segments must be axis aligned"
        # body runs from the lower-coordinate end along +axis
        a, b = (p, q) if v[axis_i] > 0 else (q, p)
        dvec = [0.0, 0.0, 0.0]
        dvec[axis_i] = 1.0
        if axis_i == 0:
            ref = (0.0, 1.0, 0.0)       # profile X = world Y (width), profile Y = world Z (height)
        elif axis_i == 1:
            ref = (-1.0, 0.0, 0.0)      # profile X = world -X (width), profile Y = world Z (height)
        else:
            ref = (1.0, 0.0, 0.0)
        sid = "%s-S%02d" % (sd["tag"], k + 1)
        e = make_product(sd["cls"], "seg:" + sid, "%s %s" % (sd["name"], sid), sd["pdt"], sd["ot"], tag=sid,
                         description=s["role"])
        e.ObjectPlacement = local_placement(STOREY_PL, tuple(a))
        pos = axis3((0.0, 0.0, 0.0), tuple(dvec), ref)
        if svc == "CHW":
            prof = f.createIfcCircleProfileDef("AREA", "CHW-1 OD 114.3 + 25.4 INSUL",
                                               f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None),
                                               PIPE_ENV_D / 2)
        else:
            prof = f.createIfcRectangleProfileDef("AREA", sd["tag"],
                                                  f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)),
                                                                              None), sd["w"], sd["h"])
        solid = f.createIfcExtrudedAreaSolid(prof, pos, DIR_Z, L)
        axis_curve = f.createIfcPolyline([f.createIfcCartesianPoint((0.0, 0.0, 0.0)),
                                          f.createIfcCartesianPoint(tuple(float(c) for c in (b - a)))])
        e.Representation = f.createIfcProductDefinitionShape(None, None, [
            f.createIfcShapeRepresentation(ctx_axis, "Axis", "Curve3D", [axis_curve]),
            f.createIfcShapeRepresentation(ctx_body, "Body", "SweptSolid", [solid])])
        zc = float(p[2])
        half_h = sd["h"] / 2
        top, bot = zc + half_h, zc - half_h
        props = {
            "Service": svc, "ServiceType": sd["ot"], "ServiceName": sd["name"], "PathwayTag": sd["tag"],
            "Network": "%s-NET-1" % sd["tag"],
            "SegmentId": sid, "SegmentIndex": k + 1, "Role": s["role"], "ServesRows": s["serves"],
            "Zone": sd["zone"], "Tier": sd["tier"],
            "Orientation": ("+X", "+Y", "+Z")[axis_i] if v[axis_i] > 0 else ("-X", "-Y", "-Z")[axis_i],
            "StartX": float(p[0]), "StartY": float(p[1]), "StartZ": float(p[2]),
            "EndX": float(q[0]), "EndY": float(q[1]), "EndZ": float(q[2]), "Length": L,
            "CentrelineElevation": zc, "TopElevation": top, "BottomElevation": bot,
            "ElevationReference": "FFL +-0 (top of access-floor panel)",
            "ConnectsServiceEntry": bool(np.allclose(p[:2], ENTRY) or np.allclose(q[:2], ENTRY)),
        }
        if sd["zone"] == "OVERHEAD":
            props.update({"ClearanceBelowStandoffPlane": STANDOFF_PLANE - top,
                          "ClearanceToCeilingDeflector": CEIL_DEFLECTOR - top,
                          "HeadroomAboveFFL": bot - FFL, "HeadroomMargin": bot - MIN_CLEAR})
        else:
            props.update({"ClearanceBelowFloorPanel": (FFL - FLOOR_THK) - top,
                          "ClearanceAboveStructuralSlab": bot - SLAB_TOP})
        if svc == "CHW":
            props.update({"NominalSize": "DN100 (NPS 4)", "PipeOuterDiameter": PIPE_OD,
                          "InsulationThickness": INSUL, "OuterDiameterOverInsulation": PIPE_ENV_D,
                          "Material": "STEEL", "Source": "A-602 CHW-1; M-101 notes 3-7"})
        elif svc == "TRAY":
            props.update({"SectionWidth": TRAY_W, "SectionHeight": TRAY_H, "TrayType": "LADDER",
                          "SeparationFromPower": TRAY_BUSWAY_SEP, "Source": "A-602 CT-1; E-101 notes 5-6"})
        else:
            props.update({"SectionWidth": BUS_W, "SectionHeight": BUS_H, "MaxSupportSpacing": 1500.0,
                          "Source": "A-602 BW-1; E-101 notes 3-4, 6"})
        add_pset(e, "Pset_DCM_Service", props)
        members.append(e)
        SEGMENTS.append(dict(svc=svc, id=sid, p=tuple(p), q=tuple(q), w=sd["w"], h=sd["h"], round=(svc == "CHW")))
    # explicit connectivity: every pair of segments of this network that share a centreline end point
    for i_ in range(len(segs)):
        for j_ in range(i_ + 1, len(segs)):
            ends_i = [np.array(segs[i_]["p"]), np.array(segs[i_]["q"])]
            ends_j = [np.array(segs[j_]["p"]), np.array(segs[j_]["q"])]
            if any(np.allclose(a_, b_) for a_ in ends_i for b_ in ends_j):
                f.createIfcRelConnectsElements(gid("conn:%s:%d:%d" % (svc, i_, j_)), None,
                                               "%s JOINT" % sd["tag"], None, None, members[i_], members[j_])
    sysent = f.create_entity("IfcDistributionSystem", GlobalId=gid("system:" + svc),
                             Name="%s %s NETWORK" % (sd["tag"], sd["name"]), PredefinedType=sd["system"])
    sysent.LongName = "%s - one connected network from the west-wall service entry (0, 9900)" % sd["name"]
    f.createIfcRelAssignsToGroup(gid("grp:" + svc), None, None, None, members, None, sysent)
    f.createIfcRelServicesBuildings(gid("svcb:" + svc), None, None, None, sysent, [building])

# 5.1 busway supports (BW-1: support at 1500 max) - floor-standing struts in the plenum, slab -> busway
BUS_SUPPORT_MAX = 1500.0
BUS_SUPPORT_SIZE = 100.0
CATEGORY["IfcElementAssembly"] = "SUPPORT"
_sup_pts = []
for s_ in ROUTES["BUSWAY"]:
    p_, q_ = np.array(s_["p"]), np.array(s_["q"])
    L_ = float(np.linalg.norm(q_ - p_))
    n_ = int(math.ceil(L_ / (BUS_SUPPORT_MAX - 50.0)))
    for k_ in range(n_ + 1):
        pt = p_ + (q_ - p_) * (k_ / n_)
        if pt[0] < 100.0:                      # keep the first strut inside the room at the entry
            pt = pt.copy(); pt[0] = 100.0
        key_ = (round(float(pt[0]), 1), round(float(pt[1]), 1))
        if key_ not in [(round(a[0], 1), round(a[1], 1)) for a in _sup_pts]:
            _sup_pts.append((float(pt[0]), float(pt[1])))
SUPPORTS = []
for k_, (sx, sy) in enumerate(_sup_pts):
    tag = "BW-1-SUP%02d" % (k_ + 1)
    e = make_product("IfcElementAssembly", "sup:" + tag, "BUSWAY SUPPORT %s" % tag, "USERDEFINED",
                     "BuswaySupport", tag=tag, description="FLOOR-STANDING BUSWAY SUPPORT IN PLENUM")
    e.AssemblyPlace = "SITE"
    h_ = (BUS_Z - BUS_H / 2) - SLAB_TOP
    e.ObjectPlacement = local_placement(STOREY_PL, (sx, sy, SLAB_TOP))
    e.Representation = body_rep([rect_solid(BUS_SUPPORT_SIZE, BUS_SUPPORT_SIZE, h_)])
    add_pset(e, "Pset_DCM_Support", {"Tag": tag, "SupportedService": "BUSWAY", "PathwayTag": "BW-1",
                                     "X": sx, "Y": sy, "BaseElevation": SLAB_TOP, "TopElevation": BUS_Z - BUS_H / 2,
                                     "MaxSupportSpacing": BUS_SUPPORT_MAX,
                                     "Source": "A-602 BW-1 support at 1500 max; E-101 note 4 (NFPA 70 art. 368)"})
    SUPPORTS.append((sx, sy))

# ----------------------------------------------------------------------------------------------
# 6. RELATIONSHIPS, PSETS, WRITE
# ----------------------------------------------------------------------------------------------
f.createIfcRelContainedInSpatialStructure(gid("contained:storey"), None, "DATA HALL CONTENTS", None,
                                          ELEMENTS, storey)
add_pset(storey, "Pset_DCM_Hall", {
    "HallLengthX": HALL_X, "HallWidthY": HALL_Y, "FinishedFloorElevation": FFL, "SoffitElevation": SOFFIT,
    "StructuralSlabTopElevation": SLAB_TOP, "MinimumClearHeight": MIN_CLEAR,
    "CeilingDeflectorElevation": CEIL_DEFLECTOR, "SprinklerStandoff": STANDOFF,
    "StandoffPlaneElevation": STANDOFF_PLANE, "InAisleDeflectorElevation": INAISLE_DEFLECTOR,
    "UnderfloorTopLimitElevation": FFL - FLOOR_THK - UNDERFLOOR_CLEAR, "ServiceEntryX": ENTRY[0],
    "ServiceEntryY": ENTRY[1], "RackCount": len(RACKS), "CRAHCount": len(CRAHS), "PDUCount": len(PDUS),
    "SprinklerHeadCount": len(HEADS), "Source": "A-301, A-602, A-101, M-101, E-101, F-101"})
flush_psets()
f.write(OUT_PATH)

# optional side file: drawing-note reconciliation log next to the IFC (never fatal)
def _seg_box(sg):
    p_, q_ = np.array(sg["p"]), np.array(sg["q"])
    half = np.array([sg["w"] / 2, sg["w"] / 2, sg["h"] / 2])
    ax_ = int(np.argmax(np.abs(q_ - p_)))
    half[ax_] = 0.0
    if ax_ == 1:
        half[0] = sg["w"] / 2
    if ax_ == 0:
        half[1] = sg["w"] / 2
    return np.minimum(p_, q_) - half, np.maximum(p_, q_) + half


try:
    lengths = {}
    for sg in SEGMENTS:
        L_ = float(np.linalg.norm(np.array(sg["q"]) - np.array(sg["p"])))
        zone = "UNDERFLOOR" if sg["p"][2] < 0 else "OVERHEAD"
        lengths.setdefault(sg["svc"], {"OVERHEAD": 0.0, "UNDERFLOOR": 0.0})[zone] += L_
    chw_pdu = min(math.hypot(max(pd["x0"] - _seg_box(sg)[1][0], 0, _seg_box(sg)[0][0] - pd["x1"]),
                             max(pd["y0"] - _seg_box(sg)[1][1], 0, _seg_box(sg)[0][1] - pd["y1"]))
                  for sg in SEGMENTS if sg["svc"] == "CHW" for pd in PDUS)
    head_clear = []
    for hd in HEADS:
        for sg in SEGMENTS:
            lo, hi = _seg_box(sg)
            if lo[0] - 300 <= hd["x"] <= hi[0] + 300 and lo[1] - 300 <= hd["y"] <= hi[1] + 300 and hi[2] < hd["deflector"]:
                head_clear.append(hd["deflector"] - hi[2])
    recon = {
        "model": os.path.basename(OUT_PATH),
        "datum": "x east / y north from SW interior corner, z relative to FFL +-0 (top of access-floor panel), mm",
        "notes": [
            {"sheet": "A-602 general construction data", "note": "Finished floor +-0 = top of access-floor panel; panel 35 thk",
             "value": [FFL, FLOOR_THK], "applied": "IfcSlab access floor -35..0 over the 27000 x 21000 room outline"},
            {"sheet": "A-602 general construction data", "note": "Top of structural slab -900 (plenum below FFL)",
             "value": SLAB_TOP, "applied": "busway and its supports kept within -900..-55"},
            {"sheet": "A-602 / A-301", "note": "Ceiling slab soffit +3600; deflector plane 25.4 below soffit",
             "value": [SOFFIT, CEIL_DEFLECTOR], "applied": "63 ceiling heads with deflector at +3574.6; columns 0..+3600"},
            {"sheet": "A-602 / A-301 note 2 / F-101 note 5", "note": "Sprinkler standoff 460 clear below every deflector",
             "value": STANDOFF, "applied": "overhead services kept below the +3114.6 plane everywhere (tray top +3090); "
                                          "minimum head-to-service vertical clearance %.1f" % min(head_clear)},
            {"sheet": "A-602 / A-301 note 2", "note": "Minimum clear height 2600", "value": MIN_CLEAR,
             "applied": "lowest overhead service surface +%.2f (CHW insulation envelope)" % (CHW_Z - PIPE_ENV_D / 2)},
            {"sheet": "A-301 note 3 / detail", "note": "Under-floor service top 20 min below floor-panel underside (-35)",
             "value": UNDERFLOOR_CLEAR, "applied": "busway top at %.0f (limit -55)" % BUS_TOP},
            {"sheet": "E-101 note 6 / A-602 CT-1", "note": "300 clear between telecom tray and busway on at least one axis",
             "value": TRAY_BUSWAY_SEP, "applied": "busway in the plenum, tray overhead: vertical gap %.0f"
                                                  % ((TRAY_Z - TRAY_H / 2) - BUS_TOP)},
            {"sheet": "E-101 note 7 / M-101 note 5", "note": "1800 above each PDU over its footprint = dedicated electrical space",
             "value": PDU_DEDICATED, "applied": "no CHW over any PDU; nearest CHW envelope %.0f clear in plan" % chw_pdu},
            {"sheet": "A-602 CHW-1 / M-101 note 4", "note": "DN100 steel OD 114.3, insulation 25.4 min",
             "value": [PIPE_OD, INSUL, PIPE_ENV_D], "applied": "pipe solids modelled at the 165.1 insulated envelope"},
            {"sheet": "A-602 CT-1 / E-101 note 5", "note": "Telecom cable tray (ladder) 603 W x 127 H outside",
             "value": [TRAY_W, TRAY_H], "applied": "tray segment solids 603 x 127"},
            {"sheet": "A-602 BW-1 / E-101 note 4", "note": "Busway 128 W x 147 H; support at 1500 max",
             "value": [BUS_W, BUS_H, BUS_SUPPORT_MAX], "applied": "busway solids 128 x 147; %d floor struts at <= 1450 c/c"
                                                               % len(SUPPORTS)},
            {"sheet": "F-101 notes 1, 3, 6", "note": "63 ceiling + 16 in-aisle heads on a 3000 grid; heads interrupted by "
             "structure relocated, not omitted", "value": [63, 16, 3000.0],
             "applied": "79 heads; heads at the column corners (16500,16500) and (25500,16500) moved 60 mm clear"},
            {"sheet": "A-301 / F-101 note 8", "note": "In-aisle heads under containment roof, deflector +1890",
             "value": INAISLE_DEFLECTOR, "applied": "16 in-aisle heads hung from the roof soffit (+2000), 4 per roof segment"},
            {"sheet": "A-602 containment schedule / notes 3-5", "note": "Roof 1400 wide (aisle + overhang), 55.5 thk, "
             "underside +2000; 2 roof panels and 4 doors per aisle, door 60 x 2055.5",
             "value": [CONT["roof_width"], CONT["roof_thk"], CONT["roof_underside"], CONT["door_thk"], CONT["door_h"]],
             "applied": "aisles B-C and D-E: roof segments x 1800-10200 and 11400-19800, end doors outside the roof edges"},
            {"sheet": "A-601 cabinet schedule + notes 2-6", "note": "Bay sequences west->east, depth 1200, height 2000, "
             "C1 600 / N1 800, CU in-row CRAH bay 600, SP spare 600, -600 omitted bay, CA cross aisle to x=11400",
             "value": [len(RACKS)], "applied": "128 racks + 18 in-row CRAHs set out by accumulation from tile D; "
                                               "every row's LAST TILE and QTY checked in code"},
            {"sheet": "A-601 CRAH schedule", "note": "CRAH-P01..P04 perimeter 1200 x 900 at B01, P01, AC01, AQ01, front NORTH",
             "value": [1200.0, 900.0], "applied": "4 perimeter CRAHs against the south wall"},
            {"sheet": "A-601 PDU schedule / E-101 / A-101 note 8", "note": "PDU 762 x 813 x 1959, 225 kVA, front flush "
             "with row front face, tiles AJ05 AK10 AJ14 AK19 AJ23 AK28", "value": [762.0, 813.0, 1959.0],
             "applied": "6 PDUs, west face 1800 east of the row end (plan position), tile addresses checked in code"},
            {"sheet": "A-101 / A-301 note 4 / M-101 note 7", "note": "Columns 600 sq on the 8400 grid, FFL to soffit, "
             "hard obstruction at every elevation", "value": [COL_SIZE, 8400.0], "applied": "6 columns 0 -> +3600"},
            {"sheet": "M-101 note 3 / E-101 note 3", "note": "Services enter at the marked west-wall entry and must serve "
             "every row; CHW to every CRAH incl. the perimeter gallery", "value": list(ENTRY),
             "applied": "tray, CHW and busway networks start at (0, 9900); branches over hot-aisle centres "
                        "y 4500 / 9900 / 15300; CHW perimeter header y 1650 to x %.0f" % PERIM_END_X},
        ],
        "service_lengths_mm": lengths,
        "assumptions": [
            "Entry elevation is not drawn (A-301 note 7: no plan shows an elevation); networks start at the entry point "
            "at their own tier.",
            "PDU x-positions and the containment segment ends were measured on E-101 / A-101 / F-101 (38 mm/px) and "
            "snapped to the logic visible on the sheets (row end + 1800; heads 500 from segment ends).",
            "Equipment local +Y = front (A-601 note 4: NORTH = +Y); placement origin at the footprint centre.",
        ],
    }
    with open(os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json"), "w") as fh:
        json.dump(recon, fh, indent=1)
except Exception:
    pass
