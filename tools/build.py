# data/raw.csv + data/plan_YYYY.json → index.html
import os, csv, json, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, *p)
COHORT = {'1': 2026, '2': 2025, '3': 2024}
TERM = {'1': ('1-1', '1-2'), '2': ('2-1', '2-2'), '3': ('3-1', '3-2')}
# 학년말까지 수업일(종업식 1/7). 시간표가 아직 없는 날은 같은 요일 TEMPLATE 날짜 시간표로 채워 '예상'에 더함
REMAIN = ['20261228', '20261229', '20261230', '20261231', '20270104', '20270105', '20270106', '20270107']
TEMPLATE = {0: '20261207', 1: '20261208', 2: '20261209', 3: '20261210', 4: '20261211'}
CLUB = '동아리활동'
SPR = '학교스포츠클럽(정규 시간)'   # 편성 스포츠클럽-교과감축: 계획표에 없는 나이스 주간 동아리 칸
SPX = '스포츠클럽(정규 시간 외)'    # 편성 스포츠클럽-창체활용: 계획표에 '스'로 적힌 행사
NAME = {'진로와 직업': '진로와직업', '문제 해결과 프로그래밍': '문제해결과 프로그래밍', '기술·가정': '기술･가정',
        '자율활동': '자율·자치활동', '동아리활동': CLUB, '봉사활동': '(예비)',
        '(자)주제선택활동': '자유학기-주제선택', '(자)진로탐색활동': '자유학기-진로탐색',
        '(자)예술체육활동': '자유학기-예술체육', '(자)동아리활동': '자유학기-동아리'}

def plan_for(g):
    d = json.load(open(D('data', f'plan_{COHORT[g]}.json'), encoding='utf-8'))
    s1, s2 = TERM[g]; order, plan, kind = [], {}, {}
    def add(n, h1, h2, k):
        if n not in plan: order.append(n); plan[n] = [0, 0]; kind[n] = k
        plan[n][0] += h1 or 0; plan[n][1] += h2 or 0
    for r in d['rows']: add(r['label'], r['hours'].get(s1), r['hours'].get(s2), '교과')
    if g == '1' and d.get('free_semester') == '1-1':
        fr = collections.Counter()
        for r in d['rows'] + d['ca']:
            for k, v in (r.get('free') or {}).items(): fr[k] += v or 0
        for k in ('주제선택', '예술체육', '동아리', '진로탐색'):
            if fr[k]: add('자유학기-' + k, fr[k], 0, '자유학기')
    for r in d['ca']:
        lab = {'창체동아리활동': CLUB, '스포츠클럽-교과감축': SPR, '스포츠클럽-창체활용': SPX, '스포츠클럽-창체순증': SPX}.get(r['label'], r['label'])
        add(lab, r['hours'].get(s1), r['hours'].get(s2), '창체')
    if SPR in order and SPX in order: order.remove(SPR); order.insert(order.index(SPX), SPR)
    order = [n for n in order if sum(plan[n]) > 0]
    return order, plan, kind

def norm(n):
    bo = n.startswith('[보강]')
    if bo: n = n[4:]
    if n.startswith('(창)'): n = n[3:]
    return NAME.get(n, n), bo

rows = list(csv.DictReader(open(D('data', 'raw.csv'), encoding='utf-8-sig')))
# 창체 계획표 코드: (학년, 날짜, 교시) -> 동/스/자...
PCODE = {}
if os.path.exists(D('data', 'chang.csv')):
    for r in list(csv.reader(open(D('data', 'chang.csv'), encoding='utf-8')))[2:]:
        r = (r + [''] * 12)[:12]
        if not (r[4] and r[6].strip().isdigit()): continue
        for gi, g in enumerate('123'):
            code = r[7 + gi].strip()
            if code and code != '교과': PCODE[(g, r[4].replace('-', ''), int(r[6]))] = code
def club(g, ymd, p):
    code = PCODE.get((g, ymd, p))
    if code is None or code == '스(기본)': return SPR
    return SPX if code.startswith('스') else CLUB
plans = {g: plan_for(g) for g in '123'}
first, last = min(r['ALL_TI_YMD'] for r in rows), max(r['ALL_TI_YMD'] for r in rows)
loaded = max(r['LOAD_DTM'] for r in rows)
classes = sorted({(r['GRADE'], int(r['CLASS_NM'])) for r in rows}, key=lambda x: (x[0], x[1]))
have = collections.defaultdict(set)
act = collections.defaultdict(lambda: [0, 0]); bog = collections.Counter(); byday = collections.defaultdict(collections.Counter)
days = collections.defaultdict(lambda: collections.defaultdict(list))   # (g,c) -> date -> [code]
excl = collections.Counter()
for r in rows:
    g, c, ymd = r['GRADE'], int(r['CLASS_NM']), r['ALL_TI_YMD']
    have[(g, c)].add(ymd)
    n, bo = norm(r['ITRT_CNTNT'])
    if n == CLUB: n = club(g, ymd, int(r['PERIO']))
    if n not in plans[g][1]: excl[r['ITRT_CNTNT']] += 1; continue
    act[(g, c, n)][0 if r['SEM'] == '1' else 1] += 1
    if bo: bog[(g, c, n)] += 1
    byday[(g, c, ymd)][n] += 1
    days[(g, c)][ymd].append(plans[g][0].index(n))
proj = collections.Counter(); proj_days = set()
for g, c in classes:
    for d in REMAIN:
        if d in have[(g, c)]: continue
        wd = datetime.datetime.strptime(d, '%Y%m%d').weekday()
        proj_days.add(d)
        for n, v in byday[(g, c, TEMPLATE[wd])].items(): proj[(g, c, n)] += v

# 요약용 [학년,반,구분,과목,p1,a1,p2,a2,e2,보강]
SUM = []
for g, c in classes:
    order, plan, kind = plans[g]
    for n in order:
        a1, a2 = act[(g, c, n)]
        SUM.append([int(g), c, kind[n], n, plan[n][0], a1, plan[n][1], a2, a2 + proj[(g, c, n)], bog[(g, c, n)]])
# 기간 합계용: 학년별 과목 목록 + 반별 날짜→과목코드 문자열
SUBJ = {g: plans[g][0] for g in '123'}
KIND = {g: [plans[g][2][n] for n in plans[g][0]] for g in '123'}
DAYS = {f'{g}-{c}': {d: ''.join(chr(65 + i) for i in v) for d, v in sorted(days[(g, c)].items())} for g, c in classes}
pd = sorted(proj_days)
META = {'made': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y. %m. %d. %H:%M'),
        'first': first, 'last': last, 'loaded': f'{loaded[:4]}. {loaded[4:6]}. {loaded[6:]}.',
        'proj': (f'{pd[0][4:6]}/{pd[0][6:]}~{pd[-1][4:6]}/{pd[-1][6:]} {len(pd)}일' if pd else ''),
        'excluded': sorted(excl)}
html = open(D('tools', 'template.html'), encoding='utf-8').read().replace('__BUILT__', META['made'])
for k, v in (('__SUM__', SUM), ('__SUBJ__', SUBJ), ('__KIND__', KIND), ('__DAYS__', DAYS), ('__META__', META)):
    html = html.replace(k, json.dumps(v, ensure_ascii=False, separators=(',', ':')))
open(D('index.html'), 'w', encoding='utf-8').write(html)
print('ok', len(rows), 'rows', META['last'], 'proj', META['proj'])

# ---------- 창체 활동 페이지(chang.html) ----------
NAMES = sorted({r['ITRT_CNTNT'] for r in rows})
NI = {n: i for i, n in enumerate(NAMES)}
TT = collections.defaultdict(dict)   # '1-1' -> date -> 교시별 글자
for r in rows:
    k = f"{r['GRADE']}-{int(r['CLASS_NM'])}"; d = r['ALL_TI_YMD']; p = int(r['PERIO'])
    s = list(TT[k].get(d, ''))
    while len(s) < p: s.append('.')
    s[p - 1] = chr(256 + NI[r['ITRT_CNTNT']])
    TT[k][d] = ''.join(s)
CH = []
cpath = D('data', 'chang.csv')
if os.path.exists(cpath):
    for r in list(csv.reader(open(cpath, encoding='utf-8')))[2:]:
        r = (r + [''] * 12)[:12]
        if r[4] and r[6]: CH.append([r[0], r[1], r[2], r[4].replace('-', ''), r[5], int(r[6]), r[7], r[8], r[9], r[11]])
CPLAN = {g: {n: plans[g][1][n] for n in plans[g][0] if plans[g][2][n] in ('창체', '자유학기')} for g in '123'}
idx = open(D('index.html'), encoding='utf-8').read()
for k, v in (('__NAMES__', NAMES), ('__TT__', TT), ('__CH__', CH), ('__CPLAN__', CPLAN)):
    idx = idx.replace(k, json.dumps(v, ensure_ascii=False, separators=(',', ':')))
open(D('index.html'), 'w', encoding='utf-8').write(idx)
# 예전 주소(chang.html)는 합친 페이지의 창체 탭으로 보냄
open(D('chang.html'), 'w', encoding='utf-8').write('<!DOCTYPE html><meta charset="utf-8"><title>이동</title><script>location.replace("./"+location.search+"#chang")</script><a href="./#chang">창체 활동으로 이동</a>')
print('index.html + 창체', len(CH), 'plan rows')
