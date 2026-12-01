#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""The one-piece printed case of the AirMaster carrier Rev D: a sleeve (docs/airmaster/rev-d/air-handler-pico-revd-plan.md).

Run with FreeCAD's command-line Python:  freecadcmd ahpd-sleeve.py
Writes ahpd-case/airmaster-sleeve.{step,stl} beside this script, the review drawing
docs/airmaster/rev-d/air-handler-pico-revd-sleeve.svg, and with AHPD_MODELS set, the VRML models of ahpd-render.sh.

The sleeve is the two-piece case of ahpd-case.py made as one shell: floor, bowed side walls, face and the power-end
wall, with the sensor end open. It goes on the air handler first, on VHB tape or hung on two #6 pan heads in keyhole
slots. The board then slides in through the open end, power end first, on a ledge under each long edge and under a
rail over each. Three spring fingers on the floor press it up against the rails and against tabs on the end wall,
which also stop it. A catch on a beam that runs across the floor rises behind the board's trailing edge; pressing
its tab, which stands in the open end, frees the board. The USB jack, the Pico's port and the 24 VAC plug pass
through windows in the end wall, and the three sensor headers stand in the open end. A well in the face goes down
to a floor over the LEDs with a hole over each; the part prints in an opaque nylon.

Positions are given in the board's own frame, as gen-ah-pico-d.py leaves it (x 0.3-65.7, y 0-56 from the top
edge, millimetres), z 0 on the board's top face and positive toward the face. The part bodies and the drawing's
View class are those of ahpd-case.py.
"""
import math, os, sys
import FreeCAD as App
import Part
import MeshPart
import TechDraw
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ahpd-case")
DOCS = os.path.join(HERE, "..", "docs", "airmaster", "rev-d")
MODELS = os.environ.get("AHPD_MODELS")
os.makedirs(OUT, exist_ok=True)

BX0, BX1, BL, BT = 0.3, 65.7, 56.0, 1.6           # the board
OX, OY = (BX0 + BX1) / 2, BL / 2
X = lambda x: x - OX
Y = lambda y: OY - y
HX, HY = (BX1 - BX0) / 2, BL / 2                  # board half sizes
GAP = 0.4              # board to wall at the power end and the corners
SNUG = 0.15            # board to a guide pad: a pad is short, so a tight print scrapes it and the board still slides
WALL, FLOOR, TOP = 2.4, 2.0, 2.0
STAND = 3.5            # under the board: a #6 pan head stands 2.4, the through-hole leads 2.6
ROOM = 13.0            # above the board: U1 is 12.0 tall
SAG = 3.4              # how far each side wall bows out at mid length
IX, IY = HX + GAP, HY + GAP
EX, EY = IX + WALL, IY + WALL
XW = IX + SAG
BOW_R = (IY ** 2 + SAG ** 2) / (2 * SAG)
BOW_C = XW - BOW_R
ZS = -BT - STAND                                  # the floor's top
ZB = ZS - FLOOR                                   # outside bottom
ZT = ROOM + TOP                                   # outside top
CORNER, CROWN = 4.5, 2.5
REVEAL = (0.6, 0.8)                               # a groove round the walls at the floor's level: depth, height
WL, WR = BX0 - GAP, BX1 + GAP
WT, WB = -GAP, BL + GAP
MOUTH = BL + GAP + WALL                           # the open end's plane
TRAVEL = 0.6           # how far the board can be pressed down onto its ledges; the fingers hold it up
ZL = -BT - TRAVEL                                 # the ledges' top, and the top of the catch's beam
# windows in the power-end wall: centre x, half width, bottom and top above the board
WINDOWS = (("USB", 14.7, 7.0, -0.3, 7.5), ("PGM", 35.5, 6.3, -1.5, 5.6), ("24 VAC", 54.5, 5.3, -0.1, 10.6))
NOTCH_R = 0.8
# tabs on the power-end wall over the board's leading edge, between the windows; each also stops the board
TABS = ((1.0, 7.0), (22.4, 28.6), (42.4, 46.8), (60.4, 65.0))
RAIL = 0.8             # how far a rail and a tab stand over the board's edge
RAILS = {-1: (2.0, 52.0), 1: (2.0, 21.0)}         # each side's rail, board y; the right one stops short of C1
PADS = (6.0, 28.0, 50.0)                          # guide pads on each side wall, board y
LED_X = 3.2
LED = ((21.0, "PWR", "ledG"), (25.0, "FAN", "ledY"), (29.0, "Y1", "ledB"), (33.0, "Y2", "ledB"),
       (37.0, "W1", "ledR"), (41.0, "W2", "ledR"))
CELL = (1.0, 5.4)                                 # the well over the LED column: x0, x1
SKIN, AIR, HOLE = 1.5, 0.5, 1.6                   # the well's floor, its height over the LEDs, the hole over each
ZF = 0.9 + AIR
WELL_R, MOUTH_C = 1.5, 0.8
BLOCK_X = 0.0
LABEL = (7.6, 65.0, 0.5, 55.5, 0.3)
# spring fingers on the floor: where each tip meets the board's back, and which way its beam runs to its root
FINGERS = ((16.0, 9.0, 1, 0), (44.0, 9.0, -1, 0), (8.0, 36.0, 1, 0))
FINGER_L, FINGER_W, FINGER_T, PRELOAD = 12.0, 4.0, 1.2, 0.5
# the catch: a beam across the floor, rooted at x CATCH[0], with a bump behind the board's trailing edge from
# CATCH[1] to CATCH[2]; the beam is wide where it is rooted, to take a plug's push on the board
CATCH = (25.0, 37.0, 44.0)
CATCH_Y = (42.6, 48.6, 58.4)                      # the beam's edge at the root, at the tip, and its mouth-side edge
CATCH_T, CATCH_H = 1.2, 1.3                       # the beam's thickness, and how far the bump stands up the board's edge
KEYS = ((12.0, 28.0), (44.0, 28.0))               # keyholes for #6 pan heads: an 8 mm hole, a 4 mm slot toward the power end
KEY_D, KEY_W, KEY_L = 8.0, 4.0, 7.0


def box(x0, x1, y0, y1, z0, z1):
    """A box given in the board's frame."""
    xa, xb = sorted((X(x0), X(x1))); ya, yb = sorted((Y(y0), Y(y1)))
    return Part.makeBox(xb - xa, yb - ya, z1 - z0, V(xa, ya, z0))
def cyl(x, y, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(X(x), Y(y), z0))
def cone(x, y, r0, r1, z0, z1):
    return Part.makeCone(r0, r1, z1 - z0, V(X(x), Y(y), z0))
def upright(e):
    return len(e.Vertexes) == 2 and abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.5
def bow(y, off=0.0):
    """Where the right wall's inside face, moved out by off, stands at y from mid length. The left wall mirrors it."""
    return BOW_C + math.sqrt((BOW_R + off) ** 2 - y ** 2)
def plan(off, z0, z1, r=0.0):
    """The cavity's plan, grown by off, as a prism: straight ends, sides bowed to one centre, corners rounded to r."""
    hy = IY + off
    xe, xm = bow(hy, off), BOW_C + BOW_R + off
    p = [V(xe, -hy, z0), V(xm, 0, z0), V(xe, hy, z0), V(-xe, hy, z0), V(-xm, 0, z0), V(-xe, -hy, z0)]
    w = Part.Wire([Part.Arc(p[0], p[1], p[2]).toShape(), Part.makeLine(p[2], p[3]),
                   Part.Arc(p[3], p[4], p[5]).toShape(), Part.makeLine(p[5], p[0])])
    s = Part.Face(w).extrude(V(0, 0, z1 - z0))
    return s.makeFillet(r, [e for e in s.Edges if upright(e)]) if r else s
def sbox(sgn, y0, y1, x0, x1, z0, z1):
    """A box on one side: y from mid length toward the power end, x outward from the case's centre line."""
    xa, xb = sorted((sgn * x0, sgn * x1))
    return Part.makeBox(xb - xa, y1 - y0, z1 - z0, V(xa, y0, z0))
def sprism(sgn, pts, y0, y1):
    """A profile in x outward and z, extruded along one side from y0 to y1."""
    q = [V(sgn * x, y0, z) for x, z in pts]
    return Part.Face(Part.makePolygon(q + [q[0]])).extrude(V(0, y1 - y0, 0))
def prism_x(pts, x0, x1):
    """A profile in board y and z, extruded along board x."""
    w = Part.makePolygon([V(X(x0), Y(y), z) for y, z in pts] + [V(X(x0), Y(pts[0][0]), pts[0][1])])
    return Part.Face(w).extrude(V(x1 - x0, 0, 0))


def zprism(pts, z0, z1):
    """A plan polygon given in the board's frame, extruded from z0 to z1."""
    q = [V(X(x), Y(y), z0) for x, y in pts]
    return Part.Face(Part.makePolygon(q + [q[0]])).extrude(V(0, 0, z1 - z0))

# --- the shell: floor, bowed sides, rounded face edge, and the sensor end cut open
shell = plan(WALL, ZB, ZT, CORNER)
shell = shell.makeFillet(CROWN, [e for e in shell.Edges if e.BoundBox.ZMin > ZT - 0.01])
shell = shell.makeChamfer(0.8, [e for e in shell.Edges if e.BoundBox.ZMax < ZB + 0.01])
sleeve = shell.cut(plan(0, ZS, ROOM, 1.0))
sleeve = sleeve.cut(box(WL, WR, BL - 1.0, MOUTH + 1, ZS, ROOM))
sleeve = sleeve.cut(plan(WALL + 1, ZS, ZS + REVEAL[1]).cut(plan(WALL - REVEAL[0], ZS - 1, ZS + 2, CORNER - REVEAL[0])))
for name, xc, hw, z0, z1 in WINDOWS:               # the windows, every corner rounded
    n = box(xc - hw, xc + hw, WT + 0.1, WT - WALL - 1, z0, z1)
    sleeve = sleeve.cut(n.makeFillet(NOTCH_R, [e for e in n.Edges if e.BoundBox.XLength < 0.01 and e.BoundBox.ZLength < 0.01]))
lx0, lx1, ly0, ly1, ld = LABEL
sleeve = sleeve.cut(box(lx0, lx1, ly0, ly1, ZT - ld, ZT + 1))

# --- the board's track: the bow filled to a straight guide each side, a ledge under each edge, a rail over it
for sgn in (1, -1):
    fill = sbox(sgn, -IY, IY, HX + 0.3, XW + 1, ZS - 0.1, 0.1).common(plan(0.05, ZS - 0.1, 0.1))
    sleeve = sleeve.fuse(fill)
    sleeve = sleeve.fuse(sbox(sgn, -IY, IY, HX - 1.5, HX + 0.35, ZS - 0.1, ZL))
    xe = BX1 if sgn > 0 else BX0                   # this side's board edge, and the way inboard from it
    for y in PADS:                                 # pads close the guide to SNUG, each with a lead toward the open end
        sleeve = sleeve.fuse(zprism([(xe + sgn * 0.35, y - 1.5), (xe + sgn * SNUG, y - 1.0), (xe + sgn * SNUG, y + 1.0),
                                     (xe + sgn * 0.35, y + 2.5)], -BT - 0.3, 0.1))
    y0, y1 = RAILS[sgn]
    xa, xb = sorted((xe - sgn * RAIL, xe + sgn * 0.35))
    sleeve = sleeve.fuse(box(xa, xb, y0, y1, 0.1, 1.6))
    sleeve = sleeve.fuse(prism_x([(y1, 0.1), (y1 + 3.0, 0.9), (y1 + 3.0, 1.6), (y1, 1.6)], xa, xb))   # the rail's lead
for x0, x1 in TABS:                                # tabs over the leading edge, and the stop under each
    sleeve = sleeve.fuse(prism_x([(WT - 0.1, 0.1), (0.4, 0.1), (0.9, 0.5), (0.9, 1.6), (WT - 0.1, 1.6)], x0, x1))
    sleeve = sleeve.fuse(box(x0, x1, WT - 0.1, -0.1, ZL - 0.1, 0.1))

# --- the LED well: a block under the face, a trough down to a floor over the LEDs, a hole over each
cx0, cx1 = CELL
tr0, tr1 = LED[0][0] - 2.8, LED[-1][0] + 2.8
sleeve = sleeve.fuse(box(BLOCK_X, cx1 + 1.0, tr0, tr1, ZF, ROOM + 0.1))
wy0, wy1 = LED[0][0] - 2.0, LED[-1][0] + 2.0
well = box(cx0, cx1, wy0, wy1, ZF + SKIN, ZT + 1)
sleeve = sleeve.cut(well.makeFillet(WELL_R, [e for e in well.Edges if upright(e)]))
wb = box(cx0 - 0.1, cx1 + 0.1, wy0 - 0.1, wy1 + 0.1, ZT - 0.01, ZT + 0.01).BoundBox
sleeve = sleeve.makeChamfer(MOUTH_C, [e for e in sleeve.Edges if wb.isInside(e.BoundBox)])
for y, name, col in LED:
    sleeve = sleeve.cut(cyl(LED_X, y, HOLE / 2, ZF - 0.1, ZF + SKIN + 0.1))

# --- the floor: keyholes, spring fingers, and the catch
for x, y in KEYS:
    key = cyl(x, y, KEY_D / 2, ZB - 1, ZS + 1).fuse(box(x - KEY_W / 2, x + KEY_W / 2, y - KEY_L, y, ZB - 1, ZS + 1))
    sleeve = sleeve.cut(key.fuse(cyl(x, y - KEY_L, KEY_W / 2, ZB - 1, ZS + 1)))
tips = []
for tx, ty, dx, dy in FINGERS:
    w, zt = FINGER_W / 2, -BT - 0.8               # the beam's top face
    ex, fx = tx + dx * FINGER_L, tx + dx * (FINGER_L + 3.0)
    sleeve = sleeve.fuse(box(min(tx - dx * w, fx), max(tx - dx * w, fx), ty - w, ty + w, zt - FINGER_T, zt))
    sleeve = sleeve.fuse(box(min(ex, fx), max(ex, fx), ty - w, ty + w, ZS - 0.1, zt))
    tips.append(cone(tx, ty, 1.5, 0.7, zt - 0.05, -BT + PRELOAD))
cr, c0, c1 = CATCH
ya, yb, yc = CATCH_Y
sleeve = sleeve.fuse(box(cr - 3.0, cr, ya, yc, ZS - 0.1, ZL))
sleeve = sleeve.fuse(zprism([(cr - 0.1, ya), (c1, yb), (c1, yc), (cr - 0.1, yc)], ZL - CATCH_T, ZL))
zb = -BT + CATCH_H                                # the bump's top
RELIEF = 0.8                                      # the floor is thinned under the beam's free half, for its travel
sleeve = sleeve.cut(box(cr + 6.0, c1 + 0.8, yb - 0.8, MOUTH + 1, ZS - RELIEF, ZS + 0.1))
bump = prism_x([(BL + 0.2, ZL - 0.1), (BL + 0.2, zb), (BL + 1.4, zb), (MOUTH + 1.0, ZL), (MOUTH + 1.0, ZL - CATCH_T),
                (yc - 0.1, ZL - CATCH_T), (yc - 0.1, ZL - 0.1)], c0, c1)
sleeve_open = sleeve                               # the sleeve as the board slides: fingers and catch pressed down
sleeve_fit = sleeve.fuse(bump)                     # the sleeve with the board home: the fingers' tips bent down
for t in tips:
    sleeve = sleeve.fuse(t)
sleeve = sleeve.fuse(bump).removeSplitter()

# --- fit
HEADS = [(x - 3.5, x + 3.5, y - KEY_L - 3.5, y - KEY_L + 3.5, ZS, ZS + 2.4) for x, y in KEYS]
BODIES = {"board": (BX0, BX1, 0, BL, -BT, 0),
          "U1 leads": (50.0, 52.2, 18.0, 38.2, -BT - 2.6, -BT), "J1 leads": (51.5, 57.5, 7.4, 9.6, -BT - 2.6, -BT),
          "J4": (8.1, 21.3, -2.8, 10.9, 0, 7.1), "J4 tabs": (6.7, 22.7, 5.6, 10.7, 0, 1.0), "U4": (25.0, 46.0, 1.3, 52.3, 0, 3.7),
          "micro-USB": (31.6, 39.4, -0.2, 6.0, 1.0, 3.8), "J1": (49.45, 59.66, 0.0, 10.85, 0, 9.3),
          "U1": (48.39, 58.15, 17.0, 39.2, 0, 12.0), "C1": (58.8, 65.4, 26.3, 32.9, 0, 7.8),
          "D2": (60.0, 63.6, 9.5, 16.5, 0, 2.5), "F1": (52.4, 58.8, 12.2, 16.2, 0, 1.6),
          "D1 C2": (58.3, 65.4, 35.7, 43.1, 0, 2.5), "Q1 R11 R12": (47.2, 51.5, 0.5, 16.4, 0, 1.3),
          "R5-R10": (5.5, 7.4, 19.0, 43.0, 0, 0.7), "test holes": (29.0, 32.0, 12.0, 42.0, -BT - 0.1, -BT), "left parts": (7.5, 23.8, 13.0, 37.0, 0, 1.8),
          "J3": (2.9, 9.6, 48.5, 56.0, 0, 5.0), "J5": (14.5, 21.2, 48.5, 56.0, 0, 5.0), "J2": (51.9, 61.1, 48.5, 56.0, 0, 5.0),
          "J3 plug": (3.0, 9.5, 51.0, 68.0, 0, 5.2), "J5 plug": (14.6, 21.1, 51.0, 68.0, 0, 5.2),
          "J2 plug": (52.0, 61.0, 51.0, 68.0, 0, 5.2), "J1 plug": (49.5, 59.5, -13.0, 0.5, 0.4, 10.0),
          "USB-A plug": (8.7, 20.7, -5.3, 8.2, 1.0, 5.5), "micro-USB plug": (30.0, 41.0, -9.0, -0.4, -1.2, 5.4),
          "screw heads": (8.0, 16.0, 24.5, 31.5, ZS, ZS + 2.4), "screw head 2": (40.5, 47.5, 24.0, 32.0, ZS, ZS + 2.4)}
for y, name, col in LED:
    BODIES["LED " + name] = (1.3, 5.2, y - 0.7, y + 0.7, 0, 0.9)
board = box(BX0, BX1, 0, BL, -BT, 0)

BODIES["screw heads"], BODIES["screw head 2"] = HEADS
for part, (x0, x1, y0, y1, z0, z1) in BODIES.items():
    v = sleeve_fit.common(box(x0, x1, y0, y1, z0, z1)).Volume
    assert v < 0.01, "%s meets the sleeve: %.2f mm3" % (part, v)
inside = [k for k in BODIES if "plug" not in k and not k.startswith("screw")]
for k in range(1, 63):                             # the board's way in, a millimetre at a time
    for part in inside:
        x0, x1, y0, y1, z0, z1 = BODIES[part]
        v = sleeve_open.common(box(x0, x1, y0 + k, y1 + k, z0, z1)).Volume
        assert v < 0.01, "%s meets the sleeve %d mm short of home: %.2f mm3" % (part, k, v)
for part in ("screw heads", "screw head 2"):       # a board sliding in clears the screw heads
    assert -BT - BODIES[part][5] > 1.0, part
held = sleeve.common(box(BX0, BX1, 1.0, BL + 1.0, -BT, 0)).Volume
assert held > 4.0, "the catch does not stand behind the board: %.2f mm3" % held
up = sleeve.common(box(BX0, BX1, 0, BL, -BT + 0.5, 0.5)).Volume
assert up > 20.0, "the rails and tabs do not stand over the board: %.2f mm3" % up
for y, name, col in LED:
    v = sleeve.common(box(LED_X - 1.0, LED_X + 1.0, y - 1.0, y + 1.0, 0, ZT + 1)).Volume
    assert abs(v - (4.0 - math.pi * HOLE ** 2 / 4) * SKIN) < 0.01, "the floor over LED %s is not %.1f mm" % (name, SKIN)
strain = lambda t, defl, length: 150 * t * defl / length ** 2
push = lambda w, t, defl, length: 3 * 1700 * (w * t ** 3 / 12) * defl / length ** 3     # newtons, nylon 12 at 1700 MPa
CL = (c0 + c1) / 2 - cr                            # from the catch's root to the middle of its bump
CW = yc - (ya + yb) / 2                            # the beam's mean width
press = CATCH_H + 0.2                            # at the bump, to bring its top under the board's back
reach = press * ((c1 - cr) / CL) ** 1.5           # and at the beam's tip, which goes further
assert reach < (ZL - CATCH_T) - (ZS - RELIEF) - 0.2, "the catch's beam meets the floor before the board is free"
# a plug pushed into the power end loads the bump along the board; the beam takes it edgewise, widest at its root
edge = lambda f: f * CL * ((yc - ya) / 2) / (CATCH_T * (yc - ya) ** 3 / 12)
print("fit: %d bodies clear of the sleeve, home and at every millimetre of the way in; fingers bend %.1f mm, strain %.1f %%, "
      "%.1f N together; catch pressed %.1f mm to free the board, strain %.1f %%, %.1f N; a 35 N push on the board "
      "stresses the catch's root to %.0f MPa"
      % (len(BODIES), PRELOAD, strain(FINGER_T, PRELOAD, FINGER_L), len(FINGERS) * push(FINGER_W, FINGER_T, PRELOAD, FINGER_L),
         press, strain(CATCH_T, press, CL), push(CW, CATCH_T, press, CL), edge(35.0)))

name = "airmaster-sleeve"
assert sleeve.isValid() and len(sleeve.Solids) == 1, name
thin = [e.Length for e in sleeve.Edges if 0.02 < e.Length < 0.3]
print("%s: %d edges under 0.3 mm%s" % (name, len(thin), ", shortest %.2f" % min(thin) if thin else ""))
if os.environ.get("AHPD_THIN"):
    for e in sleeve.Edges:
        if 0.02 < e.Length < 0.3:
            c = e.CenterOfMass
            print("  short edge %.2f at board x %.1f, y %.1f, z %.1f" % (e.Length, c.x + OX, OY - c.y, c.z))
sleeve.exportStep(os.path.join(OUT, name + ".step"))
MeshPart.meshFromShape(Shape=sleeve, LinearDeflection=0.03, AngularDeflection=0.35).write(os.path.join(OUT, name + ".stl"))
b = sleeve.BoundBox
print("%s: %.1f x %.1f x %.1f mm, %.1f cm3" % (name, b.XLength, b.YLength, b.ZLength, sleeve.Volume / 1000))

# --- the review drawing
def view_matrix(u, v, w):
    return App.Matrix(u[0], u[1], u[2], 0, v[0], v[1], v[2], 0, w[0], w[1], w[2], 0, 0, 0, 0, 1)
VIEWS = {"plan": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "under": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
         "left": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)), "power": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
         "sensor": ((1, 0, 0), (0, 0, 1), (0, -1, 0))}
def poly(edge):
    return [(p.x, p.y) for p in edge.discretize(Deflection=0.03)]
class View:
    """One view on the sheet: its lines and fills in sheet millimetres, y down."""
    def __init__(self, kind, title, note=""):
        self.m, self.title, self.note, self.items, self.calls = view_matrix(*VIEWS[kind]), title, note, [], []
        self.box = [1e9, 1e9, -1e9, -1e9]
    def _grow(self, pts):
        for x, y in pts:
            self.box = [min(self.box[0], x), min(self.box[1], y), max(self.box[2], x), max(self.box[3], y)]
    def outline(self, shape, stroke="#111", width=0.18):
        g = TechDraw.projectEx(shape.transformGeometry(self.m), V(0, 0, 1))      # sharp edges, then a round's outline
        for vis, w, col in ((g[0], width, stroke), (g[3], width, stroke), (g[1], 0.08, "#999")):
            for e in vis.Edges:
                p = poly(e); self._grow(p); self.items.append(("line", p, col, w))
    def cut(self, shape, at, fill):
        """The faces a plane cuts through shape: at is the cut's position along the view axis, in view coordinates."""
        t = shape.transformGeometry(self.m)
        b = t.BoundBox
        sl = t.common(Part.makeBox(b.XLength + 2, b.YLength + 2, 0.04, V(b.XMin - 1, b.YMin - 1, at - 0.02)))
        for f in sl.Faces:
            if abs(f.normalAt(*f.Surface.parameter(f.CenterOfMass)).z) > 0.99 and f.CenterOfMass.z > at:
                loops = [[(p.x, p.y) for p in w.discretize(Deflection=0.03)] for w in f.Wires]
                for l in loops:
                    self._grow(l)
                self.items.append(("fill", loops, fill))
    def rect(self, x0, y0, x1, y1, fill="#fff", stroke="#111"):
        """A rectangle on the face, in the board's frame; drawn over the outline."""
        self.items.append(("rect", self.at(x0, y0, 0), self.at(x1, y1, 0), fill, stroke))
    def text(self, x, y, s, size, weight="normal", anchor="start", fill="#111", font=""):
        """Printed text on the face, in the board's frame; size is the font size in millimetres."""
        self.items.append(("text", self.at(x, y, 0), s, size, weight, anchor, fill, font))
    def tri(self, x, y, way):
        """A pointer on the label with its tip at x, y: up, down or left on the page."""
        d = {"up": ((-0.9, 1.3), (0.9, 1.3)), "down": ((-0.9, -1.3), (0.9, -1.3)), "left": ((1.3, -0.9), (1.3, 0.9))}[way]
        self.items.append(("fill", [[self.at(x, y, 0)] + [self.at(x + a, y + b, 0) for a, b in d]], "#111"))
    def at(self, x, y, z):
        """A board-frame point in this view's coordinates."""
        p = self.m.multVec(V(X(x), Y(y), z)); return p.x, p.y
    def call(self, x, y, z, text, dx, dy):
        self.calls.append((self.at(x, y, z), text, dx, dy))
    def svg(self, ox, oy, scale=1.0):
        """Placed with its box's top left at ox, oy."""
        x0, y0, x1, y1 = self.box
        T = lambda p: (ox + (p[0] - x0) * scale, oy + (y1 - p[1]) * scale)
        d = lambda pts: "M" + " L".join("%.2f %.2f" % T(p) for p in pts)
        out = ['<text x="%.1f" y="%.1f" font-size="3.4" font-weight="bold">%s</text>' % (ox, oy - 6.2, self.title),
               '<text x="%.1f" y="%.1f" font-size="2.5" fill="#444">%s</text>' % (ox, oy - 2.4, self.note)]
        for it in self.items:                    # fills, rectangles and text in the order given, then the lines
            if it[0] == "fill":
                out.append('<path d="%s" fill="%s" fill-rule="evenodd" stroke="#111" stroke-width="0.12"/>'
                           % (" ".join(d(l) + " Z" for l in it[1]), it[2]))
            if it[0] == "rect":
                a, b = T(it[1]), T(it[2])
                out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" stroke="%s" stroke-width="0.12"/>'
                           % (min(a[0], b[0]), min(a[1], b[1]), abs(b[0] - a[0]), abs(b[1] - a[1]), it[3], it[4]))
            if it[0] == "raw":
                a = T(it[1])
                out.append('<g transform="translate(%.2f %.2f) scale(%.3f)">%s</g>' % (a[0], a[1], it[2] * scale, it[3]))
            if it[0] == "text":
                a = T(it[1])
                out.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-weight="%s" text-anchor="%s" fill="%s"%s>%s</text>'
                           % (a[0], a[1], it[3] * scale, it[4], it[5], it[6], ' font-family="%s"' % it[7] if it[7] else "", it[2]))
        for it in self.items:
            if it[0] == "line":
                out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f"/>' % (d(it[1]), it[2], it[3]))
        for p, text, dx, dy in self.calls:
            a = T(p); b = (a[0] + dx, a[1] + dy)
            out.append('<path d="M%.2f %.2f L%.2f %.2f" stroke="#c00" stroke-width="0.15" fill="none"/>' % (a + b))
            out.append('<circle cx="%.2f" cy="%.2f" r="0.45" fill="#c00"/>' % a)
            out.append('<text x="%.2f" y="%.2f" font-size="2.4" fill="#c00" text-anchor="%s">%s</text>'
                       % (b[0] + (0.8 if dx >= 0 else -0.8), b[1] + 0.8, "start" if dx >= 0 else "end", text))
        return "\n".join(out), (x1 - x0) * scale, (y1 - y0) * scale


PARTS = {k: v for k, v in BODIES.items() if "plug" not in k and not k.startswith("screw")}
GREY, PCB, TAN = "#d9dadb", "#3f8f5a", "#c9a36a"
LEDCOL = {"ledG": "#2fbf4f", "ledY": "#e8c020", "ledB": "#3060e0", "ledR": "#d83030"}
def section(v, at, clip=None):
    """Every body the plane cuts, each in its colour; clip is a box that bounds the view."""
    k = (lambda s: s.common(clip)) if clip else (lambda s: s)
    v.cut(k(sleeve), at, GREY); v.cut(k(board), at, PCB)
    for name, b in PARTS.items():
        if name != "board":
            body = k(box(*b))
            if body.Volume > 0.001:
                v.cut(body, at, LEDCOL[[c for y, n, c in LED if "LED " + n == name][0]] if name.startswith("LED") else TAN)

v1 = View("plan", "1. From above", "Twice size. %.1f x %.1f mm at the corners, %.1f across the sides. Power end up, open end down." % (2 * EX, 2 * EY, 2 * (XW + WALL)))
v1.outline(sleeve)
for y, name, col in LED:
    c = v1.at(LED_X, y, 0)
    v1.items.append(("fill", [[(c[0] + HOLE / 2 * math.cos(a * math.pi / 18), c[1] + HOLE / 2 * math.sin(a * math.pi / 18)) for a in range(36)]], LEDCOL[col]))
v1.call(LED_X, LED[0][0], ZT, "%.1f mm hole over each LED, in a well %.1f mm deep" % (HOLE, ZT - ZF - SKIN), -8, -7)
v1.call(lx1 - 6.0, 30.0, ZT, "label pocket, %.1f x %.1f x %.1f, as on the two-piece case" % (lx1 - lx0, ly1 - ly0, ld), 14, 8)
v1.call((c0 + c1) / 2, MOUTH + 0.8, ZL, "catch tab: press to free the board", 6, 9)
v2 = View("plan", "2. Cut at the board's top face, board out", "Twice size. The track, the fingers and the catch.")
low = sleeve.common(Part.makeBox(200, 200, 30, V(-100, -100, -0.05 - 30)))
v2.outline(low)
v2.call(BX0 + 0.3, 40.0, ZL, "ledge under the board's edge", -8, 4)
v2.call(BX1 + 0.25, PADS[1], -0.5, "guide pad, 0.15 mm from the board", 7, -5)
v2.call(FINGERS[0][0] + 6, FINGERS[0][1], -BT - 1, "spring finger", 6, -8)
v2.call(FINGERS[2][0] + 6, FINGERS[2][1], -BT - 1, "spring finger", 8, 7)
v2.call(cr + 8, (yb + yc) / 2, ZL, "catch beam, rooted at its left", -14, 9)
v2.call((c0 + c1) / 2, BL + 0.8, zb, "bump behind the board's edge", 9, 6)
v2.call(KEYS[1][0], KEYS[1][1], ZS, "keyhole for a #6 pan head", 8, -6)
v2.call(TABS[1][0] + 3, WT + 0.3, 0, "stop", 3, -8)
v3 = View("sensor", "3. Open end", "The board slides in here; J3, J5 and J2 stand in it.")
v3.outline(sleeve)
v3.call((c0 + c1) / 2, MOUTH, ZL, "catch tab", 6, 9)
v3.call(BX0 - 0.1, 50.0, 0.8, "rail", -9, -6)
v4 = View("power", "4. Power end", "Windows for 24 VAC, the Pico's port and the USB jack, left to right.")
v4.outline(sleeve)
v5 = View("left", "5. Left side", "%.1f mm high. Power end at the left." % (ZT - ZB))
v5.outline(sleeve)
va = View("left", "A. Section along the LED column, x 3.2", "Twice size. The floor of the well is %.1f mm thick, %.1f mm above the LEDs." % (SKIN, AIR))
section(va, -X(LED_X))
va.call(LED_X, LED[3][0], 8.0, "well, open to the face", 30, -6)
va.call(LED_X, LED[4][0], ZF + SKIN / 2, "%.1f mm floor, %.1f mm hole" % (SKIN, HOLE), 22, 14)
va.call(LED_X, LED[1][0], 0.5, "LED", -12, 16)
vb = View("left", "B. Section along the catch, x %.1f" % ((c0 + c1) / 2), "Twice size. The bump stands %.1f mm up the board's trailing edge." % CATCH_H)
section(vb, -X((c0 + c1) / 2))
vb.call((c0 + c1) / 2, BL + 0.8, zb, "bump", 8, -8)
vb.call((c0 + c1) / 2, MOUTH + 0.6, ZL - 0.4, "tab: press toward the floor", 8, 8)
vb.call((c0 + c1) / 2, 30.0, 3.0, "Pico W", 4, -8)
vb.call((c0 + c1) / 2, -0.2, 0.8, "tab over the leading edge", -6, -12)
vc = View("sensor", "C. Section across at y 12, through both rails", "Twice size.")
section(vc, -Y(12.0))
vc.call(BX0 + 0.3, 12.0, 0.8, "rail", -8, -7)
vc.call(BX1 - 0.3, 12.0, 0.8, "rail", 8, -7)
vc.call(BX0 + 0.6, 12.0, ZL - 0.5, "ledge", -8, 8)
vc.call(54.0, 12.0, 6.0, "J1", 6, -8)

sheet, y = [], 14.0
for row in (((v1, 2), (v2, 2)), ((v3, 1), (v4, 1), (v5, 1)), ((va, 2), (vb, 2)), ((vc, 2),)):
    x, hmax = 48.0, 0
    for v, k in row:
        g, w, h = v.svg(x, y + 8, k)
        sheet.append(g); x += w + 44; hmax = max(hmax, h)
    y += hmax + 34
    width = max(x, locals().get("width", 0))
svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="100%%" height="100%%" viewBox="0 0 %.0f %.0f" '
       'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%%" height="100%%" fill="#fff"/>\n'
       '<text x="48" y="9" font-size="4.6" font-weight="bold">AirMaster carrier Rev D: one-piece case, a sleeve</text>\n%s\n</svg>\n'
       % (width, y, "\n".join(sheet)))
open(os.path.join(DOCS, "air-handler-pico-revd-sleeve.svg"), "w").write(svg)
print("wrote docs/airmaster/rev-d/air-handler-pico-revd-sleeve.svg")

# --- models for the render
if MODELS:
    os.makedirs(MODELS, exist_ok=True)
    def cbox(x0, x1, y0, y1, z0, z1):
        return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    def ccyl(x, y, r, z0, z1):
        return Part.makeCylinder(r, z1 - z0, V(x, y, z0))
    COL = {"tray": (.74, .75, .76), "cap": (.80, .81, .82), "black": (.07, .07, .08), "metal": (.50, .50, .52),
           "head": (.42, .42, .44), "plugW": (.80, .80, .78), "plugG": (.05, .42, .20), "wireR": (.75, .10, .10),
           "wireK": (.05, .05, .05), "wireW": (.9, .9, .9), "wireY": (.85, .75, .15), "cable": (.13, .13, .14),
           "ledG": (.15, .85, .25), "ledY": (.95, .80, .10), "ledB": (.15, .35, .95), "ledR": (.90, .12, .10)}
    def wrl(name, parts):
        with open(os.path.join(MODELS, name), "w") as f:
            f.write("#VRML V2.0 utf8\n")
            for shape, col in parts:
                c = COL[col]
                verts, tris = shape.tessellate(0.05)
                f.write("Shape {\n appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f "
                        "ambientIntensity 0.3 %sspecularColor 0.2 0.2 0.2 shininess 0.2 } }\n" % (c + (("emissiveColor %.3f %.3f %.3f " % c) if col.startswith("led") else "",)))
                f.write(" geometry IndexedFaceSet { creaseAngle 0.5 coord Coordinate { point [\n")
                f.write(",".join("%.3f %.3f %.3f" % (v.x, v.y, v.z) for v in verts))
                f.write("] }\n coordIndex [\n")
                f.write(",".join("%d,%d,%d,-1" % t for t in tris))
                f.write("] }\n}\n")
    def ptsm(n, xc):
        hw = (n - 1) * 1.25 + 2.1
        b = cbox(X(xc) - hw, X(xc) + hw, -HY, -HY + 7.5, 0, 5.0)
        return b.cut(cbox(X(xc) - hw + 0.6, X(xc) + hw - 0.6, -HY - 1, -HY + 4.5, 0.8, 4.2))
    jx = X(14.7)
    jack = cbox(jx - 6.58, jx + 6.58, HY - 10.9, HY + 2.8, 0, 7.1).cut(cbox(jx - 6.1, jx + 6.1, HY - 9.4, HY + 3.8, 0.9, 6.2))
    jack = jack.fuse(cbox(jx - 5.8, jx + 5.8, HY - 8.2, HY + 2.3, 3.0, 4.6))
    parts = [(ptsm(2, 6.25), "black"), (ptsm(2, 17.85), "black"), (ptsm(3, 56.5), "black"), (jack, "metal"),
             (cbox(X(48.49), X(58.09), Y(39.1), Y(17.1), 0, 12.0), "black")]
    for y, name, col in LED:
        parts.append((cbox(X(LED_X) - 1.0, X(LED_X) + 1.0, Y(y) - 0.625, Y(y) + 0.625, 0, 0.8), col))
    wrl("parts.wrl", parts)
    wrl("tray.wrl", [(sleeve, "tray")])
    wrl("cap.wrl", [(Part.makeCylinder(HOLE / 2, 0.05, V(X(LED_X), Y(y), ZF + SKIN)), col) for y, name, col in LED])
    def wire(x, y0, y1, z, col, r=0.75):
        return (Part.makeCylinder(r, abs(y1 - y0), V(x, min(y0, y1), z), V(0, 1, 0)), col)
    pl = []
    for xc, n, cols in ((6.25, 2, ("wireW", "wireW")), (17.85, 2, ("wireW", "wireW")), (56.5, 3, ("wireR", "wireY", "wireK"))):
        a = (n - 1) * 2.5
        hw = a / 2 + 2.0
        pl.append((cbox(X(xc) - hw, X(xc) + hw, -HY - 11.4, -HY + 4.4, 0.9, 4.1).fuse(cbox(X(xc) - hw, X(xc) + hw, -HY - 11.4, -HY - 0.5, 0, 5.2)), "plugW"))
        for i, c in enumerate(cols):
            pl.append(wire(X(xc) - a / 2 + i * 2.5, -HY - 34, -HY - 11, 2.6, c, 0.7))
    xc = X(54.5)
    pl.append((cbox(xc - 5.0, xc + 5.0, HY - 0.5, HY + 13, 0.4, 9.5), "plugG"))
    for dx, c in ((1.905, "wireR"), (-1.905, "wireK")):
        pl.append((ccyl(xc + dx, HY + 8.5, 1.3, 9.5, 10.0), "metal"))
        pl.append(wire(xc + dx, HY + 12.5, HY + 36, 4.0, c, 0.95))
    pl.append((cbox(jx - 6.0, jx + 6.0, HY - 8.2, HY + 5.3, 1.0, 5.5), "metal"))
    pl.append((cbox(jx - 8.0, jx + 8.0, HY + 5.3, HY + 27.5, -0.75, 7.25), "cable"))
    pl.append(wire(jx, HY + 27, HY + 48, 3.25, "cable", 2.3))
    wrl("plugs.wrl", pl)
    print("wrote models to", MODELS)
