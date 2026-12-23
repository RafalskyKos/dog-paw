"""Sensitivity: how stiff the vest/body contact is (unknown until fitting)."""
import walk as w
from robust import V03
from sweep import evaluate
src = w.xml
for k in (4000, 8000, 20000, 40000):
    w.xml = lambda p, k=k: src(p).replace('stiffness="8000" damping="60"', f'stiffness="{k}" damping="{60*(k/8000)**.5:.0f}"')
    r = evaluate(V03, True); print(f"vest {k/1000:.0f} N/mm:", {a: round(float(r[a]), 2) for a in ("lie_peak", "lie_flex", "rest", "buckle", "peak", "duty")})
