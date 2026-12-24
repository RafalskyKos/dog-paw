"""How much weight did earlier walks put on parts that nobody counted (elbows, hocks, forearm of the prosthesis)?
usage: other_check.py walks.json   walks: [[name, design or none or sound, [walk numbers], speed, {changes}], ...]"""
from gait_check import *
def look(a):
    n, w, x, v, c = a; D = None if w in ('none', 'sound') else {**design(w), **c}; legs = L4 if w == 'sound' else ('FL', 'HL', 'HR'); k = args(np.array(x))
    if w == 'sound': k['phase']['FR'] = x[13] % 1; k['home']['FR'] = (x[5], -x[6])
    r = rollout(D, None, legs=legs, T=5., v=v, ref=dict(roll=float(x[12])), dz=float(x[11]), **k); L = r['log'][2000:]
    return n, [float(L[:, 42].mean()), float((L[:, 42] > .02).mean()), float(L[:, 1:5].sum(1).mean()+L[:, 7].mean()+L[:, 8].mean()+L[:, 42].mean()), r['fell'] is not None]
if __name__ == '__main__':
    J = json.loads(Path(sys.argv[1]).read_text()); [vest_stiffness({**design(w), **c}) for w, c in {(j[1], json.dumps(j[4])): (j[1], j[4]) for j in J}.values() if w not in ('none', 'sound')]; G = {}
    with ProcessPoolExecutor(10) as ex:
        for n, r in ex.map(look, J, chunksize=2): G.setdefault(n, []).append(r)
    print('uncounted load, share of body weight, each walk | total of everything (must be 1) | falls')
    for n, r in G.items(): print(f'{n:34}', [round(q[0], 3) for q in r], '|', round(float(np.mean([q[2] for q in r])), 3), '|', sum(q[3] for q in r))
