"""Only lying down and getting up, for a design already scored by bench.py (its three dogs, both sets): how often, when and which way it falls.
usage: lie_test.py v0.12 [-c '{"foot_k": 9}'] [-t set dog lieN]   -t prints the motion of one attempt"""
import sys, json, re; from explore import *; import bench
def one(a):
    D, x, xn, s, tag, tr = a; box = {}; old = bench.rollout
    def keep(*p, **k): box['r'] = old(*p, **k); return box['r']
    bench.rollout = keep; m = bench.scene((D, x, xn, s)); bench.rollout = old; L = box['r']['log']; F = smooth(L[:, 1:9])
    if tr:
        for q in range(0, len(L), 100): z = L[q]; f = F[q]; print(f"{z[0]:.2f} FL{f[0]:5.2f} HL{f[1]:5.2f} HR{f[2]:5.2f}|P{f[6-1+1]:5.2f} Px{f[4]:5.2f} Py{f[5]:5.2f} chest{f[7]:5.2f}|sh{z[25]:6.1f} el{z[26]:6.1f}|roll{z[10]:5.1f} pit{z[11]:5.1f} yaw{z[12]:5.1f} x{z[13]*1000:5.0f} y{z[14]*1000:5.0f} z{z[15]*1000:4.0f}")
    return tag, m['fell'], bool(m.get('up_ok')), float(L[-1, 10]), float(L[-1, 14]), m.get('lie_peak', 9), m.get('rest', 9), 1.+.2*(int(re.sub(r'\D', '', s[0])) % 4)
def jobs(n, ch, only=None):
    D = apply(design(n), ch); vest_stiffness(D); J = []
    for sd in (0, 1):
        A = f'bench/results_v{VERSION}'; r = json.loads((R/(A+(f'_s{sd}' if sd else ''))/f'{n}.json').read_text()); b = json.loads((R/A/'none.json').read_text())
        for k in range(3): J += [(D, r['gaits'][k], b['gaits'][k], s, (sd, k, s[0]), bool(only)) for s in scenes(sd*1000+k*200) if s[1] == 'lie' and (not only or only == (sd, k, s[0]))]
    return J
if __name__ == '__main__':
    a = sys.argv; ch = json.loads(a[a.index('-c')+1]) if '-c' in a else {}
    if '-t' in a: i = a.index('-t'); print(one(jobs(a[1], ch, (int(a[i+1]), int(a[i+2]), a[i+3]))[0])); sys.exit()
    with ProcessPoolExecutor(int(a[a.index('-w')+1]) if '-w' in a else 8) as ex: r = list(ex.map(one, jobs(a[1], ch)))
    bad = [q for q in r if q[1] or not q[2]]; print(a[1], ch, f'bad {len(bad)} of {len(r)}', 'load %.2f' % np.mean([q[5] for q in r]), 'rest %.2f' % np.median([q[6] for q in r]))
    for q in bad: print('  ', q[0], 'down in %.1f s' % q[7], 'fell at', q[1] and round(q[1], 2), 'roll %.0f y %.0f mm' % (q[3], q[4]*1000))
