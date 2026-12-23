"""Sprite's right front leg, v0.1. mm, X=forward, Y=left (towards the dog), Z=up, ground z=0.
All dimensions are assumptions for an average beagle until Sprite is measured."""
import json, math, sys
from pathlib import Path
import cadquery as cq
from cadquery import Solid, Vector, Workplane as WP

ROOT = Path(__file__).resolve().parent.parent
P = dict(S=(0.0, 268.0), E=(8.0, 200.0), lever=22.0, anchor=(4.0, 236.0),
         ankle_z=42.0, mass_dog=14.0, design_N=400.0, swing=20.0)
S, E, A = P["S"], P["E"], P["anchor"]

def cyl(c, r, y0, y1): return WP(obj=Solid.makeCylinder(r, y1-y0, Vector(c[0], y0, c[1]), Vector(0, 1, 0)))
def box(x0, x1, y0, y1, z0, z1): return WP(obj=Solid.makeBox(x1-x0, y1-y0, z1-z0, Vector(x0, y0, z0)))
def poly(pts, y0, y1): return WP("XZ", origin=(0, y1, 0)).polyline(pts).close().extrude(y1-y0)
def rot(w, c, deg): return w.rotate((c[0], 0, c[1]), (c[0], 1, c[1]), deg)

def mount():
    sx, sz = S
    m = cyl(S, 24, 9, 15).union(box(-24, 24, 9, 15, sz, sz+34))          # inner cheek
    m = m.union(cyl(S, 24, -15, -9)).union(box(-24, 24, -15, -9, sz, sz+34))  # outer cheek
    m = m.union(box(-24, 24, -15, 15, sz+24, sz+34))                    # bridge
    m = m.union(box(-24, 24, 15, 29, sz-6, sz+62)).union(box(-24, 24, 9, 29, sz+30, sz+62))  # stand-off
    m = m.union(box(-40, 40, 23, 29, sz-6, sz+62))                      # flange to vest
    m = m.cut(cyl(S, 4.1, -20, 40)).cut(cyl(S, 7.5, 20, 40))            # axle + nut access
    m = m.cut(cyl((0, sz+15), 3.1, -20, 30)).cut(cyl((0, sz-15), 4.1, -20, 16))  # stop pin, lock pin
    for x in (-32, 32):
        for z in (sz+4, sz+52): m = m.cut(cyl((x, z), 2.7, 20, 40))
    return m

def upper():
    sx, sz = S; ex, ez = E
    u = cyl(S, 22, -8.5, 8.5).union(poly([(-16, sz-8), (16, sz-8), (20, sz-30), (-16, sz-30)], -8.5, 8.5))
    u = u.union(poly([(-16, 241), (22, 241), (25, 219), (-16, 219)], -17, 17))
    for a, b in ((-17, -10), (10, 17)):
        u = u.union(cyl(E, 17, a, b)).union(poly([(-9, 222), (25, 222), (25, 200), (-9, 200)], a, b))
    u = u.union(box(-21, -10, -17, 17, 209, 230))                       # extension stop (1.5 mm TPU pad below)
    u = u.cut(cyl(S, 4.6, -20, 20))
    for a, b in ((-8.5, -3.5), (3.5, 8.5)): u = u.cut(cyl(S, 8.05, a, b))  # 688 bearings
    w = P["swing"]
    for i in range(41): 
        t = math.radians(-w + 2*w*i/40); u = u.cut(cyl((15*math.sin(t), sz+15*math.cos(t)), 3.2, -20, 20))
    u = u.cut(cyl((0, sz-15), 4.1, -20, 20))
    return u.cut(cyl(E, 4.1, -20, 20)).cut(cyl(A, 2.6, -20, 20))

def forearm():
    ex, ez = E; tip = (ex-P["lever"], ez); z0 = P["ankle_z"]
    f = cyl(E, 16, -9.5, 9.5).union(cyl(tip, 7, -9.5, 9.5)).union(box(tip[0], ex, -9.5, 9.5, ez-7, ez+7))
    f = f.union(poly([(-7, ez), (21, ez), (14, 74), (-14, 74)], -9.5, 9.5))
    f = f.union(poly([(tip[0]-3, ez-6), (ex, ez-6), (-6, ez-50)], -9.5, 9.5))
    f = f.union(box(-11, 11, -8, 8, z0, 76))
    f = f.cut(poly([(3, 172), (9, 172), (3, 95), (-3, 95)], -10, 10))   # lightening on the neutral axis
    f = f.cut(cyl(E, 4.6, -20, 20))
    for a, b in ((-9.5, -4.5), (4.5, 9.5)): f = f.cut(cyl(E, 8.05, a, b))
    return f.cut(cyl(tip, 2.6, -20, 20)).cut(cyl((0, 57), 2.6, -20, 20))

def foot():
    prof = [(-19, 72), (17, 72), (24, 45), (36, 28), (38, 14), (30, 5), (16, 1), (0, 0), (-14, 2), (-25, 8), (-28, 18), (-24, 40)]
    f = poly(prof, -18, 18).edges("|Y").fillet(1.5)
    f = f.cut(box(-11.2, 11.2, -8.2, 8.2, 42, 80)).cut(cyl((0, 57), 2.6, -30, 30))
    for c, r in (((-13, 20), 7), ((4, 20), 7), ((21, 20), 7)): f = f.cut(cyl(c, r, -30, 30))
    return f

def hardware():
    h = {}
    tip = (E[0]-P["lever"], E[1])
    h["shoulder_axle"] = cyl(S, 4, -20, 20); h["elbow_axle"] = cyl(E, 4, -21, 21)
    h["stop_pin"] = cyl((0, S[1]+15), 3, -16, 14); h["lock_pin"] = cyl((0, S[1]-15), 4, -20, 14)
    h["anchor_pin"] = cyl(A, 2.5, -25, 25); h["lever_pin"] = cyl(tip, 2.5, -25, 25)
    h["foot_bolt"] = cyl((0, 57), 2.5, -20, 20)
    return h

DENS = {"mount": 1.27e-3, "upper": 1.27e-3, "forearm": 1.27e-3, "foot": 1.21e-3}
if __name__ == "__main__":
    parts = dict(mount=mount(), upper=upper(), forearm=forearm(), foot=foot())
    rep = {"params": P, "parts": {}}; ok = True
    for n, w in parts.items():
        s = w.val() if w.solids().size() == 1 else None
        bb = w.combine().val().BoundingBox(); v = sum(x.Volume() for x in w.solids().vals())
        rep["parts"][n] = dict(solids=w.solids().size(), valid=all(x.isValid() for x in w.solids().vals()),
            size=[round(bb.xlen), round(bb.ylen), round(bb.zlen)], solid_g=round(v*DENS[n]))
        ok &= rep["parts"][n]["solids"] == 1 and rep["parts"][n]["valid"]
        cq.exporters.export(w, str(ROOT/f"out/stl/{n}.stl"), tolerance=0.05, angularTolerance=0.15)
        cq.exporters.export(w, str(ROOT/f"out/step/{n}.step"))
    for n, w in hardware().items(): cq.exporters.export(w, str(ROOT/f"out/stl/hw_{n}.stl"), tolerance=0.05)
    vol = lambda a, b: round(sum(x.Volume() for x in a.intersect(b).solids().vals()), 1)
    hw = hardware(); lower = parts["forearm"].union(parts["foot"])
    rep["elbow_overlap_mm3"] = {}
    for d in (0, 15, 30, 45, 60, 75, 90, 100, 110):
        r = rot(lower, E, -d); pin = rot(hw["lever_pin"], E, -d)
        rep["elbow_overlap_mm3"][d] = [vol(r, parts["upper"]), vol(r, parts["mount"]), vol(pin, parts["upper"])]
    rep["shoulder_overlap_mm3"] = {d: vol(rot(parts["upper"], S, d), parts["mount"]) for d in (-20, -10, 0, 10, 20)}
    rep["fit_overlap_mm3"] = {"forearm/foot": vol(parts["forearm"], parts["foot"])}
    print(json.dumps(rep, indent=1)); (ROOT/"out/geometry_report.json").write_text(json.dumps(rep, indent=1))
    sys.exit(0 if ok else 1)
