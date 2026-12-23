"""Sprite's right front leg. mm, X=forward, Y=left (towards the dog), Z=up, ground z=0.
Low mount under the chest edge, short swinging link, load-limiting elbow, foot canted under the body.
Dimensions are assumptions for an average beagle until Sprite is measured."""
import json, math, os, sys
from pathlib import Path
import cadquery as cq
from cadquery import Solid, Vector, Workplane as WP

ROOT = Path(__file__).resolve().parent.parent
VERSION = os.environ.get("DESIGN") or sorted((ROOT/"designs").glob("v*.json"))[-1].stem
P = json.loads((ROOT/f"designs/{VERSION}.json").read_text())
S, E, A, L, F = P["S"], P["E"], P["anchor"], P["link_pin"], P["front"]; TIP = (E[0]-P["lever"], E[1]); C = P["cant"]

def cyl(c, r, y0, y1): return WP(obj=Solid.makeCylinder(r, y1-y0, Vector(c[0], y0, c[1]), Vector(0, 1, 0)))
def box(x0, x1, y0, y1, z0, z1): return WP(obj=Solid.makeBox(x1-x0, y1-y0, z1-z0, Vector(x0, y0, z0)))
def poly(pts, y0, y1): return WP("XZ", origin=(0, y1, 0)).polyline(pts).close().extrude(y1-y0)
def polyx(pts, x0, x1): return WP("YZ", origin=(x0, 0, 0)).polyline(pts).close().extrude(x1-x0)
def rot(w, c, deg): return w.rotate((c[0], 0, c[1]), (c[0], 1, c[1]), deg)

def hull(circles, y0, y1):
    pts = sorted({(round(x+r*math.cos(t*math.pi/36), 4), round(z+r*math.sin(t*math.pi/36), 4)) for (x, z), r in circles for t in range(72)})
    def half(ps):
        h = []
        for q in ps:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(q[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(q[0]-h[-2][0]) <= 1e-9: h.pop()
            h.append(q)
        return h[:-1]
    return poly(half(pts)+half(pts[::-1]), y0, y1)

def torso(grow=0.0):
    """Placeholder chest with vest: ellipsoid. Replace with the 3D scan."""
    (x, y, z), (a, b, c) = P["body"]["c"], P["body"]["r"]
    m = cq.Matrix([[(a+grow)/100, 0, 0, x], [0, (b+grow)/100, 0, y], [0, 0, (c+grow)/100, z]])
    return WP(obj=Solid.makeSphere(100, Vector(0, 0, 0), Vector(0, 0, 1), -90, 90, 360).transformGeometry(m))

def mount():
    """Tongue (carries the leg) + cradle that wraps the lower chest from the side to the breastbone."""
    b = P["body"]; x0, x1 = b["x"]; x, z = S; cy, cz = b["c"][1:]
    skin = torso(); cradle = torso(4).intersect(box(x0, x1, -40, cy, 150, z+48)).cut(skin); thick = torso(9)
    ribs = None
    for rx in (-34, 22):
        r = thick.intersect(box(rx, rx+7, 24, cy-12, 150, z-18)).cut(skin); ribs = r if ribs is None else ribs.union(r)
    tongue = cyl(S, 24, -9.5, 9.5).union(box(-24, 24, -9.5, 9.5, z, z+44))
    tongue = tongue.union(poly([(-34, z+22), (24, z+22), (24, z+44), (-34, z+44)], -9.5, 40))      # shoulder that joins the cradle
    arm = hull([((20, z+22), 12), (F, 6)], -9.5, 9.5)
    arm = arm.cut(box(F[0]-9, F[0]+9, -5.5, 5.5, F[1]-9, F[1]+7))                                 # fork for the swing bands
    m = tongue.union(arm).cut(skin).union(cradle).union(ribs)
    m = m.cut(cyl(S, 4.6, -20, 12))
    for a, c in ((-9.5, -4.5), (4.5, 9.5)): m = m.cut(cyl(S, 8.05, a, c))
    lo, hi = P["stop"]
    for i in range(73):
        t = math.radians(lo+(hi-lo)*i/72); m = m.cut(cyl((-16*math.sin(t), z-16*math.cos(t)), 4.2, -12, 12))
    m = m.cut(cyl(F, 2.1, -20, 20))
    up, fo = upper(), forearm()                                       # clearance for the leg swung fully back
    tip = cyl(TIP, 3.2, -22, 22)
    for d in (hi-14, hi-7, hi, hi+1):
        m = m.cut(rot(up, S, d))
        for q in (60, 72, 85): m = m.cut(rot(rot(fo.union(tip), E, -q), S, d))
    m = WP(obj=max(m.solids().vals(), key=lambda q: q.Volume()))
    for hx in (-60, -48):                                                                       # vest rivets / straps
        for ang in (195, 230, 262):
            q = math.radians(ang); m = m.cut(WP(obj=Solid.makeCylinder(2.1, 110, Vector(hx, cy, cz), Vector(0, math.cos(q), math.sin(q)))))
    return m

def upper():
    """Fork: two plates outside the tongue and the forearm head, joined by one web."""
    u = None; ex, ez = E
    for a, b in ((-16.5, -10), (10, 16.5)):
        q = hull([(S, 13), (A, 7), (E, 14), (L, 6)], a, b).union(hull([(S, 13), ((0, S[1]-16), 9)], a, b)); u = q if u is None else u.union(q)
    u = u.union(poly([(ex+a, ez+b) for a, b in ((-18, 17), (3.5, 17), (11.5, 23), (15.5, 27), (3.5, 26.5), (-18, 31))], -10, 10))
    u = u.union(poly([(TIP[0]-6, ez+9), (ex-15, ez+9), (ex-12.5, ez+18), (ex-12.5, ez+31), (TIP[0]-1, ez+27)], -9.5, 9.5))     # extension stop, 1.5 mm TPU pad below
    u = u.cut(cyl(S, 24.6, -9.9, 9.9)).cut(cyl(E, 16.2, -9.9, 9.9))
    u = u.cut(cyl(S, 4.1, -20, 20)).cut(cyl(E, 4.1, -20, 20)).cut(cyl(A, 2.6, -20, 20)).cut(cyl(L, 2.1, -20, 20))
    room = poly([(E[0]-14.6, E[1]), (E[0]+14.6, E[1]), (14, 74), (-14, 74)], -9.8, 9.8)      # clearance for the folded forearm
    for d in (70, 76, 82, 88): u = u.cut(rot(room, E, -d))
    inner = forearm()
    for d in (72, 79, 86): u = u.cut(rot(inner, E, -d))
    return u.cut(cyl((0, S[1]-16), 4.1, -20, 20))

def forearm():
    ex, ez = E; zb = 42+P["spacer"]
    f = cyl(E, 15.5, -9.5, 9.5).union(cyl(TIP, 6.5, -9.5, 9.5)).union(box(TIP[0], ex, -9.5, 9.5, ez-7, ez+7))
    f = f.union(poly([(TIP[0]-4, ez-5.5), (ex, ez-5.5), (ex-6, ez-42)], -9.5, 9.5))
    xz = poly([(ex-14, ez), (ex+14, ez), (13, 74), (-13, 74)], -70, 70)
    yz = polyx([(-9.5, ez), (9.5, ez), (9.5, ez-32), (C+9.5, 92), (C+9.5, 74), (C-9.5, 74), (C-9.5, 88), (-9.5, ez-40)], -70, 70)
    f = f.union(xz.intersect(yz))
    f = f.union(box(-11, 11, C-8, C+8, zb, 76))
    f = f.cut(poly([(ex, ez-29), (ex+7, ez-29), (3, 92), (-4, 92)], -70, 70))
    f = f.cut(cyl(E, 4.6, -20, 20))
    for a, b in ((-9.5, -4.5), (4.5, 9.5)): f = f.cut(cyl(E, 8.05, a, b))
    slot = box(-2.6, 2.6, C-20, C+20, 53, 65).union(cyl((0, 53), 2.6, C-20, C+20)).union(cyl((0, 65), 2.6, C-20, C+20))
    return f.cut(cyl(TIP, 2.6, -20, 20)).cut(slot)

def foot():
    f = poly([tuple(q) for q in P['sole']], C-17, C+17).edges("|Y").fillet(1.5).cut(box(-11.2, 11.2, C-8.2, C+8.2, 42, 80)).cut(cyl((0, 59), 2.6, 0, 90))
    for c, r in (((-15, 20), 8), ((4, 19), 9), ((23, 19), 8), ((-6, 34), 4), ((16, 35), 5)): f = f.cut(cyl(c, r, 0, 90))
    return f
def spacer(): return box(-10.8, 10.8, C-7.8, C+7.8, 42, 42+P["spacer"])

def hardware():
    h = dict(shoulder_axle=cyl(S, 4, -19, 18), stop_pin=cyl((0, S[1]-16), 4, -17, 17), elbow_axle=cyl(E, 4, -20, 20),
             front_pin=cyl(F, 2, -9.5, 9.5), link_pin=cyl(L, 2, -16.5, 16.5), lever_pin=cyl(TIP, 2.5, -21.5, 21.5),
             anchor_out=cyl(A, 2.5, -21.5, -10.2), anchor_in=cyl(A, 2.5, 10.2, 21.5), foot_bolt=cyl((0, 59), 2.5, C-19, C+19))
    return h
UP, LOW = ("anchor_out", "anchor_in", "link_pin", "elbow_axle", "stop_pin"), ("lever_pin", "foot_bolt")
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
    rep["skin_overlap"] = vol(parts["mount"], torso(-.3)); low = parts["forearm"].union(parts["foot"]); rep["elbow"] = {}; rep["shoulder"] = {}; rep["combined"] = {}
    pins = hw["anchor_out"].union(hw["anchor_in"]).union(hw["link_pin"])
    for d in (0, 20, 40, 60, 75, 85):
        r = rot(low, E, -d); rep["elbow"][d] = [vol(r, parts["upper"]), vol(rot(hw["lever_pin"], E, -d), parts["upper"]), vol(r, hw["link_pin"])]
    for d in [P['stop'][0], -13, 0, 23, 46, P['stop'][1]]:
        u = rot(parts["upper"], S, d); rep["shoulder"][d] = [vol(u, parts["mount"]), vol(rot(hw["stop_pin"], S, d), parts["mount"]), vol(rot(pins, S, d), parts["mount"])]
    lo, hi = P['stop']
    for th, fl in ((lo, 0), (lo, 25), (lo, 60), (-13, 45), (0, 60), (0, 75), (20, 80), (46, 60), (hi, 60), (hi, 85)):
        rep["combined"][f"{th}/{fl}"] = [vol(rot(rot(low.union(hw["lever_pin"]), E, -fl), S, th), parts["mount"])]
    rep["fit"] = dict(forearm_foot=vol(parts["forearm"], parts["foot"]), forearm_spacer=vol(parts["forearm"], parts["spacer"]))
    rep["positive_control_overextend_8deg"] = vol(rot(low, E, 8), parts["upper"])
    clash = max(max(x) for k in ("elbow", "shoulder", "combined") for x in rep[k].values()); fit = max(rep["fit"].values())
    if clash > 1: bad.append(f"clash {clash}")
    if fit > 1: bad.append(f"fit {fit}")
    past = vol(rot(hw["stop_pin"], S, P['stop'][1]+4), parts["mount"]); rep["positive_control_shoulder_past_stop"] = past
    if past <= 0: bad.append("shoulder stop missing")
    if rep["positive_control_overextend_8deg"] <= 0: bad.append("extension stop missing / collision test blind")
    rep["total_solid_g"] = sum(x["solid_g"] for x in rep["parts"].values()); rep["total_est_print_g"] = sum(x["est_print_g"] for x in rep["parts"].values())
    (ROOT/"out/geometry_report.json").write_text(json.dumps(rep, indent=1))
    for k, v in rep["parts"].items(): print(k, v)
    print({k: rep[k] for k in rep if k not in ("parts", "params")}); print("FAIL" if bad else "OK", bad); sys.exit(bool(bad))
