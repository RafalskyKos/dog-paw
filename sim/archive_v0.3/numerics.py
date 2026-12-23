"""Does the answer depend on solver settings? Catches bugs like the soft joint stop found on 2026-12-23."""
import walk as w
from robust import V02, V03, f
from sweep import evaluate
src = w.xml; K = ('lie_peak', 'lie_flex', 'buckle', 'peak', 'duty', 'impulse')
for n, p in (('v0.2', V02), ('v0.3', V03)):
    for name, a, b in (('base', '', ''), ('half step', 'timestep="0.0005"', 'timestep="0.00025"'), ('softer stops', 'solreflimit="0.002 1"', 'solreflimit="0.004 1"')):
        w.xml = lambda q, a=a, b=b: src(q).replace(a, b) if a else src(q)
        print(n, name, f(evaluate(p, True), K), flush=True)
