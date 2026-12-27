"""Forearm for the first weeks: 10 mm shorter, everything at the elbow and at the foot is the same, so foot, spacer, axle and bands are moved over from one to the other.
usage: short_forearm.py [mm]    writes out/parts/<version>/print/forearm_first_weeks.stl and .step; stops if anything touches"""
import sys
import leg
from leg import *
D_ = float(sys.argv[1]) if len(sys.argv) > 1 else 10.
def short(core=True):
    old = leg.E, leg.TIP, leg.L; leg.E = [E[0], E[1]-D_]; leg.TIP = (TIP[0], TIP[1]-D_); leg.L = [L[0], L[1]-D_]      # drawn with the elbow lower, then lifted into place
    try: return leg.forearm(core).translate((0, 0, D_))
    finally: leg.E, leg.TIP, leg.L = old
f, n = short(), forearm(); so = f.solids().vals(); vol = lambda a, b: round(sum(x.Volume() for x in a.intersect(b).solids().vals()), 1); up = lambda w: w.translate((0, 0, D_))
u, m, sh, hw = upper(), mount(), vest_shell(), hardware(); low = f.union(up(foot())); lp = hw['lever_pin']; LK = hw['link_out'].union(hw['link_in']); fixed = hw['crank_out'].union(hw['crank_in']).union(hw['band_pin_out']).union(hw['band_pin_in']); fm, (lo, hi) = P['flex_max'], P['stop']
rep = dict(fit_foot=vol(f, up(foot())), fit_spacer=vol(f, up(spacer())), **{f'upper_{d}': vol(rot(low, E, -d), u.union(LK)) for d in (0, 20, 40, 60, fm)}, **{f'mount_{t}/{q}': vol(rot(rot(low.union(lp), E, -q), S, t), m) for t, q in ((lo, 0), (lo, 60), (0, 60), (0, fm), (hi, 60), (hi, fm))}, **{f'crank_{t}/{q}': vol(rot(rot(low.union(lp), E, -q), S, t), fixed) for t in (lo, 0, hi) for q in (0, 60, fm)}, **{f'vest_{t}/{q}': vol(rot(rot(low, E, -q), S, t), sh) for t, q in ((lo, 60), (0, 0), (0, fm), (hi, fm))})
seen = dict(overextend=vol(rot(low, E, 8), u), overfold=vol(rot(low, E, -fm-5), u)); g = lambda w: sum(x.Volume() for x in w.solids().vals())*DENS['forearm']
print(f'weight {g(f):.0f} g (everyday one {g(n):.0f})', rep, 'stops, must be above 0:', seen); bad = len(so) != 1 or not so[0].isValid() or max(rep.values()) > 1 or min(seen.values()) <= 0
if not bad:
    (OUTD/'print').mkdir(parents=True, exist_ok=True); [cq.exporters.export(f, str(OUTD/f'print/forearm_first_weeks.{e}')) for e in ('stl', 'step')]
print('FAIL' if bad else 'OK'); sys.exit(bad)
