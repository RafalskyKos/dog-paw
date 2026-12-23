"""Can the simulation be trusted? Compares it with things that are known: mechanics, a published solver, measurements on real dogs.
Run after every change of the simulator and before believing a surprising result. Exit code 1 = something is off."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'bench'))
from concurrent.futures import ProcessPoolExecutor
import json, time, osqp, scipy.sparse as sp, dog
from bench import *
ST = dict(FL=(0, -.04), HL=(.02, 0), HR=(.02, 0))
def job(a):
    k, v = a
    if k == 'stand4' or k == 'stand3':
        L4 = ('FL', 'FR', 'HL', 'HR') if k == 'stand4' else ('FL', 'HL', 'HR'); f = stand(0.)
        def s(t, b, d):
            if t == 0: b.z0 = b.com()[2]
            f(t, b, d)
        r = rollout(None, legs=L4, T=6., v=0., script=s, home=None if k == 'stand4' else ST); L = r['log']; F = L[L[:, 0] > 4][:, 1:5].mean(0); n = 2 if k == 'stand4' else 1
        return k, dict(fell=r['fell'], front=float(F[:n].sum()/F.sum()), total=float(F.sum()), sway=float(L[L[:, 0] > 4][:, 10].std()))
    if k == 'walk4': r = rollout(None, legs=('FL', 'FR', 'HL', 'HR'), T=6., v=v); m = metrics(r, 3.); return k, dict(fell=r['fell'], peak=m['FL']['peak'], total=sum(m[n]['mean'] for n in r['legs']))
    if k == 'dt':
        import run; old = run.build; run.build = lambda *a, **q: old(*a, **{**q, 'dt': v}); N = []; q = json.loads((R/'bench/gaits.json').read_text())[1]; g = ad.args(np.array(q)); r = rollout(design('v0.10'), T=5., v=.6, ref=dict(roll=q[12]), dz=q[11], **g); m = metrics(r, 2.4); return k, dict(dt=v, fell=r['fell'], front=m.get('FL', {}).get('mean'), leg=m.get('pros', {}).get('mean'))
    if k == 'qp':
        E = []; old = dog.fast_qp
        def chk(H, g, on, fmax, mu, L, N):
            z = old(H, g, on, fmax, mu, L, N); Cb = sp.csc_matrix(np.array([[1, 0, -mu], [-1, 0, -mu], [0, 1, -mu], [0, -1, -mu], [0, 0, 1.]])); C = sp.block_diag([Cb]*(L*N), format='csc'); up = np.concatenate([[0, 0, 0, 0, fmax if o else 0.] for o in on.ravel()]); lo = np.tile([-1e6]*4+[0.], L*N); S = osqp.OSQP(); S.setup(sp.csc_matrix(np.triu(H)), g, C, lo, up, verbose=False, eps_abs=1e-6, eps_rel=1e-6, max_iter=20000); E.append(np.abs(z-S.solve().x)[:3*L].max()); return z
        dog.fast_qp = chk; rollout(design('v0.10'), T=2., v=.6); return k, dict(median_N=float(np.median(E)), p95_N=float(np.percentile(E, 95)))
if __name__ == '__main__':
    t0 = time.time(); bad = 0
    with ProcessPoolExecutor(8) as ex: A = list(ex.map(job, [('stand4', 0), ('stand3', 0), ('qp', 0), ('walk4', .6), ('walk4', .7), ('dt', .001), ('dt', .0005), ('dt', .00025)]))
    def say(n, ok, txt): global bad; bad += not ok; print(('OK   ' if ok else 'BAD  ')+n+': '+txt)
    s4, s3, qp = A[0][1], A[1][1], A[2][1]; W = [a for k, a in A if k == 'walk4']; T = [a for k, a in A if k == 'dt']
    say('standing on 4, weight on the front legs', .55 < s4['front'] < .68 and abs(s4['total']-1) < .02, f"{s4['front']:.0%} (real dogs about 60%), floor carries {s4['total']:.1%} of the weight")
    say('standing on 3 legs for 6 s', s3['fell'] is None and s3['sway'] < .2, f"fell: {s3['fell']}, sway {s3['sway']:.3f} deg, front leg {s3['front']:.0%}")
    say('balance solver against OSQP', qp['median_N'] < 3 and qp['p95_N'] < 10, f"paw force differs by {qp['median_N']:.1f} N usually, {qp['p95_N']:.1f} N at worst 5%")
    say('sound dog walks', all(w['fell'] is None and .4 < w['peak'] < 1.1 and abs(w['total']-1) < .04 for w in W), 'front paw peak '+', '.join(f"{w['peak']:.2f}" for w in W)+' of body weight; walk to trot in real dogs .55-1.07')
    c = max(R.glob('bench/results_v*/none.json'), key=lambda p: (p.parent.name.count('_'), p.parent.name)[1])
    if c.exists(): pk = json.loads(c.read_text())['base']['front_peak']; say('three-legged dog, front paw peak', 1.1 < pk < 2., f'{pk:.2f} of body weight; measured in French bulldogs with one front leg 1.83 +- .11')
    x = [t for t in T if t['fell'] is None]; say('smaller time step gives the same answer', len(x) == 3 and np.ptp([t['leg'] for t in x]) < .06 and np.ptp([t['front'] for t in x]) < .06, ' | '.join(f"{t['dt']*1000:g} ms: front {t['front'] or 0:.2f} prosthesis {t['leg'] or 0:.2f}" for t in T))
    print(f'{time.time()-t0:.0f}s, problems: {bad}'); sys.exit(bad > 0)
