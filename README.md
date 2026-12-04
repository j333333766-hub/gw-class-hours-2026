# 구월중 2026 학급별 교과 시수 (편성표 비교)

https://j333333766-hub.github.io/gw-class-hours-2026/

- `tools/fetch.py` : 나이스 교육정보 개방 포털 중학교 시간표(misTimetable) → `data/raw.csv` (키: 저장소 Secret `NEIS_KEY`)
- `tools/build.py` : `data/raw.csv` + `data/plan_YYYY.json`(편성표) → `index.html`
- `.github/workflows/update.yml` : 매주 월요일 06:00(한국시간) 자동 갱신, Actions 탭에서 수동 실행 가능
