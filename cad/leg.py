"""Sprite's right front leg, v0.2. mm, X=forward, Y=left (towards the dog), Z=up, ground z=0.
Pivot at scapula height, load-limiting elbow, foot canted under the body.
Dimensions are assumptions for an average beagle until Sprite is measured."""
import json, math, sys
from pathlib import Path
import cadquery as cq
from cadquery import Solid, Vector, Workplane as WP

ROOT = Path(__file__).resolve().parent.parent
P = dict(S=(0.0, 320.0), E=(-13.0, 195.0), lever=22.0, anchor=(-7.0, 255.0), swing=26.0,
         tail=36.0, rear=(-48.0, 352.0), cant=30.0, spacer=6.0, design_N=400.0)
S, E, A = P["S"], P["E"], P["anchor"]; TIP = (E[0]-P["lever"], E[1]); C = P["cant"]

def cyl(c, r, y0, y1): return WP(obj=Solid.makeCylinder(r, y1-y0, Vector(c[0], y0, c[1]), Vector(0, 1, 0)))
def box(x0, x1, y0, y1, z0, z1): return WP(obj=Solid.makeBox(x1-x0, y1-y0, z1-z0, Vector(x0, y0, z0)))
def poly(pts, y0, y1): return WP("XZ", origin=(0, y1, 0)).polyline(pts).close().extrude(y1-y0)
def polyx(pts, x0, x1): return WP("YZ", origin=(x0, 0, 0)).polyline(pts).close().extrude(x1-x0)
def rot(w, c, deg): return w.rotate((c[0], 0, c[1]), (c[0], 1, c[1]), deg)

def mount():
    x, z = S; rx, rz = P["rear"]
    side = [(-22, z-8), (22, z-8), (24, z+20), (24, z+58), (rx-7, z+58), (rx-7, rz-9)]
    m = None
    for a, b in ((-15, -9), (9, 15)):
        c = cyl(S, 24, a, b).union(poly(side, a, b)); m = c if m is None else m.union(c)
    m = m.union(box(rx-7, 24, -15, 39, z+48, z+58))                    # bridge over the link tail
    m = m.union(box(rx-7, 24, 9, 39, z+28, z+58)).union(box(-24, 24, 9, 39, z-4, z+40))
    m = m.cut(box(-14, 14, 19, 33, z+14, z+44)).cut(box(-46, -20, 19, 33, z+34, z+52))  # hollow stand-off
    m = m.union(box(-62, 38, 39, 44, z-8, z+62))                        # flange; follows the scan later
    m = m.cut(cyl(S, 4.1, -20, 60)).cut(cyl(S, 7.5, 21, 60))
    m = m.cut(cyl((0, z+15), 4.1, -20, 16)).cut(cyl((0, z-15), 4.1, -20, 16)).cut(cyl(P["rear"], 2.6, -20, 16))
    for a in (-55, 31):
        for b in (z, z+54): m = m.cut(cyl((a, b), 2.7, 38, 60))
    return m

def upper():
    x, z = S; ex, ez = E
    u = cyl(S, 22, -8.5, 8.5).union(poly([(-15, z-10), (15, z-10), (6, 262), (-24, 262)], -8.5, 8.5))
    u = u.union(cyl((0, z+P["tail"]), 5.5, -3, 3)).union(box(-5.5, 5.5, -3, 3, z+10, z+P["tail"]))
    u = u.union(poly([(-26, 266), (8, 266), (5, 215), (-29, 215)], -16.5, 16.5))
    for a, b in ((-16.5, -10), (10, 16.5)):
        u = u.union(cyl(E, 16, a, b)).union(poly([(-27, 218), (4, 218), (3, 195), (-29, 195)], a, b))
    u = u.cut(poly([(-31, 208), (-22, 208), (-22, 180), (-31, 180)], -20, 20))
    u = u.union(poly([(-42, 204), (-31, 204), (-26, 228), (-31, 228)], -9.5, 9.5)).union(box(-33, -26.5, -9.5, 9.5, 204, 228))
    u = u.cut(poly([(-6, 292), (4, 292), (-1, 274), (-11, 274)], -20, 20))
    u = u.cut(cyl(S, 4.6, -20, 20))
    for a, b in ((-8.5, -3.5), (3.5, 8.5)): u = u.cut(cyl(S, 8.05, a, b))
    w = P["swing"]
    for i in range(53):
        t = math.radians(-w+2*w*i/52); u = u.cut(cyl((15*math.sin(t), z+15*math.cos(t)), 4.2, -20, 20))
    u = u.cut(cyl((0, z-15), 4.1, -20, 20)).cut(cyl((0, z+P["tail"]), 2.1, -20, 20))
    return u.cut(cyl(E, 4.1, -20, 20)).cut(cyl(A, 2.6, -20, 20))

def forearm():
    ex, ez = E; zb = 42+P["spacer"]
    f = cyl(E, 15.5, -9.5, 9.5).union(cyl(TIP, 7, -9.5, 9.5)).union(box(TIP[0], ex, -9.5, 9.5, ez-7, ez+7))
    f = f.union(poly([(TIP[0]-4, ez-5.5), (ex, ez-5.5), (-20, ez-42)], -9.5, 9.5))
    xz = poly([(-27, ez), (1, ez), (13, 74), (-13, 74)], -60, 60)
    yz = polyx([(-9.5, ez), (9.5, ez), (9.5, ez-20), (C+9.5, 92), (C+9.5, 74), (C-9.5, 74), (C-9.5, 88), (-9.5, ez-28)], -60, 60)
    f = f.union(xz.intersect(yz))
    f = f.union(box(-11, 11, C-8, C+8, zb, 76))
    f = f.cut(poly([(-14, 166), (-7, 166), (3, 92), (-4, 92)], -60, 60))
    f = f.cut(cyl(E, 4.6, -20, 20))
    for a, b in ((-9.5, -4.5), (4.5, 9.5)): f = f.cut(cyl(E, 8.05, a, b))
    slot = box(-2.6, 2.6, C-20, C+20, 53, 65).union(cyl((0, 53), 2.6, C-20, C+20)).union(cyl((0, 65), 2.6, C-20, C+20))
    return f.cut(cyl(TIP, 2.6, -20, 20)).cut(slot)

def foot():
    prof = [(-19, 66), (17, 66), (24, 45), (36, 28), (38, 14), (30, 5), (16, 1), (0, 0), (-14, 2), (-25, 8), (-28, 18), (-24, 40)]
    f = poly(prof, C-17, C+17).edges("|Y").fillet(1.5).cut(box(-11.2, 11.2, C-8.2, C+8.2, 42, 80)).cut(cyl((0, 59), 2.6, 0, 90))
    for c, r in (((-15, 20), 8), ((4, 19), 9), ((23, 19), 8), ((-6, 34), 4), ((16, 35), 5)): f = f.cut(cyl(c, r, 0, 90))
    return f
def spacer(): return box(-10.8, 10.8, C-7.8, C+7.8, 42, 42+P["spacer"])

def hardware():
    h = dict(shoulder_axle=cyl(S, 4, -20, 21), stop_pin=cyl((0, S[1]+15), 4, -16, 15), rear_pin=cyl(P["rear"], 2.5, -17, 15),
             elbow_axle=cyl(E, 4, -20, 20), anchor_pin=cyl(A, 2.5, -24, 24), tail_pin=cyl((0, S[1]+P["tail"]), 2, -8.5, 8.5),
             lever_pin=cyl(TIP, 2.5, -24, 24), foot_bolt=cyl((0, 59), 2.5, C-19, C+19))
    return h
UP, LOW = ("anchor_pin", "tail_pin", "elbow_axle"), ("lever_pin", "foot_bolt")
FILL = dict(mount=.55, upper=.6, forearm=.65, foot=.5, spacer=1.0)   # guess of real/solid weight; replace by slicer value
DENS = dict(foot=1.21e-3)
if __name__ == "__main__":
    parts = dict(mount=mount(), upper=upper(), forearm=forearm(), foot=foot(), spacer=spacer())
    for d in ("stl", "step"): 
        (ROOT/"out"/d).mkdir(parents=True, exist_ok=True); [q.unlink() for q in (ROOT/"out"/d).iterdir()]
    rep = {"params": P, "parts": {}}; bad = []
    for n, w in parts.items():
        so = w.solids().vals(); v = sum(x.Volume() for x in so); bb = w.combine().val().BoundingBox()
        g = v*DENS.get(n, 1.27e-3)
        rep["parts"][n] = dict(solids=len(so), valid=all(x.isValid() for x in so), size=[round(bb.xlen), round(bb.ylen), round(bb.zlen)], solid_g=round(g), est_print_g=round(g*FILL[n]))
        if len(so) != 1 or not rep["parts"][n]["valid"]: bad.append(n)
        cq.exporters.export(w, str(ROOT/f"out/stl/{n}.stl"), tolerance=.05, angularTolerance=.15); cq.exporters.export(w, str(ROOT/f"out/step/{n}.step"))
    hw = hardware()
    for n, w in hw.items(): cq.exporters.export(w, str(ROOT/f"out/stl/hw_{n}.stl"), tolerance=.05)
    vol = lambda a, b: round(sum(x.Volume() for x in a.intersect(b).solids().vals()), 1)
    low = parts["forearm"].union(parts["foot"]); rep["elbow"] = {}; rep["shoulder"] = {}
    for d in (0, 20, 40, 60, 80, 90, 100):
        r = rot(low, E, -d); rep["elbow"][d] = [vol(r, parts["upper"]), vol(r, parts["mount"]), vol(rot(hw["lever_pin"], E, -d), parts["upper"])]
    for d in (-26, -13, 0, 13, 26):
        u = rot(parts["upper"], S, d); rep["shoulder"][d] = [vol(u, parts["mount"]), vol(u, hw["stop_pin"]), vol(rot(hw["tail_pin"], S, d), parts["mount"])]
    rep["fit"] = dict(forearm_foot=vol(parts["forearm"], parts["foot"]), forearm_spacer=vol(parts["forearm"], parts["spacer"]))
    rep["positive_control_overextend_8deg"] = vol(rot(low, E, 8), parts["upper"])
    clash = max(max(x) for k in ("elbow", "shoulder") for x in rep[k].values()); fit = max(rep["fit"].values())
    if clash > 1: bad.append(f"clash {clash}")
    if fit > 1: bad.append(f"fit {fit}")
    if rep["positive_control_overextend_8deg"] <= 0: bad.append("extension stop missing / collision test blind")
    rep["total_solid_g"] = sum(x["solid_g"] for x in rep["parts"].values()); rep["total_est_print_g"] = sum(x["est_print_g"] for x in rep["parts"].values())
    (ROOT/"out/geometry_report.json").write_text(json.dumps(rep, indent=1))
    for k, v in rep["parts"].items(): print(k, v)
    print({k: rep[k] for k in rep if k not in ("parts", "params")}); print("FAIL" if bad else "OK", bad); sys.exit(bool(bad))
