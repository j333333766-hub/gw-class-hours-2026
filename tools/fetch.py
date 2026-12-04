# 나이스 교육정보 개방 포털에서 2026학년도 구월중 전 학급 시간표를 받아 data/raw.csv 로 저장
# 키: 환경변수 NEIS_KEY (GitHub Actions에서는 저장소 Secret)
import os, sys, json, time, csv, urllib.request

K = os.environ.get('NEIS_KEY') or (sys.argv[1] if len(sys.argv) > 1 else '')
if not K: sys.exit('NEIS_KEY 가 없습니다')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'raw.csv')
B = 'https://open.neis.go.kr/hub/'
P = f'KEY={K}&Type=json&ATPT_OFCDC_SC_CODE=E10&SD_SCHUL_CODE=7341068&AY=2026'

def get(api, extra):
    rows, p = [], 1
    while True:
        for t in range(4):
            try:
                d = json.loads(urllib.request.urlopen(f'{B}{api}?{P}&{extra}&pSize=1000&pIndex={p}', timeout=60).read().decode('utf-8'))
                break
            except Exception as e:
                if t == 3: raise
                time.sleep(5)
        if api not in d:
            code = d.get('RESULT', {}).get('CODE')
            if code != 'INFO-200': raise SystemExit(f'{api} 오류: {d}')
            break
        rows += d[api][1]['row']
        if len(rows) >= d[api][0]['head'][0]['list_total_count']: break
        p += 1; time.sleep(0.2)
    return rows

cls = get('classInfo', '')
allr = []
for c in sorted(cls, key=lambda x: (int(x['GRADE']), int(x['CLASS_NM']))):
    r = get('misTimetable', f"GRADE={c['GRADE']}&CLASS_NM={c['CLASS_NM']}&TI_FROM_YMD=20260301&TI_TO_YMD=20270228")
    allr += r; time.sleep(0.2)
if len(allr) < 1000: sys.exit(f'받은 줄이 너무 적어 저장하지 않음({len(allr)})')
keys = ['GRADE', 'CLASS_NM', 'SEM', 'ALL_TI_YMD', 'PERIO', 'ITRT_CNTNT', 'LOAD_DTM']
with open(OUT, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(keys)
    for x in sorted(allr, key=lambda x: (int(x['GRADE']), int(x['CLASS_NM']), x['ALL_TI_YMD'], int(x['PERIO']))):
        w.writerow([x.get(k) for k in keys])
print('학급', len(cls), '줄', len(allr))
