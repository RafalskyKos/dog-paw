"""Sprite's right front leg. mm, X=forward, Y=left (towards the dog), Z=up, ground z=0.
Low mount under the chest edge, short swinging link, load-limiting elbow, foot canted under the body.
Dimensions are assumptions for an average beagle until Sprite is measured."""
import json, math, os, sys
from pathlib import Path
import cadquery as cq
from cadquery import Solid, Vector, Workplane as WP

ROOT = Path(__file__).resolve().parent.parent
VERSION = os.environ.get("DESIGN") or sorted((ROOT/"designs").glob("v*.json"), key=lambda p: [int(n) for n in p.stem[1:].split('.')])[-1].stem
P = json.loads((ROOT/f"designs/{VERSION}.json").read_text())
OUTD = ROOT/"out/parts"/VERSION      # every version keeps its own parts, so tests of different versions never mix
S, E, A, L, F = P["S"], P["E"], P["anchor"], P["link_pin"], P["front"]; TIP = (E[0]-P["lever"], E[1]); C = P["cant"]; TOP = P.get("top", 44.0); FW = P.get("foot_w", 34.0)/2; OUT = P.get('outer_links', False); X = P.get("foot_x", 0.0)      # X: foot ahead of the shoulder axle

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

B = P.get("biceps")                                                           # elbow band held by a fixed crank on the shoulder axle, not by the swinging fork
def key(r, f, y0, y1): return cyl(S, r, y0, y1).intersect(box(S[0]-20, S[0]+20, y0, y1, S[1]-f, S[1]+f))      # round bar with two flats
def crank(y0=22.0, y1=26.0, g=0.): return hull([(S, 10+g), (B, 5+g)], y0, y1)
def cranks():
    """aluminium plate 4 mm, two alike; the band runs between plate and fork, so the pin near the chest stays short"""
    c = crank().cut(key(5.03, 3.03, 0, 30)).cut(cyl(B, 2.5, 0, 30)); return dict(crank_in=c, crank_out=c.translate((0, -48, 0)), band_pin_in=cyl(B, 2.5, 17.2, 26), band_pin_out=cyl(B, 2.5, -26, -17.2))

def torso(grow=0.0):
    """Placeholder chest with vest: ellipsoid. Replace with the 3D scan."""
    (x, y, z), (a, b, c) = P["body"]["c"], P["body"]["r"]
    m = cq.Matrix([[(a+grow)/100, 0, 0, x], [0, (b+grow)/100, 0, y], [0, 0, (c+grow)/100, z]])
    return WP(obj=Solid.makeSphere(100, Vector(0, 0, 0), Vector(0, 0, 1), -90, 90, 360).transformGeometry(m))

def mount():
    """Tongue (carries the leg) + cradle that wraps the lower chest from the side to the breastbone."""
    b = P["body"]; x0, x1 = b["x"]; x, z = S; cy, cz = b["c"][1:]
    skin = torso(); cradle = torso(4).intersect(box(x0, x1, -40, cy, 150, z+TOP+4)).cut(skin); thick = torso(9)
    ribs = None
    for rx in (-34, 22):
        r = thick.intersect(box(rx, rx+7, 24, cy-12, 150, z-18)).cut(skin); ribs = r if ribs is None else ribs.union(r)
    tongue = cyl(S, 24, -9.5, 9.5).union(box(-24, 24, -9.5, 9.5, z, z+TOP))
    tongue = tongue.union(poly([(-34, z+18), (24, z+18), (24, z+TOP), (-34, z+TOP)], -9.5, 40))      # shoulder that joins the cradle
    arm = hull([((14, z+TOP-10), 10), (F, 6)], -9.5, 9.5)
    slot = None; lo, hi = P["stop"]
    for d in range(int(lo), int(hi)+1, 6):                                                      # room for the swing bands at every angle
        t = math.radians(d); x1, z1 = L[0]-S[0], L[1]-S[1]; q = (x1*math.cos(t)+z1*math.sin(t), z-x1*math.sin(t)+z1*math.cos(t))
        h = hull([(F, 6.5), (q, 3.5)], -5.5, 5.5); slot = h if slot is None else slot.union(h)
    if not OUT: tongue = tongue.cut(slot); arm = arm.cut(slot)
    m = tongue.union(arm).cut(skin).union(cradle).union(ribs)
    if OUT: m = m.cut(slot.translate((0, 19.5, 0)).intersect(box(-90, 90, 16.5, 23, 150, 400)))      # inner swing band runs beside the plate
    if B:                                                                      # the axle is fixed here, bearings sit in the fork
        m = m.cut(key(5.05, 3.05, -9.6, 9.6))
        if P.get('axle_screws'): m = m.cut(cyl(S, 7, 20, 70))                    # screw on the inner end of the axle: put in from the chest side before the vest is screwed on
        for sg in (-1, 1): m = m.cut(cyl(S, 11, *sorted((sg*9.6, sg*27.5)))).cut(crank(*sorted((sg*16.6, sg*27.5)), 1.))
    else:
        m = m.cut(cyl(S, 4.6, -20, 12))
        for a, c in ((-9.5, -4.5), (4.5, 9.5)): m = m.cut(cyl(S, 8.05, a, c))
    lo, hi = P["stop"]
    for i in range(73):
        t = math.radians(lo+(hi-lo)*i/72); m = m.cut(cyl((-16*math.sin(t), z-16*math.cos(t)), 4.2, -12, 12))
    m = m.cut(cyl(F, 2.1, -20, 20))
    up, fo = upper(), forearm(); hw = hardware(); fm = P["flex_max"]                      # clearance for the leg at every shoulder angle
    pins = cyl(L, 3.6, -22.5 if OUT else -16.6, 22.5 if OUT else 16.6); pins = pins if B else pins.union(cyl(A, 4.0, -22.5, 22.5)); tip = cyl(TIP, 3.6, -22.5, 22.5)
    for d in [lo-1]+list(range(int(lo)+4, int(hi)-3, 5))+[hi-5, hi, hi+1]:
        m = m.cut(rot(up, S, d)).cut(rot(pins, S, d))
        if d > 20:
            for q in (60, 80, fm): m = m.cut(rot(rot(fo.union(tip), E, -q), S, d))
    m = WP(obj=max(m.solids().vals(), key=lambda q: q.Volume()))
    for x, a in SCREWS: m = m.cut(radial(x, a, 2.1))
    return m

def sector(a0, a1, x0, x1):
    """wedge of the chest between two ellipse angles (180 right side, 270 breastbone, 360 left side)"""
    (_, cy, cz), (_, ry, rz) = P["body"]["c"], P["body"]["r"]; q = [math.radians(a0+(a1-a0)*i/24) for i in range(25)]
    return polyx([(cy, cz)]+[(cy+2*ry*math.cos(t), cz+2*rz*math.sin(t)) for t in q], x0, x1)

def vest(inner, outer, grow=0.0):
    v = P["vest"]; x0, x1 = v["x"]; a0, a1 = v["ang"]; g = grow
    reg = sector(a0-g, a1+g, x0-g, v["front_x"]).union(sector(a0-g, v["front_ang"]+g, v["front_x"]-1, x1+g))
    return torso(outer).cut(torso(inner)).intersect(reg)

def radial(x, ang, rad, length=130):
    (_, cy, cz), q = P["body"]["c"], math.radians(ang); return WP(obj=Solid.makeCylinder(rad, length, Vector(x, cy, cz), Vector(0, math.cos(q), math.sin(q))))
SCREWS = [(-60, 195), (-60, 230), (-60, 262), (-48, 195), (-48, 230), (-48, 262), (14, 244), (14, 264)]

def vest_shell():
    v = P["vest"]; s = vest(-v["shell"], 0)
    for x, a in SCREWS: s = s.cut(radial(x, a, 2.1))
    for x in range(int(v["x"][0])+12, 30, 16):                                         # air holes, away from screws and scar side
        for a in range(212, 326, 13):
            if (x > v["front_x"]-10 and a > v["front_ang"]-9) or any(abs(x-q)+1.4*abs(a-b) < 17 for q, b in SCREWS): continue
            s = s.cut(radial(x, a, 4.5))
    for x in v["straps"]:                                                 # 26 x 4 mm strap slots, 9 mm from the edge
        for a in (v["ang"][0]+8, (v["front_ang"] if x > v["front_x"] else v["ang"][1])-8):
            for k in range(-11, 12, 2): s = s.cut(radial(x+k, a, 2.0))
    return WP(obj=max(s.solids().vals(), key=lambda q: q.Volume()))

def vest_pad():
    """soft foam, cut by hand: template. The window keeps all load off the scar."""
    v = P["vest"]; f = v["relief"]; return vest(-v["shell"]-v["pad"], -v["shell"], 2.0).cut(box(*f["x"], -60, P["body"]["c"][1], *f["z"]))

def fold_bar(r=6.0, pad=1.5, down=20.0):
    """centre of the bar that the front of the forearm meets when fully folded; pad: rubber"""
    a, b = (E[0]+11, E[1]), (X+13, 74); n = math.dist(a, b); d = ((b[0]-a[0])/n, (b[1]-a[1])/n); k = down/-d[1]; p = (a[0]+k*d[0]-d[1]*(r+pad)-E[0], a[1]+k*d[1]+d[0]*(r+pad)-E[1])
    t = math.radians(-P["flex_max"]); return (E[0]+p[0]*math.cos(t)+p[1]*math.sin(t), E[1]-p[0]*math.sin(t)+p[1]*math.cos(t)), r

def upper():
    """Fork: two plates outside the tongue and the forearm head, joined by one web."""
    u = None; ex, ez = E
    for a, b in ((-16.5, -10), (10, 16.5)):
        q = hull([(S, 14 if B else 13), (A, 7), (E, 14), (L, 5.5)], a, b); u = q if u is None else u.union(q)
        if B: c, br = fold_bar(); u = u.union(hull([(E, 12), (c, br+1.5), (S, 9)], a, b))
    u = u.union(poly([(TIP[0]-6, ez+9), (ex-15.5, ez+9), (ex-12, ez+15), (ex-3, ez+19), (ex-3, ez+24), (ex-14, ez+28), (TIP[0]-2, ez+24)], -10, 10))      # web = extension stop, 1.5 mm TPU pad below
    u = u.cut(cyl(S, 24.6, -9.9, 9.9)).cut(cyl(E, 16.2, -9.9, 9.9))
    if B: u = u.cut(cyl(S, 6, -20, 20)).cut(cyl(S, 9.55, -20, -11.5)).cut(cyl(S, 9.55, 11.5, 20))      # bearings 10x19x5
    else: u = u.cut(cyl(S, 4.1, -20, 20)).cut(cyl(A, 2.6, -20, 20))
    u = u.cut(cyl(E, 4.1, -20, 20)).cut(cyl(L, 2.1, -20, 20))
    room = poly([(E[0]-16.6, E[1]), (E[0]+11.6, E[1]), (X+14, 74), (X-14, 74)], -9.8, 9.8)      # clearance for the folded forearm
    for d in range(66, int(P['flex_max'])+4, 4): u = u.cut(rot(room, E, -d))
    inner = forearm(False)
    for d in [*range(68, int(P['flex_max'])+3, 4), P['flex_max']]: u = u.cut(rot(inner, E, -d))
    for d in range(0, 13, 4): u = u.cut(rot(cyl(TIP, 3.2, -20, 20), E, -d))
    if B: u = u.union(cyl(c, br, -10.5, 10.5))
    return u.cut(cyl((0, S[1]-16), 4.1, -20, 20))

def forearm(core=True):
    BEND = P.get('bend', 32); ex, ez = E; zb = 42+P["spacer"]
    f = cyl(E, 15.5, -9.5, 9.5).union(cyl(TIP, 6.5, -9.5, 9.5)).union(box(TIP[0], ex, -9.5, 9.5, ez-7, ez+7))
    f = f.union(poly([(TIP[0]-4, ez-5.5), (ex, ez-5.5), (ex-6, ez-42)], -9.5, 9.5))
    xz = poly([(ex-16, ez), (ex+11, ez), (X+13, 74), (X-13, 74)], -70, 70)
    yz = polyx([(-9.5, ez), (9.5, ez), (9.5, ez-BEND), (C+9.5, 92), (C+9.5, 74), (C-9.5, 74), (C-9.5, 88), (-9.5, ez-BEND-8)], -70, 70)
    f = f.union(xz.intersect(yz))
    f = f.union(box(X-11, X+11, C-8, C+8, zb, 76))
    if core and P.get('fore_core'):                                           # printed with thick walls and sparse filling: here the filling is an empty core, a little smaller to pay for its weight
        t, z0, z1 = P['fore_core']; ty = 1.35*t; e = lambda z, a, b: a+(b-a)*(ez-z)/(ez-74)
        cx = poly([(e(z1, ex-16, X-13)+t, z1), (e(z1, ex+11, X+13)-t, z1), (e(z0, ex+11, X+13)-t, z0), (e(z0, ex-16, X-13)+t, z0)], -70, 70)
        cy = polyx([(-9.5+ty, z1), (9.5-ty, z1), (9.5-ty, ez-BEND-2), (C+9.5-ty, 90), (C+9.5-ty, z0), (C-9.5+ty, z0), (C-9.5+ty, 90), (-9.5+ty, ez-BEND-6)], -70, 70); f = f.cut(cx.intersect(cy))
    if P.get('fore_slot'):                                                    # window along the middle of the forearm, where bending loads it least
        w, a0, a1 = P['fore_slot']; n = math.dist(E, (X, 74)); ux, uz = (X-ex)/n, (74-ez)/n; f = f.cut(hull([((ex+a*ux, ez+a*uz), w/2) for a in (a0, a1)], -90, 90))
    elif not P.get('solid_fore'): f = f.cut(poly([(ex, ez-29), (ex+7, ez-29), (X+3, 92), (X-4, 92)], -70, 70))
    if P.get("flange"):                                                       # wide rear flange: the plates never reach it, so the leg gets stiffer but not thicker
        w, e0, e1 = P["flange"]; n = math.dist(E, (X, 74)); ux, uz = (X-ex)/n, (74-ez)/n; q = lambda a, o: (ex+a*ux+o*uz, ez+a*uz-o*ux)      # a: along the forearm, o: behind its axis
        f = f.union(poly([q(e0, 14.5), q(e0, 11), q(e0+18, 6), q(e1, 6), q(e1+14, 13)], -w, w))
    f = f.cut(cyl(E, 4.6, -20, 20))
    for a, b in ((-9.5, -4.5), (4.5, 9.5)): f = f.cut(cyl(E, 8.05, a, b))
    if B:                                                                      # room for the link pins when the elbow is fully folded
        for d in range(84, int(P['flex_max'])+2, 3):
            for sg in (-1, 1): f = f.cut(rot(cyl(L, 2.6, *sorted((sg*9.8, sg*22))), E, d))
    slot = box(-2.6, 2.6, C-20, C+20, 53, 65).union(cyl((0, 53), 2.6, C-20, C+20)).union(cyl((0, 65), 2.6, C-20, C+20))
    return f.cut(cyl(TIP, 2.6, -20, 20)).cut(slot.translate((X, 0, 0)))

def foot():
    f = poly([(q[0]-X, q[1]) for q in P['sole']], C-FW, C+FW).edges("|Y").fillet(1.5).cut(box(-11.2, 11.2, C-8.2, C+8.2, 42, 80)).cut(cyl((0, 59), 2.6, 0, 90))
    for x0, x1, z0, z1 in P.get("slots", []):                                 # zig-zag spring
        q = (z1-z0)/2; f = f.cut(hull([((x0+q, (z0+z1)/2), q), ((x1-q, (z0+z1)/2), q)], 0, 90))
    for x, z, q in P.get("holes", []): f = f.cut(cyl((x, z), q, 0, 90))
    if P.get('foot_wall'):                                                    # the plastic beside the socket carries nothing: leave a wall, slope the rest down to the full width of the spring
        t = 8.2+P['foot_wall']; z = 46
        for g in (-1, 1): f = f.cut(polyx([(C+g*t, 90), (C+g*t, z+(FW-t)), (C+g*(FW+.1), z), (C+g*(FW+.1), 90)], -90, 90))
    return f.translate((X, 0, -P.get('longer', 0)))
def spacer(): return box(X-10.8, X+10.8, C-7.8, C+7.8, 42-P.get('longer', 0), 42+P["spacer"])      # longer: leg length is set by this block, mm

def hardware():
    h = dict(shoulder_axle=cyl(S, 4, -19, 18), stop_pin=cyl((0, S[1]-16), 4, -17, 17), elbow_axle=cyl(E, 4, -20, 20),
             lever_pin=cyl(TIP, 2.5, -21.5, 21.5),
             anchor_out=cyl(A, 2.5, -21.5, -10.2), anchor_in=cyl(A, 2.5, 10.2, 21.5), foot_bolt=cyl((X, 59-P.get('longer', 0)), 2.5, C-19, C+19))
    if B:
        for n in ('anchor_out', 'anchor_in'): h.pop(n)
        h.update(shoulder_axle=cyl(S, 5, 9.6, 21.5).union(cyl(S, 5, -21.5, -9.6)).union(key(5, 3, -27, 27)), elbow_axle=cyl(E, 4, -16.5, 16.5), **cranks())
        if P.get('axle_screws'):                                              # before v0.24 the axle was round, flat in the middle, round again: it could not be pushed in
            h['shoulder_axle'] = key(5, 3, -25.5, 25.5)
            for g, q in (('in', 1), ('out', -1)):                             # sleeves keep the bearings in place, screws M4 with washers close both axles
                y = lambda a, b: sorted((q*a, q*b)); h['sleeve_a_'+g] = cyl(S, 5.8, *y(9.6, 11.5)).cut(cyl(S, 5.05, -30, 30)); h['sleeve_b_'+g] = cyl(S, 6.5, *y(16.5, 22)).cut(cyl(S, 5.05, -30, 30))
                h['axle_screw_'+g] = cyl(S, 6, *y(26, 27)).union(cyl(S, 3.8, *y(27, 29.2))); h['elbow_screw_'+g] = cyl(E, 6, *y(16.5, 17.5)).union(cyl(E, 3.8, *y(17.5, 19.7)))
    h.update(dict(front_pin=cyl(F, 2, -21.5, 21.5), link_out=cyl(L, 2, -21.5, -10.2), link_in=cyl(L, 2, 10.2, 21.5)) if OUT else dict(front_pin=cyl(F, 2, -9.5, 9.5), link_pin=cyl(L, 2, -16.5, 16.5)))
    return h
UP, LOW = (*(() if B else ("anchor_out", "anchor_in")), "link_pin", "link_out", "link_in", "elbow_axle", "stop_pin"), ("lever_pin", "foot_bolt")
FILL = dict(mount=.55, upper=.6, forearm=.65, foot=1.0 if P.get('slots') else .5, spacer=1.0, vest_shell=1.0, vest_pad=1.0)   # guess of real/solid weight; replace by slicer value
DENS = dict(foot=1.21e-3, vest_pad=.06e-3)
if P.get("material"):                                                         # strength is computed for solid parts, so they are weighed solid too
    MT = json.loads((ROOT/"materials.json").read_text())
    for n, k in P["material"].items(): DENS[n] = MT[k]["rho"]*1e-3; FILL[n] = 1.0
if __name__ == "__main__":
    parts = dict(mount=mount(), upper=upper(), forearm=forearm(), foot=foot(), spacer=spacer())
    if P.get('vest'): parts.update(vest_shell=vest_shell(), vest_pad=vest_pad())
    for d in ("stl", "step"): 
        (OUTD/d).mkdir(parents=True, exist_ok=True); [q.unlink() for q in (OUTD/d).iterdir()]
    rep = {"params": P, "parts": {}}; bad = []
    for n, w in parts.items():
        so = w.solids().vals(); v = sum(x.Volume() for x in so); bb = w.combine().val().BoundingBox()
        g = v*DENS.get(n, 1.27e-3)
        rep["parts"][n] = dict(solids=len(so), valid=all(x.isValid() for x in so), size=[round(bb.xlen), round(bb.ylen), round(bb.zlen)], solid_g=round(g), est_print_g=round(g*FILL[n]))
        if len(so) != 1 or not rep["parts"][n]["valid"]: bad.append(n)
        cq.exporters.export(w, str(OUTD/f"stl/{n}.stl"), tolerance=.05, angularTolerance=.15); cq.exporters.export(w, str(OUTD/f"step/{n}.step"))
    if P.get('fore_core'): (OUTD/'print').mkdir(exist_ok=True); cq.exporters.export(forearm(False), str(OUTD/'print/forearm.stl'), tolerance=.05, angularTolerance=.15)      # for the printer: solid outline, walls and filling are set in the slicer
    if P.get('vest', {}).get('strips'):                                       # pad of strips of different foam: a cutting template for each, from back to front
        (OUTD/'print').mkdir(exist_ok=True); e = [-999]+[q[0] for q in P['vest']['strips']]+[999]; whole = parts['vest_pad']; cut_v = 0
        for i, n in enumerate(('back', 'middle', 'front')[:len(e)-1]):
            w = whole.intersect(box(e[i], e[i+1], -999, 999, -999, 999)); cut_v += sum(x.Volume() for x in w.solids().vals()); cq.exporters.export(w, str(OUTD/f'print/pad_{n}.stl'), tolerance=.05, angularTolerance=.15)
        rep['pad_strips_lost_mm3'] = round(sum(x.Volume() for x in whole.solids().vals())-cut_v, 1)
    hw = hardware()
    for n, w in hw.items(): cq.exporters.export(w, str(OUTD/f"stl/hw_{n}.stl"), tolerance=.05)
    vol = lambda a, b: round(sum(x.Volume() for x in a.intersect(b).solids().vals()), 1)
    rep["skin_overlap"] = vol(parts["mount"], torso(-.3)); low = parts["forearm"].union(parts["foot"]); rep["elbow"] = {}; rep["shoulder"] = {}; rep["combined"] = {}
    LK = hw["link_out"].union(hw["link_in"]) if OUT else hw["link_pin"]
    pins = LK if B else hw["anchor_out"].union(hw["anchor_in"]).union(LK)
    if B:                                                                     # fixed cranks against everything that moves, the mount and the chest
        fixed = hw["crank_out"].union(hw["crank_in"]).union(hw["band_pin_out"]).union(hw["band_pin_in"])
        if P.get('axle_screws'):
            for g in ('in', 'out'): fixed = fixed.union(hw['axle_screw_'+g]).union(hw['sleeve_b_'+g]); pins = pins.union(hw['elbow_screw_'+g]); LK = LK.union(hw['elbow_screw_'+g])
        rep["crank"] = dict(mount=vol(fixed, parts["mount"]), skin=vol(fixed, torso(-.3)), axle_mount=vol(hw["shoulder_axle"], parts["mount"]))
        for t in (P['stop'][0], 0, 25, P['stop'][1]):
            rep["crank"][f"fork_{t}"] = vol(rot(parts["upper"].union(LK), S, t), fixed)
            for q in (0, 60, P['flex_max']): lp = rot(rot(low.union(hw["lever_pin"]), E, -q), S, t); rep["crank"][f"leg_{t}/{q}"] = vol(lp, fixed)
        if max(rep["crank"].values()) > 1: bad.append(f"crank {rep['crank']}")
    for d in sorted({min(q, P['flex_max']) for q in (0, 20, 40, 60, 75, 90, P['flex_max'])}):
        r = rot(low, E, -d); rep["elbow"][d] = [vol(r, parts["upper"]), vol(rot(hw["lever_pin"], E, -d), parts["upper"]), vol(r, LK)]
    for d in [P['stop'][0], -13, 0, 23, min(46, P['stop'][1]), P['stop'][1]]:
        u = rot(parts["upper"], S, d); rep["shoulder"][d] = [vol(u, parts["mount"]), vol(rot(hw["stop_pin"], S, d), parts["mount"]), vol(rot(pins, S, d), parts["mount"])]
    lo, hi = P['stop']
    for th, fl in ((lo, 0), (lo, 25), (lo, 60), (-13, 45), (0, 60), (0, 75), (20, 80), (min(46, hi), 60), (min(46, hi), 100), (hi, 60), (hi, 80), (hi, P['flex_max'])):
        fl = min(fl, P['flex_max']); rep["combined"][f"{th}/{fl}"] = [vol(rot(rot(low.union(hw["lever_pin"]), E, -fl), S, th), parts["mount"])]
    rep["leverpin_vest"] = {f"{t}/{q}": vol(rot(rot(hw["lever_pin"], E, -q), S, t), torso(-.3)) for t in (0, P['stop'][1]) for q in (0, 30, 60, P['flex_max'])}      # metal pin against the vest, swung back
    if max(rep["leverpin_vest"].values()) > 1: bad.append(f"lever pin touches the vest {rep['leverpin_vest']}")
    if P.get("vest"):
        sh = parts["vest_shell"]; rep["vest"] = {"shell_mount": vol(sh, parts["mount"]), "shell_pad": vol(sh, parts["vest_pad"]),
            **{f"shell_leg_{t}/{f}": vol(rot(rot(low, E, -f).union(parts["upper"]), S, t), sh) for t, f in ((P["stop"][0], min(60, P["flex_max"])), (0, 0), (0, min(90, P["flex_max"])), (min(40, P["stop"][1]), min(100, P["flex_max"])), (P["stop"][1], P["flex_max"]))}}
        if max(rep["vest"].values()) > 1: bad.append(f"vest {rep['vest']}")
    rep["fit"] = dict(forearm_foot=vol(parts["forearm"], parts["foot"]), forearm_spacer=vol(parts["forearm"], parts["spacer"]))
    rep["positive_control_overextend_8deg"] = vol(rot(low, E, 8), parts["upper"])
    clash = max(max(x) for k in ("elbow", "shoulder", "combined") for x in rep[k].values()); fit = max(rep["fit"].values())
    if clash > 1: bad.append(f"clash {clash}")
    if fit > 1: bad.append(f"fit {fit}")
    past = vol(rot(hw["stop_pin"], S, P['stop'][1]+4), parts["mount"]); rep["positive_control_shoulder_past_stop"] = past
    if past <= 0: bad.append("shoulder stop missing")
    if B:                                                                     # the elbow must stop before the band passes its axle, or the leg stays folded
        deep = vol(rot(low, E, -P['flex_max']-5), parts["upper"]); rep["positive_control_overfold_5deg"] = deep
        if deep <= 0: bad.append("fold stop missing")
    if rep["positive_control_overextend_8deg"] <= 0: bad.append("extension stop missing / collision test blind")
    rep["total_solid_g"] = sum(x["solid_g"] for x in rep["parts"].values()); rep["total_est_print_g"] = sum(x["est_print_g"] for x in rep["parts"].values())
    (OUTD/"geometry_report.json").write_text(json.dumps(rep, indent=1))
    if "TRIAL" not in os.environ:                                             # the current version also goes to out/stl, out/step for printing and pictures
        import shutil
        for d in ("stl", "step"): shutil.rmtree(ROOT/"out"/d, ignore_errors=True); shutil.copytree(OUTD/d, ROOT/"out"/d)
        shutil.copy(OUTD/"geometry_report.json", ROOT/"out/geometry_report.json")
    for k, v in rep["parts"].items(): print(k, v)
    print({k: rep[k] for k in rep if k not in ("parts", "params")}); print("FAIL" if bad else "OK", bad); sys.exit(bool(bad))
