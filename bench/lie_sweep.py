"""Many variants through the lying test at once. usage: lie_sweep.py v0.14 variants.json   variants: {"name": {"param": value}}"""
from lie_test import *
if __name__ == '__main__':
    n = sys.argv[1]; V = json.loads(Path(sys.argv[2]).read_text()); J = [(k, j) for k, c in V.items() for j in jobs(n, c)]
    with ProcessPoolExecutor(8) as ex: r = list(ex.map(one, [j for _, j in J], chunksize=4))
    for k in V:
        q = [x for (a, _), x in zip(J, r) if a == k]; p = np.array([x[5] for x in q]); print(f'{k:14} bad {sum(bool(x[1]) or not x[2] for x in q):2} of {len(q)}  load mean {p.mean():.2f}  worst tenth {np.sort(p)[-7:].mean():.2f}  rest {np.median([x[6] for x in q]):.3f}', flush=True)
