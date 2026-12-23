"""Rebuild bench/HISTORY.md from saved results: every version, both sets of conditions, side by side."""
import json
from pathlib import Path
B = Path(__file__).resolve().parent; V = max(int(p.name.split('_v')[1].split('_')[0]) for p in B.glob('results_v*')); A, H = B/f'results_v{V}', B/f'results_v{V}_s1'
N = dict(relief='разгрузка здоровых лап', energy='расход сил', natural='нагрузка как у живой лапы', smooth='плавность', stable='устойчивость', first_steps='первые шаги', stand='опора стоя', lie_down='лечь и встать', skin='давление на кожу', firm_leg='локоть держит', strong='прочность', light='лёгкость')
key = lambda p: (0,) if p.stem == 'none' else tuple(int(x) for x in p.stem[1:].split('.')); F = sorted(A.glob('*.json'), key=key); R = {p.stem: json.loads(p.read_text())['score'] for p in F}; S = {p.stem: json.loads(p.read_text())['score'] for p in H.glob('*.json')} if H.exists() else {}
L = [f'# Оценки версий, набор испытаний {V}', '', 'Каждая группа от 0 до 100. 0 — не лучше ходьбы на трёх лапах или недопустимо, 100 — как здоровая собака. «Проверка» — та же версия в условиях, которые при настройке не использовались.', '', '| | '+' | '.join('без протеза' if n == 'none' else n for n in R)+' |', '|---|'+'---|'*len(R), '| **Итог** | '+' | '.join(f'**{r["total"]}**' for r in R.values())+' |', '| Итог, проверка | '+' | '.join(str(S[n]['total']) if n in S else '—' for n in R)+' |', '| Падений | '+' | '.join(str(r['raw']['falls'])+(f' / {S[n]["raw"]["falls"]}' if n in S else '') for n, r in R.items())+' |']
L += [f'| {t} | '+' | '.join(str(r['groups'].get(k, '—')) for r in R.values())+' |' for k, t in N.items()]
(B/'HISTORY.md').write_text('\n'.join(L)+'\n'); print('\n'.join(L))
