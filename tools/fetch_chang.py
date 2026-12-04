# 창체 계획(구글 스프레드시트 「창체」 시트, 링크 공개) → data/chang.csv
import os, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'https://docs.google.com/spreadsheets/d/1gmGclJL4e56hh8EYKxi4wN9MLabFclVj8dyrVuuww9A/export?format=csv&gid=1192580217'
b = urllib.request.urlopen(U, timeout=60).read()
t = b.decode('utf-8')
if '창체활동' not in t: raise SystemExit('창체 시트 형식이 다릅니다')
open(os.path.join(ROOT, 'data', 'chang.csv'), 'w', encoding='utf-8', newline='').write(t)
print('chang.csv', len(t.splitlines()), 'lines')
