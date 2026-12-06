#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""The printed case of the AirMaster carrier Rev D: a base and a top (docs/airmaster/rev-d/air-handler-pico-revd-plan.md).

Run with FreeCAD's command-line Python:  freecadcmd ahpd-case.py
Writes ahpd-case/airmaster-base-d1.{step,stl} and ahpd-case/airmaster-top-d1.{step,stl} beside this script (the
name carries the case's revision, REV), the review
drawing docs/airmaster/rev-d/air-handler-pico-revd-case.svg, and with AHPD_MODELS set, the VRML models of ahpd-render.sh in that
folder (tray.wrl, cap.wrl, parts.wrl, plugs.wrl).

The base is a plate that stays on the air handler, on VHB tape or two #6 screws through its slots. The top is the
shell and it carries the board: the board presses in from below, parts toward the face, against four pins under the
face, between eight ribs that locate its edge, and four hooks that hang from the face inside the walls catch its
back. Every connector stands in a notch that is open toward the base. The side walls bow outward, and the hooks
and the latch stand in the room that gives. The latch is an arm on each side of the base: two ears on the arm sit
over shoulders in the top's wall, and a paddle on the arm fills a slot in the wall. Pressing the two paddles
together frees the top, which comes away with the board and its plugs. A tongue on the base stands inside the top's
walls and locates it, and four spring fingers on the base press the board against its pins and the top against the
ears, so nothing rattles whatever the print's tolerance. Each of the six status LEDs stands under a shaft in a
block on the left of the top, and a clear light pipe, Bivar PLPC2-500, drops into each from inside and is trapped
between a lip at the face and the board. One pocket in the face takes the label, which names the LEDs down its left
edge and each port at its notch.

Positions are given in the board's own frame, as gen-ah-pico-d.py leaves it (x 0.3-65.7, y 0-56 from the top
edge, millimetres), z 0 on the board's top face and positive toward the top's face.
"""
import math, os, sys
import FreeCAD as App
import Part
import MeshPart
import TechDraw
V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ahpd-case")
REV = "d1"             # the case's revision, in every file name it writes for a print service: Rev D.1
DOCS = os.path.join(HERE, "..", "docs", "airmaster", "rev-d")
MODELS = os.environ.get("AHPD_MODELS")
FONT = os.environ.get("AHPD_FONT", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
os.makedirs(OUT, exist_ok=True)

BX0, BX1, BL, BT = 0.3, 65.7, 56.0, 1.6           # the board
OX, OY = (BX0 + BX1) / 2, BL / 2
X = lambda x: x - OX
Y = lambda y: OY - y
HX, HY = (BX1 - BX0) / 2, BL / 2                  # board half sizes

GAP = 0.4              # board to wall at the ends and the corners; ribs in the top close it to SNUG
SNUG = 0.15            # board to a locating rib: a rib is narrow, so a tight print scrapes it and still closes
WALL = 2.4
FLOOR = 2.0            # the base plate
STAND = 3.5            # under the board: a #6 pan head stands 2.4, the through-hole leads 2.6
ROOM = 13.0            # above the board: U1 is 12.0 tall
TOP = 2.0
SAG = 3.4              # how far each side wall bows out at mid length: the room the hooks and latches stand in
IX, IY = HX + GAP, HY + GAP                       # cavity half sizes at the corners
EX, EY = IX + WALL, IY + WALL                     # outside half sizes at the corners
XW = IX + SAG                                     # inside face of a side wall at mid length
BOW_R = (IY ** 2 + SAG ** 2) / (2 * SAG)          # the side walls' radius, and its centre on the x axis
BOW_C = XW - BOW_R
ZS = -BT - STAND                                  # the seam: the top's walls stand on the base plate here
ZB = ZS - FLOOR                                   # outside bottom
ZT = ROOM + TOP                                   # outside top
CORNER, CROWN = 4.5, 2.5                          # the outside's corner radius in plan, and the face's edge radius
REVEAL = (0.6, 0.8)                               # a groove round the seam, cut in the top: depth, height
FIT, TOUCH = 0.25, 0.0                            # top's wall to the base's tongue, and to the bumps on it: they meet the wall
SLOP = 0.5             # the most the top can slide on the base: bumps that print flat and a print 0.25 mm wide
WL, WR = BX0 - GAP, BX1 + GAP                     # inside faces of the side walls at the corners, board frame
WT, WB = -GAP, BL + GAP                           # inside faces of the power-end and sensor-end walls

# the four pins under the top's face; a spring finger on the base presses the board against each
PINS = [(2.4, 14.5), (62.6, 7.6), (2.4, 44.1), (49.5, 42.0)]
# the fingers: where each tip meets the board's back, and which way its beam runs from there to its root.
# Every beam runs across the case, as the hooks and latch arms bend across it, so one build direction suits them all
FINGERS = ((3.8, 14.5, 1, 0), (62.0, 12.5, -1, 0), (3.8, 44.1, 1, 0), (49.5, 42.0, -1, 0))
FINGER_L, FINGER_W, FINGER_T, PRELOAD = 12.0, 4.0, 1.2, 0.9
# notches in the top's end walls, open toward the base: centre x, half width, height above the board
TOP_NOTCH = (("USB", 14.7, 7.0, 7.5), ("PGM", 35.5, 6.3, 5.6), ("24 VAC", 54.5, 5.3, 10.6))
BOT_NOTCH = (("SUP", 6.25, 3.9, 6.0), ("RET", 17.85, 3.9, 6.0), ("1-WIRE", 56.5, 5.1, 6.0))
NOTCH_R = 0.8
# a tab on the base stands in each notch and closes it to 1 mm under the connector: its top, above the board's top
# face, and its clearance to each side of the notch. The micro-USB plug hangs 1.2 mm below that face, so its tab
# stops at the tongue's height. The 24 VAC plug reaches down to the base, so that notch has none
TAB_TOP = {"PGM": -2.0, "24 VAC": None}
TAB_Z, TAB_GAP = -1.0, 0.3
# the light pipe over each LED: Bivar PLPC2-500, clear polycarbonate (drawing PLPC2-XXX rev F). Body 1.9 mm with ribs
# to 2.1, lens 2.3 mm on a head 0.3 deep, 12.7 mm overall. It is made to press into a drilled 2.0 mm hole; here it
# is dropped loose into a printed hole instead, head toward the LED, and trapped between a lip at the face and the
# board, so the case needs no drilling, no press fit and no glue.
PIPE_L, PIPE_D, PIPE_LENS = 12.7, 1.9, 2.3
PIPE_HOLE = 2.7        # printed: clears the 2.3 mm head at the looser limit of SLS, +/-0.3
LIP, APERTURE = 0.8, 1.5                          # the lip at the face that stops the pipe, and the window through it;
                                                  # 0.8 mm is the printer's least wall
FLOAT = 0.4            # the pipe's play between the lip and its LED; 0.1 to 0.7 over the print's tolerance
SEAT = ZT - (0.9 + FLOAT + PIPE_L + LIP)          # the lip's top sits this far under the face, in a sunk strip
GRIP = 3.0             # the guide hole's depth under the lip; below it the shaft is wide
LED_X = 3.2
LED = ((21.0, "PWR", "ledG"), (25.0, "FAN", "ledY"), (29.0, "Y1", "ledB"), (33.0, "Y2", "ledB"),
       (37.0, "W1", "ledR"), (41.0, "W2", "ledR"))
CELL = (1.0, 5.4, 1.35)                           # the wide shaft over each LED: x0, x1, half length along y,
                                                  # the guide hole's radius, so the two meet without a step
# the other top, AHPD_LEDS=skin, has no pipes and no holes: a well in the face goes down to a floor SKIN thick that
# stands AIR above the LEDs, and each LED shows as a spot on the floor. It must print in white nylon, undyed.
LEDS = os.environ.get("AHPD_LEDS", "pipe")
# A third top, AHPD_LEDS=well, is for black nylon: the same well with a floor 1.0 mm thick and a hole through it over
# each LED. Under the floor each LED stands in a cell walled on four sides, so its light leaves by its own hole.
SKIN, AIR = (1.0 if LEDS == "well" else 0.8), 0.5
HOLE = 1.6             # the hole over each LED in the well's floor
WELL_R, MOUTH = 1.5, 0.8                          # the well's corner radius in plan, and the chamfer round its mouth
SUFFIX = {"pipe": "", "skin": "-skin", "well": "-well"}[LEDS]
BLOCK_X = 0.0          # the LED block's outer face: it hangs from the face and stands clear of the bowed wall
LABEL = (7.6, 65.0, 0.5, 55.5, 0.3)               # the label's pocket in the face: x0, x1, y0, y1, depth
# board hooks: arms that hang from the face inside the bowed walls, each with a barb under the board's back.
# side (+1 the right wall, -1 the left), centre along the wall measured from mid length toward the power end
HOOKS = ((1, 14.0), (1, -14.0), (-1, 14.0), (-1, -19.3))
HOOK_W, HOOK_T = 5.0, 1.2
# a barb's catch face slopes, so the hook's spring wedges the board up against the pins and takes up the print's
# tolerance: the slope in degrees, how far the hook stands bent with the board home, and how far the barb's tip
# stands inboard of the board's edge with the hook at rest
SLOPE, NIP, REACH = 25.0, 0.8, 1.45
# ribs in the top that locate the board's edge: on the side walls (side, position as for HOOKS), and on the end
# walls between the notches (board x)
SIDE_RIBS = ((1, 18.5), (1, -18.5), (-1, 18.5), (-1, -24.0))
END_RIBS = {"T": (25.5, 45.5), "B": (28.0, 45.0)}
RIB_W = 1.2
# the latch: an arm on each side of the base, at mid length, standing inside the top's wall. Two ears on the arm
# sit over shoulders in a pocket in the wall; a paddle on the arm fills a slot in the wall and stands proud of it.
# Pressing the two paddles together moves the ears out of the pockets.
ARM_T, ARM_HW, ARM_GAP = 1.2, 7.2, 0.45           # the arm: thickness, half width, clearance to the wall
NECK_HW, SLOT_HW, POCKET_HW = 4.7, 5.0, 7.6
ZSH = 8.0              # the shoulders' height above the board
EAR, PROUD = 1.1, 1.0  # how far an ear stands into the wall past its inside face, and the paddle past its outside
ZPAD = ZSH - 2.0       # the arm bends below this height; above it the paddle's neck stiffens it
RIM_T, RIM_TOP = 1.4, -2.0
SCREWS = ((12.0, 28.0, "x"), (44.0, 28.0, "y"))   # slots for #6 pan heads, 4.0 wide and 10 long
SLOT_W, SLOT_L = 4.0, 10.0
# an arrow sunk in the base's floor, between the screw slots, points to the power end: centre x, tip y, tail y,
# head length, head width, shaft width, depth
ARROW = (29.0, 21.5, 34.5, 5.0, 7.0, 2.0, 0.6)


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

# --- top: a shell with bowed sides, a rounded face edge and a groove at the seam
shell = plan(WALL, ZS, ZT, CORNER)
shell = shell.makeFillet(CROWN, [e for e in shell.Edges if e.BoundBox.ZMin > ZT - 0.01])
top = shell.cut(plan(0, ZS - 1, ROOM, 1.0))
top = top.cut(plan(WALL + 1, ZS - 1, ZS + REVEAL[1]).cut(plan(WALL - REVEAL[0], ZS - 2, ZS + 2, CORNER - REVEAL[0])))
cx0, cx1, ch = CELL
# the LED column: a block hanging from the face with a shaft over each LED. With the top face down on the
# bench a pipe drops into each shaft, head up; pressing the board in traps all six. Each pipe then stands between a
# 0.8 mm lip at the face, with a 1.5 mm window through it, and its LED, with 0.4 mm of play. A strip of the face is
# sunk to put the lip at that height. With no pipe fitted the same shaft is an open hole over the LED.
tr0, tr1 = LED[0][0] - 2.8, LED[-1][0] + 2.8      # flush with the outer faces of the first and last walls
ZF = 0.9 + AIR                                    # the well floor's underside
top = top.fuse(box(BLOCK_X, cx1 + 1.0, tr0, tr1, 1.2 if LEDS == "pipe" else ZF, ROOM + 0.1))   # 1.0 mm between a shaft and the room beside it
for y in [LED[0][0] - 2.0] + [l[0] + 2.0 for l in LED]:                             # the walls reach down between the LEDs
    top = top.fuse(box(BLOCK_X, cx1, y - 0.8, y + 0.8, 0.3, 1.3 if LEDS == "pipe" else ZF + 0.1))
ZL = ZT - SEAT - LIP                              # the lip's underside, which the pipe meets
if LEDS == "pipe":
    strip = box(cx0 - 0.4, cx1 + 0.4, tr0 + 0.6, tr1 - 0.6, ZT - SEAT, ZT + 1)      # the sunk strip, its ends rounded
    top = top.cut(strip.makeFillet(1.5, [e for e in strip.Edges if upright(e)]))
    for y, name, col in LED:
        top = top.cut(box(cx0, cx1, y - ch, y + ch, 0, ZL - GRIP))
        top = top.cut(cyl(LED_X, y, PIPE_HOLE / 2, ZL - GRIP - 0.1, ZL))
        top = top.cut(cyl(LED_X, y, APERTURE / 2, ZL - 0.1, ZT + 1))
    PIPES = [(cone(LED_X, y, PIPE_LENS / 2, PIPE_D / 2, ZL - PIPE_L, ZL - PIPE_L + 0.3)
              .fuse(cyl(LED_X, y, PIPE_D / 2, ZL - PIPE_L + 0.3, ZL)), col) for y, name, col in LED]
else:                  # the well: one trough over the column, its walls the block's, its floor the skin over the LEDs
    wy0, wy1 = LED[0][0] - 2.0, LED[-1][0] + 2.0
    well = box(cx0, cx1, wy0, wy1, ZF + SKIN, ZT + 1)
    top = top.cut(well.makeFillet(WELL_R, [e for e in well.Edges if upright(e)]))
    wb = box(cx0 - 0.1, cx1 + 0.1, wy0 - 0.1, wy1 + 0.1, ZT - 0.01, ZT + 0.01).BoundBox
    top = top.makeChamfer(MOUTH, [e for e in top.Edges if wb.isInside(e.BoundBox)])
    PIPES = []
    if LEDS == "well":
        top = top.fuse(box(BLOCK_X, cx0, tr0, tr1, 0.3, ZF + 0.1))                  # the cells' outer wall, down to the board
        top = top.fuse(box(cx1, cx1 + 1.0, tr0, tr1, 1.1, ZF + 0.1))                # and inner wall, over R5 to R10
        for y, name, col in LED:
            top = top.cut(cyl(LED_X, y, HOLE / 2, ZF - 0.1, ZF + SKIN + 0.1))
for x, y in PINS:      # the two pins beside the LED column are straight, so neither tapers into a shaft
    top = top.fuse(cyl(x, y, 1.2, 0.1, ROOM + 0.1) if x < 10 else cone(x, y, 1.2, 2.6, 0.1, ROOM + 0.1))
for notches, end in ((TOP_NOTCH, "T"), (BOT_NOTCH, "B")):
    for name, xc, hw, h in notches:                # each notch's upper corners are rounded
        y0, y1 = (WT + 0.1, WT - WALL - 1) if end == "T" else (WB - 0.1, WB + WALL + 1)
        n = box(xc - hw, xc + hw, y0, y1, ZS - 1, h)
        top = top.cut(n.makeFillet(NOTCH_R, [e for e in n.Edges if e.BoundBox.ZMin > h - 0.01 and e.BoundBox.XLength < 0.01]))
lx0, lx1, ly0, ly1, ld = LABEL
top = top.cut(box(lx0, lx1, ly0, ly1, ZT - ld, ZT + 1))

# the board's edge is located by ribs, each with a lead toward the base
RIB = lambda d: [(SNUG, -2.4), (SNUG, 1.0), (d, 1.0), (d, -3.9), (SNUG + 0.4, -3.9)]
for sgn, yc in SIDE_RIBS:
    top = top.fuse(sprism(sgn, [(HX + d, z) for d, z in RIB(bow(yc) - HX + 0.5)], yc - RIB_W / 2, yc + RIB_W / 2))
for end, xs in END_RIBS.items():
    for xc in xs:
        e = 0 if end == "T" else BL
        s = -1 if end == "T" else 1
        top = top.fuse(prism_x([(e + s * d, z) for d, z in RIB(GAP + 0.5)], xc - RIB_W / 2, xc + RIB_W / 2))
# the board's hooks hang from the face, inside the walls, and bend outward into the bow as the board passes
TS = math.tan(math.radians(SLOPE))
zp = -BT + 0.1                                    # the board's back with its face on the pins
zc = zp - TS * (REACH - NIP)                      # the catch face at the barb's tip; it rises toward the arm
za = zp + TS * (NIP + 0.2)
HOOK_L = ROOM - zp
barbs = []
for sgn, yc in HOOKS:
    a0, a1 = yc - HOOK_W / 2, yc + HOOK_W / 2
    top = top.cut(sbox(sgn, a0 - 0.8, a1 + 0.8, HX + 0.2, HX + 0.2 + HOOK_T + REACH + 0.4, ZS - 1, ROOM))   # room to bend
    top = top.fuse(sbox(sgn, a0, a1, HX + 0.2, HX + 0.2 + HOOK_T, zc - 2.6, ROOM + 0.1))
    barbs.append((sgn, sprism(sgn, [(HX + 0.2, za), (HX - REACH, zc), (HX - REACH, zc - 0.6), (HX + 0.2, zc - 2.6)], a0, a1)))
    for x0, dx in ((HX + 0.2, -1.0), (HX + 0.2 + HOOK_T, 1.0)):       # a gusset each side of the root
        top = top.fuse(sprism(sgn, [(x0, ROOM + 0.1), (x0 + dx, ROOM + 0.1), (x0, ROOM - 1.0)], a0, a1))
# the latch: a slot for the paddle, open toward the base, and a pocket each side of it whose floor is a shoulder
for sgn in (1, -1):
    top = top.cut(sbox(sgn, -SLOT_HW, SLOT_HW, XW - 0.6, XW + WALL + 1, ZS - 1, ZSH + 3.7))
    top = top.cut(sbox(sgn, -POCKET_HW, POCKET_HW, XW - 0.6, XW + EAR + 0.15, ZSH, ZSH + 3.9))
top_open = top                                    # the top with its hooks bent clear, as the board passes them
top_fit = top                                     # the top with the board home: each hook bent out by the board's edge
for sgn, b in barbs:
    top = top.fuse(b)
    top_fit = top_fit.fuse(b.translated(V(sgn * (NIP + 0.1 / TS + 0.02), 0, 0)))
top = top.removeSplitter()

# --- base: a plate, a tongue inside the top's walls, two latch arms and four spring fingers
base = plan(WALL, ZB, ZS, CORNER)
base = base.makeChamfer(0.8, [e for e in base.Edges if e.BoundBox.ZMax < ZB + 0.01])
rim = plan(-FIT, ZS - 0.1, RIM_TOP, 0.8).cut(plan(-FIT - RIM_T, ZS - 1, 0, 0.4))
for sgn, lo, hi in ((1, -19.6, 19.6), (-1, -25.2, 19.6)):         # no tongue where a hook, a rib or a latch arm stands
    rim = rim.cut(sbox(sgn, lo, hi, HX - 3, XW + 1, ZS, 1))
for end, xs in END_RIBS.items():
    for xc in xs:
        rim = rim.cut(box(xc - RIB_W / 2 - 0.6, xc + RIB_W / 2 + 0.6, -3, 3, ZS, 1) if end == "T"
                      else box(xc - RIB_W / 2 - 0.6, xc + RIB_W / 2 + 0.6, BL - 3, BL + 3, ZS, 1))
base = base.fuse(rim)
def bump(xc, yc, nx, ny):
    """A bump on the tongue at a point on its outer face, standing to TOUCH from the top's wall."""
    r, out = 0.8, FIT - TOUCH
    c = V(xc - nx * (r - out), yc - ny * (r - out), 0)
    return Part.makeCylinder(r, RIM_TOP - 0.6 - ZS + 0.1, c + V(0, 0, ZS - 0.1)).fuse(
        Part.makeCone(r, r - 0.4, 0.6, c + V(0, 0, RIM_TOP - 0.6)))
BUMPS = [(X(x), IY - FIT, 0, 1) for x in (25.5 + 2.4, 45.5 - 2.4)] + [(X(x), -IY + FIT, 0, -1) for x in (28.0 + 2.4, 45.0 - 2.4)]
for sgn in (1, -1):
    for yc in (23.5, -26.6 if sgn < 0 else -23.5):
        a = math.atan2(yc, bow(yc, -FIT) - BOW_C)
        BUMPS.append((sgn * bow(yc, -FIT), yc, sgn * math.cos(a), math.sin(a)))
for b in BUMPS:
    base = base.fuse(bump(*b))
groove = plan(WALL + 1, ZS - 1, ZS + REVEAL[1]).cut(plan(WALL - REVEAL[0], ZS - 2, ZS + 2, CORNER - REVEAL[0]))
for notches, end in ((TOP_NOTCH, "T"), (BOT_NOTCH, "B")):
    for name, xc, hw, h in notches:            # the tab fills the wall's thickness and stands on the tongue
        zt = TAB_TOP.get(name, TAB_Z)
        if zt is None:
            continue
        yi, yw, yo = (WT + FIT + RIM_T, WT, WT - WALL - 1) if end == "T" else (WB - FIT - RIM_T, WB, WB + WALL + 1)
        tab = box(xc - hw + TAB_GAP, xc + hw - TAB_GAP, yi, yo, ZS - 0.1, RIM_TOP)
        if zt > RIM_TOP + 0.2:
            up = box(xc - hw + TAB_GAP, xc + hw - TAB_GAP, yw, yo, RIM_TOP - 0.1, zt)
            tab = tab.fuse(up.makeChamfer(0.4, [e for e in up.Edges if e.BoundBox.ZMin > zt - 0.01 and e.BoundBox.XLength < 0.01]))
        base = base.fuse(tab.common(plan(WALL, ZS - 0.2, 1, CORNER)).cut(groove))
for sgn in (1, -1):
    xa = XW - ARM_GAP                              # the arm's outer face
    arm = sbox(sgn, -ARM_HW, ARM_HW, xa - ARM_T, xa, ZS - 0.1, ZSH + 3.3)
    arm = arm.fuse(sprism(sgn, [(xa - ARM_T, ZS - 0.1), (xa - ARM_T - 1.2, ZS - 0.1), (xa - ARM_T, ZS + 1.2)], -ARM_HW, ARM_HW))
    for a0, a1 in ((NECK_HW, ARM_HW), (-ARM_HW, -NECK_HW)):       # the ears: flat underneath, ramped on top
        arm = arm.fuse(sprism(sgn, [(xa, ZSH + 0.1), (XW + EAR, ZSH + 0.1), (XW + EAR, ZSH + 0.9), (xa, ZSH + 3.2)], a0, a1))
    arm = arm.fuse(sbox(sgn, -NECK_HW, NECK_HW, xa, XW + WALL - 0.1, ZPAD, ZSH + 3.3))          # the neck
    pad = sbox(sgn, -NECK_HW, NECK_HW, XW + WALL - 0.2, XW + WALL + PROUD, ZS + 0.5, ZSH + 3.3)   # the paddle
    pad = pad.makeFillet(0.6, [e for e in pad.Edges if abs(abs(e.CenterOfMass.x) - (XW + WALL + PROUD)) < 0.01])
    base = base.fuse(arm.fuse(pad))
tips = []
for tx, ty, dx, dy in FINGERS:
    w, zt = FINGER_W / 2, -BT - 0.8               # the beam's top face
    ex, ey = tx + dx * FINGER_L, ty + dy * FINGER_L                 # where the beam meets its root block
    fx, fy = ex + dx * 3.0, ey + dy * 3.0
    beam = box(min(tx - w, fx - w) if dy else min(tx - dx * w, fx), max(tx + w, fx + w) if dy else max(tx - dx * w, fx),
               min(ty - dy * w, fy) if dy else ty - w, max(ty - dy * w, fy) if dy else ty + w, zt - FINGER_T, zt)
    root = box(min(ex, fx) if dx else tx - w, max(ex, fx) if dx else tx + w,
               min(ey, fy) if dy else ty - w, max(ey, fy) if dy else ty + w, ZS - 0.1, zt)
    base = base.fuse(beam).fuse(root)
    tips.append(cone(tx, ty, 1.5, 0.7, zt - 0.05, -BT + PRELOAD))
base_fit = base                                   # the base as it stands closed: the fingers' tips are bent down
for t in tips:
    base = base.fuse(t)
for x, y, way in SCREWS:
    dx, dy = ((SLOT_L - SLOT_W) / 2, 0) if way == "x" else (0, (SLOT_L - SLOT_W) / 2)
    slot = box(x - dx - (SLOT_W / 2 if dy else 0), x + dx + (SLOT_W / 2 if dy else 0),
               y - dy - (SLOT_W / 2 if dx else 0), y + dy + (SLOT_W / 2 if dx else 0), ZB - 1, ZS + 1)
    for sx, sy in ((-dx, -dy), (dx, dy)):
        slot = slot.fuse(cyl(x + sx, y + sy, SLOT_W / 2, ZB - 1, ZS + 1))
    base = base.cut(slot)
    base_fit = base_fit.cut(slot)
ax, ay0, ay1, ah, aw, asw, ad = ARROW
apts = [(ax, ay0), (ax + aw / 2, ay0 + ah), (ax + asw / 2, ay0 + ah), (ax + asw / 2, ay1), (ax - asw / 2, ay1),
        (ax - asw / 2, ay0 + ah), (ax - aw / 2, ay0 + ah)]
aw_ = Part.makePolygon([V(X(x), Y(y), ZS - ad) for x, y in apts + [apts[0]]])
arrow = Part.Face(aw_).extrude(V(0, 0, ad + 1))
assert abs(base.common(arrow).Volume - arrow.Volume * ad / (ad + 1)) < 0.01, "the arrow meets a slot, a finger or the tongue"
base = base.cut(arrow)
base_fit = base_fit.cut(arrow)
base = base.removeSplitter()

# --- fit: no part body may share volume with either half. x0, x1, y0, y1 in the board's frame, z0, z1 above its top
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
for part, (x0, x1, y0, y1, z0, z1) in BODIES.items():
    b = box(x0, x1, y0, y1, z0, z1)
    for shape, name in ((top_fit, "top"), (base_fit, "base")):
        if part.startswith("screw") and name == "base":
            continue                                # the heads sit on the plate
        v = shape.common(b).Volume
        assert v < 0.01, "%s meets the %s: %.2f mm3" % (part, name, v)
    if part.startswith("screw") or "leads" in part:
        assert z1 <= -BT + 0.001 and (part.startswith("screw") and -BT - z1 > 1.0 or "leads" in part), part
for p, col in PIPES:      # drawn against its lip: clear of the top all round, and FLOAT above its LED
    assert top.common(p).Volume < 0.01, "a light pipe meets the top: %.2f mm3" % top.common(p).Volume
    assert abs(p.BoundBox.ZMin - 0.9 - FLOAT) < 0.01 and FLOAT - 0.3 > 0, "a light pipe has no play over its LED"
if LEDS != "pipe":     # over each LED the top is the well's floor and nothing else, whole or with its hole
    for y, name, col in LED:
        v = top.common(box(LED_X - 1.0, LED_X + 1.0, y - 1.0, y + 1.0, 0, ZT + 1)).Volume
        want = (2.0 * 2.0 - (math.pi * HOLE ** 2 / 4 if LEDS == "well" else 0)) * SKIN
        assert abs(v - want) < 0.01, "the floor over LED %s is not %.1f mm: %.2f mm3" % (name, SKIN, v)
v = top_fit.common(base_fit).Volume
assert v < 0.01, "top meets base: %.2f mm3" % v
held = top_fit.common(box(BX0, BX1, 0, BL, -BT - 2.5, -BT - 0.1)).Volume          # the hooks' barbs under the board
assert held > 3.0, "the hooks do not reach under the board"
grip = top.common(board).Volume                   # at rest the barbs stand in the board's edge: that is the preload
assert grip > 1.0, "the hooks do not grip the board: %.2f mm3" % grip
def lifted(dx, dy):
    """What the base's latch ears share with the top once it has slid dx, dy and risen 1 mm: one volume a side."""
    t = top_fit.translated(V(dx, dy, 1.0))
    return [t.common(base_fit.common(sbox(sgn, -POCKET_HW, POCKET_HW, XW - 3, XW + 3, ZSH, ZSH + 4))).Volume for sgn in (1, -1)]
assert min(lifted(0, 0)) > 4.0, "the latch ears do not stand over their shoulders"
hold = min(min(lifted(dx, dy)) for dx in (-SLOP, 0, SLOP) for dy in (-SLOP, 0, SLOP))
assert hold > 1.5, "sliding the top %.1f mm frees a latch" % SLOP
for sgn in (1, -1):    # a pressed arm, its ears clear of the wall, still stands clear of the board and the LED block
    xa = XW - ARM_GAP - ARM_T
    assert (xa - (EAR + 0.4)) - HX > 0.5 and (xa - (EAR + 0.4)) - (HX - (BLOCK_X - BX0)) > 0.3, "a pressed latch arm meets the board"
# the board's way into the top, and the top's way onto the base, are clear but for the barbs and ears that bend
inside = [k for k in BODIES if "plug" not in k and not k.startswith("screw")]
for k in range(1, 19):
    for part in inside:
        x0, x1, y0, y1, z0, z1 = BODIES[part]
        v = top_open.common(box(x0, x1, y0, y1, z0 - k, z1 - k)).Volume
        assert v < 0.01, "%s meets the top %d mm short of its seat: %.2f mm3" % (part, k, v)
ears = Part.makeCompound([sbox(sgn, -POCKET_HW, POCKET_HW, XW - ARM_GAP, XW + 3, ZSH, ZSH + 3.3) for sgn in (1, -1)])
base_open = base_fit.cut(ears)
for k in range(1, 19):
    v = top_fit.translated(V(0, 0, k)).common(base_open).Volume
    assert v < 0.01, "the top meets the base %d mm short of closed: %.2f mm3" % (k, v)
    for part, (x0, x1, y0, y1, z0, z1) in BODIES.items():
        if not part.startswith("screw"):
            v = base_fit.common(box(x0, x1, y0, y1, z0 + k, z1 + k)).Volume
            assert v < 0.01, "%s meets the base %d mm short of closed: %.2f mm3" % (part, k, v)
# the base goes on one way only: turned end for end, its tabs and tongue land on the top's walls, ribs and hooks
turned = base_open.copy()
turned.rotate(V(0, 0, 0), V(0, 0, 1), 180)
wrong = next((k / 4 for k in range(0, 41) if top_fit.translated(V(0, 0, k / 4)).common(turned).Volume < 0.05), 10.0)
assert wrong >= 1.5, "the base also goes on turned end for end: it stands %.2f mm open" % wrong
strain = lambda t, defl, length: 150 * t * defl / length ** 2
flex = ZPAD - ZS                                  # the latch arm bends over this length; the ears stand above it
press = (EAR + 0.3) / (1 + 1.5 * (ZSH + 1 - ZPAD) / flex)
push = lambda w, t, defl, length: 3 * 1700 * (w * t ** 3 / 12) * defl / length ** 3     # newtons, nylon 12 at 1700 MPa
print("fit: %d bodies clear of top and base; hooks bend %.1f mm, strain %.1f %%; latch arms bend %.1f mm at the ears, "
      "strain %.1f %%, %.0f N a paddle; held by %.1f mm3 of ear after a %.1f mm slide; fingers bend %.1f mm, "
      "strain %.1f %%, %.1f N together; turned end for end the base stands %.2f mm open"
      % (len(BODIES), REACH + 0.2, strain(HOOK_T, REACH + 0.2, HOOK_L), EAR + 0.3, strain(ARM_T, press, flex),
         push(2 * ARM_HW, ARM_T, press, flex), hold, SLOP, PRELOAD, strain(FINGER_T, PRELOAD, FINGER_L),
         4 * push(FINGER_W, FINGER_T, PRELOAD, FINGER_L), wrong))

for shape, name in ((base, "airmaster-base-" + REV), (top, "airmaster-top%s-%s" % (SUFFIX, REV)))[1 if SUFFIX else 0:]:
    assert shape.isValid() and len(shape.Solids) == 1, name
    thin = [e.Length for e in shape.Edges if 0.02 < e.Length < 0.3]       # the mark a sliver leaves: a very short edge
    print("%s: %d edges under 0.3 mm%s" % (name, len(thin), ", shortest %.2f" % min(thin) if thin else ""))
    if os.environ.get("AHPD_THIN"):
        for e in shape.Edges:
            if 0.02 < e.Length < 0.3:
                c = e.CenterOfMass
                print("  short edge %.2f at board x %.1f, y %.1f, z %.1f" % (e.Length, c.x + OX, OY - c.y, c.z))
    shape.exportStep(os.path.join(OUT, name + ".step"))
    MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.35).write(os.path.join(OUT, name + ".stl"))
    b = shape.BoundBox
    print("%s: %.1f x %.1f x %.1f mm, %.1f cm3" % (name, b.XLength, b.YLength, b.ZLength, shape.Volume / 1000))
print("closed: %.1f x %.1f x %.1f mm at the corners, %.1f across the sides and %.1f across the paddles"
      % (2 * EX, 2 * EY, ZT - ZB, 2 * (XW + WALL), 2 * (XW + WALL + PROUD)))

# --- the review drawing: plans, elevations and three sections on one sheet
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
def parts_shape(keys=None):
    return [box(*PARTS[k]) for k in (keys or PARTS) if k != "board"]
GREY, DARK, PCB, TAN = "#d9dadb", "#9fa3a8", "#3f8f5a", "#c9a36a"
LEDCOL = {"ledG": "#2fbf4f", "ledY": "#e8c020", "ledB": "#3060e0", "ledR": "#d83030"}
CLEAR = "#bfe6f5"
def section(v, at, clip=None):
    """Every body the plane cuts, each in its colour; clip is a box that bounds the view."""
    k = (lambda s: s.common(clip)) if clip else (lambda s: s)
    v.cut(k(top), at, GREY); v.cut(k(base), at, DARK); v.cut(k(board), at, PCB)
    for name, b in PARTS.items():
        if name != "board":
            col = TAN
            for y, led, c in LED:
                if name == "LED " + led:
                    col = LEDCOL[c]
            body = k(box(*b))
            if body.Volume > 0.001:
                v.cut(body, at, col)
    for p, col in PIPES:
        if not clip:
            v.cut(p, at, CLEAR)

closed = top.fuse(base)
v1 = View("plan", "1. Closed, from above, with its printed label", "Twice size. %.1f x %.1f mm at the corners, %.1f across the paddles. Power end up. Sample values on the label." % (2 * EX, 2 * EY, 2 * (XW + WALL + PROUD)))
v1.outline(closed)
SPOT = {"pipe": APERTURE / 2, "skin": 1.0, "well": HOLE / 2}[LEDS]   # the window's radius, or the spot's on the well floor
for y, name, col in LED:                          # where each LED shows
    c = v1.at(LED_X, y, 0)
    v1.items.append(("fill", [[(c[0] + SPOT * math.cos(a * math.pi / 18), c[1] + SPOT * math.sin(a * math.pi / 18)) for a in range(36)]], LEDCOL[col]))
# the printed label, as proposed: the AirMaster label of Arduino AirMaster/factory/label.py, laid out for this face.
# One rectangle: each port named at its notch with its pin letters at their true positions, the LED names down the
# left edge beside the windows, the title block, and the unit's setup details.
import random
lx0, lx1, ly0, ly1 = LABEL[0] + 0.3, LABEL[1] - 0.3, LABEL[2] + 0.3, LABEL[3] - 0.3
BLUE, LGREY = "#062d60", "#777777"
v1.rect(lx0, ly0, lx1, ly1)
for xc, name, sub in ((14.7, "UNICO", "USB"), (35.5, "PROG", "24 VAC off"), (54.5, "24 VAC", "")):
    v1.tri(xc, ly0 + 0.25, "up")
    v1.text(xc, ly0 + 4.6, name, 2.5, "bold", "middle")
    if sub:
        v1.text(xc, ly0 + 7.3, sub, 2.1, "normal", "middle")
for x, c in ((52.6, "C"), (56.4, "R")):           # J1's pins
    v1.text(x, ly0 + 7.3, c, 2.2, "normal", "middle")
for xc, name, anchor in ((8.6, "SUP", "start"), (17.85, "RET", "middle"), (56.5, "1-WIRE", "middle")):
    v1.tri(xc, ly1 - 0.25, "down")
    v1.text(lx0 + 0.7 if anchor == "start" else xc, ly1 - 5.0, name, 2.5, "bold", anchor)
for x, c in ((54.0, "G"), (56.5, "D"), (59.0, "V")):                   # J2's pins
    v1.text(x, ly1 - 2.6, c, 2.2, "normal", "middle")
v1.text(11.2, ly1 - 2.6, "NTC", 2.0, "normal", "middle"); v1.text(17.85, ly1 - 2.6, "NTC", 2.0, "normal", "middle")
for y, name, col in LED:
    v1.tri(lx0 + 0.3, y, "left")
    v1.text(lx0 + 2.4, y + 0.85, name, 2.3, "bold")
# title block: the board's monogram in the mask's blue, the name, the tag line under it
MONO = ('<circle r="4.775" fill="%s" stroke="%s" stroke-width="0.35"/><circle r="4.425" fill="none" stroke="#fff" stroke-width="0.35"/>'
        '<g fill="#fff"><path d="M -2.35 1.01 L -2.35 -2.51 A 0.24 0.24 0 0 1 -2.11 -2.75 L -1.55 -2.75 A 2 2 0 0 1 -1.55 1.25 L -2.11 1.25 '
        'A 0.24 0.24 0 0 1 -2.35 1.01 Z M -1.55 -1.95 L -1.55 0.45 A 1.2 1.2 0 0 0 -1.55 -1.95 Z" fill-rule="evenodd"/>'
        '<path d="M 0.8 -1.23 A 0.24 0.24 0 0 1 1.04 -1.47 L 1.36 -1.47 A 0.24 0.24 0 0 1 1.6 -1.23 L 1.6 1.59 A 0.14 0.14 0 0 0 1.74 1.73 '
        'L 2.793 1.73 A 0.24 0.24 0 0 1 3.033 1.97 L 3.033 2.29 A 0.24 0.24 0 0 1 2.793 2.53 L 1.04 2.53 A 0.24 0.24 0 0 1 0.8 2.29 Z"/></g>' % (BLUE, BLUE))
# the monogram just below the centre of the name's capitals, and the tag line under the name
MY = 15.6 - 0.716 * 5.6 / 2 + 0.5; MR = (4.775 + 0.175) * 0.95       # 0.5 mm below the capitals' centre, by eye
# the three keep their spacing and stand centred between the label's side margins. Widths are Helvetica's: the name
# is 4.612 em in bold and the tag line 13.837 em in regular
TW = max(6.0 + 4.612 * 5.6, 6.2 + 13.837 * 1.9) + MR      # from the ring's left edge to the longer line's end
TXO = (lx0 + lx1) / 2 - TW / 2 + MR                        # the monogram's centre
v1.items.append(("raw", v1.at(TXO, MY, 0), 0.95, MONO))
v1.text(TXO + 6.0, 15.6, "AirMaster", 5.6, "bold")
v1.text(TXO + 6.2, MY + MR - 0.5, "for the Unico SMART controller", 1.9)        # 0.5 mm above the ring's foot, nearer the name
# the setup block: one line of instruction, then the code beside three key and value groups of one style, the code
# as tall as the three groups together
GX, GP = 20.5, 6.3                             # the block's left edge and the groups' pitch
# the block runs from the instruction's capitals (4.8 above the first key's baseline) to the code's foot (2 * GP + 3.2
# below it), and stands midway between the ring's foot and the tops of the plug names along the bottom edge
CAP = 0.716                                    # Helvetica's capital height, as a share of the font size
GY = ((MY + MR) + (ly1 - 5.0 - CAP * 2.5)) / 2 - ((2 * GP + 3.2) - (3.3 + CAP * 2.1)) / 2
v1.text(GX, GY - 3.3, "To set up, scan the code or join the WiFi:", 2.1)
random.seed(6)
qn = 29                                        # a version 3 code, which the WiFi text needs; this pattern is a stand-in
qy = GY - 1.5; qs = (GY + 2 * GP + 3.2) - qy; qm = qs / qn
for r in range(qn):
    for c in range(qn):
        corner = (r < 7 and c < 7) or (r < 7 and c >= qn - 7) or (r >= qn - 7 and c < 7)
        rr, cc = (r if r < 7 else r - (qn - 7)), (c if c < 7 else c - (qn - 7))
        ring = corner and (min(rr, cc) == 0 or max(rr, cc) == 6 or (2 <= rr <= 4 and 2 <= cc <= 4))
        if ring or (not corner and random.random() < 0.48):
            v1.rect(GX + c * qm, qy + r * qm, GX + (c + 1) * qm, qy + (r + 1) * qm, "#111", "none")
tx = GX + qs + 2.2
for i, (key, value, font) in enumerate((("WiFi", "AirMaster-7K2Q", ""), ("Password", "h7k3m9px", "Menlo, Consolas, monospace"),
                                        ("Serial number", "AM-0006", ""))):
    v1.text(tx, GY + i * GP, key, 1.9, "normal", "start", LGREY)
    v1.text(tx, GY + i * GP + 3.2, value, 2.8, "bold", "start", "#111", font)
v1.text(36.0, ly1 - 0.9, "© 2026 David Lewis", 1.5, "normal", "middle", LGREY)
if LEDS == "pipe":
    v1.call(LED_X, LED[0][0], ZT, "1.5 mm window over a light pipe, Bivar PLPC2-500", -8, -7)
    v1.call(cx0 - 0.4, LED[3][0], ZT, "strip sunk %.1f mm" % SEAT, -8, 0)
else:
    v1.call(LED_X, LED[0][0], ZT, "LED seen through the well's floor" if LEDS == "skin" else "LED seen through its hole", -8, -7)
    v1.call(cx0, LED[3][0], ZT, ("well, %.1f mm deep, no opening" if LEDS == "skin" else "well, %.1f mm deep, a 1.6 mm hole over each LED") % (ZT - ZF - SKIN), -8, 0)
v1.call(lx1 - 1.0, 40.0, ZT, "one printed label, %.1f x %.1f, in a 0.3 mm pocket" % (lx1 - lx0, ly1 - ly0), 16, 6)
v1.call(OX - XW - WALL - PROUD, OY + 2, 6.0, "paddle: press both", -5, 8)
v1.call(OX + XW + WALL + PROUD, OY - 2, 6.0, "paddle: press both", 4, -9)
v2 = View("under", "2. Top from below, board out", "Four hooks hang inside the bowed walls; eight ribs locate the board's edge.")
v2.outline(top)
for sgn, yc in HOOKS:
    v2.call(OX + sgn * (HX + 0.8), OY - yc, -BT - 1, "board hook", 7 * sgn, -7 if yc > 0 else 8)
for i, (x, y) in enumerate(PINS):
    v2.call(x, y, 0.1, "pin", 5 if x < 40 else -5, -4 if i % 2 else 4)
v2.call(LED_X, LED[2][0], 1.2, {"pipe": "pipe shafts", "skin": "skin over each LED", "well": "a walled cell and a hole over each LED"}[LEDS], 9, 3)
v2.call(OX + XW + 0.6, OY - 6.2, ZSH, "pocket and shoulder", 6, 3)
v2.call(END_RIBS["B"][0], BL + 0.2, 0, "rib", 3, 9)
v3 = View("plan", "3. Base, from above", "Tape under the plate, or two #6 pan heads in the slots.")
v3.outline(base)
v3.call(SCREWS[0][0], SCREWS[0][1], ZS, "slot 4 x 10", 3, 14)
v3.call(SCREWS[1][0], SCREWS[1][1], ZS, "slot 4 x 10", -3, 16)
v3.call(30.0, WT + 1.0, RIM_TOP, "tongue, stands inside the top", 5, 9)
v3.call(OX - XW + 1.0, OY, ZSH, "latch arm", -9, 6)
v3.call(OX + XW - 1.0, OY, ZSH, "latch arm", 8, -6)
v3.call(FINGERS[2][0] + 6, FINGERS[2][1], -BT - 1, "spring finger", 6, 9)
v4 = View("left", "4. Left side, closed", "%.1f mm high. Power end at the left." % (ZT - ZB))
v4.outline(closed)
v4.call(OX - XW - WALL - PROUD, OY, 4.0, "paddle, 1 mm proud", 9, -15)
v4.call(OX - EX, 50.0, ZS + 0.4, "groove at the seam", 5, 9)
v5 = View("power", "5. Power end, closed", "24 VAC, PGM and USB notches, left to right.")
v5.outline(closed)
v6 = View("sensor", "6. Sensor end, closed", "SUP, RET and 1-WIRE notches, left to right.")
v6.outline(closed)
va = View("left", "A. Section along the LED column, x 3.2", "Twice size. A loose light pipe over each LED, trapped between the lip and the board."
          if LEDS == "pipe" else ("Twice size. The well's floor is a %.1f mm skin, %.1f mm above the LEDs, with a wall between each pair." if LEDS == "skin"
                               else "Twice size. The well's floor is %.1f mm thick, %.1f mm above the LEDs, with a hole over each and a wall between each pair.") % (SKIN, AIR))
section(va, -X(LED_X))
if LEDS == "pipe":
    va.call(LED_X, LED[1][0], ZT - SEAT - 6.0, "light pipe, 12.7 mm", 36, 6)
    va.call(LED_X, LED[4][0], ZT - SEAT - LIP / 2, "0.8 mm lip, 1.5 mm window", 22, -9)
    va.call(LED_X + 0.0, LED[5][0] + 1.1, 5.0, "wide shaft", 14, 10)
    va.call(LED_X, LED[2][0], 1.1, "0.4 mm of play over the LED", 12, 16)
else:
    va.call(LED_X, LED[3][0], 8.0, "well, open to the face", 30, -6)
    va.call(LED_X, LED[4][0], ZF + SKIN / 2, ("%.1f mm skin" if LEDS == "skin" else "%.1f mm floor, 1.6 mm hole") % SKIN, 22, 14)
    va.call(LED_X, LED[2][0] + 2.0, 0.8, "wall between LEDs", 12, 16)
va.call(LED_X, LED[1][0], 0.5, "LED", -12, 16)
vb = View("sensor", "B. Section across at y 34, through LED Y2 and both latch ears", "Twice size.")
section(vb, -Y(34.0))
vb.call(LED_X, 34.0, ZT - SEAT - 0.3, "lip and window", -6, 5) if LEDS == "pipe" else vb.call(LED_X, 34.0, ZF + SKIN, "well floor", -8, -6)
vb.call(15.0, 34.0, ZT - 0.2, "label pocket", 3, 9)
vb.call(35.0, 34.0, 3.0, "Pico W", 4, -8)
vb.call(53.0, 34.0, 8.0, "U1", 5, -5)
vb.call(OX + XW + 0.5, 34.0, ZSH + 0.5, "ear over its shoulder", 8, -6)
vb.call(OX + XW - ARM_GAP - ARM_T / 2, 34.0, 1.0, "latch arm, part of the base", 8, 6)
vb.call(44.0, 34.0, ZS - 1.0, "screw slot", -6, 8)
vb.call(20.0, 34.0, ZS - 1.0, "base plate", -4, 8)
vc = View("sensor", "C. Section at mid length, the left paddle", "Four times size.")
section(vc, -Y(OY), box(OX - XW - WALL - PROUD - 1, OX - XW + 9, 0, BL, ZB - 1, ZT + 1))
vc.call(OX - XW - WALL - PROUD + 0.3, OY, 8.0, "paddle: press", -6, -6)
vc.call(OX - XW + ARM_GAP + ARM_T / 2, OY, -1.0, "arm bends here", 9, 9)
vc.call(OX - XW - 1.0, OY, ZS + 0.4, "groove at the seam", -6, 10)
vd = View("left", "D. Section along the right wall's hooks, 0.8 mm outside the board", "Twice size. The hooks hang from the face, clear of the wall.")
section(vd, X(BX1 + 0.8))
vd.call(BX1 + 0.8, OY - 14.0, 5.0, "board hook", -4, -14)
vd.call(BX1 + 0.8, OY - 18.5, -1.0, "rib", -6, 12)

sheet, y = [], 14.0
for row in (((v1, 2), (vc, 4)), ((v2, 1), (v3, 1), (v4, 1)), ((v5, 1), (v6, 1)), ((va, 2), (vb, 2)), ((vd, 2),)):
    x, hmax = 48.0, 0
    for v, k in row:
        g, w, h = v.svg(x, y + 8, k)
        sheet.append(g); x += w + 44; hmax = max(hmax, h)
    y += hmax + 34
    width = max(x, locals().get("width", 0))
svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="100%%" height="100%%" viewBox="0 0 %.0f %.0f" '
       'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%%" height="100%%" fill="#fff"/>\n'
       '<text x="48" y="9" font-size="4.6" font-weight="bold">AirMaster carrier Rev D: case, base and top%s</text>\n%s\n</svg>\n'
       % (width, y, {"pipe": "", "skin": ", with the LEDs under a skin", "well": ", with a hole over each LED in a well"}[LEDS], "\n".join(sheet)))
open(os.path.join(DOCS, "air-handler-pico-revd-case%s.svg" % SUFFIX), "w").write(svg)
print("wrote docs/airmaster/rev-d/air-handler-pico-revd-case%s.svg" % SUFFIX)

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
    wrl("tray.wrl", [(base, "tray")])
    lit = [(Part.makeCylinder(SPOT, 0.05, V(X(LED_X), Y(y), ZT - SEAT if LEDS == "pipe" else ZF + SKIN)), col) for y, name, col in LED]
    wrl("cap.wrl", [(top, "cap")] + lit)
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
