# English Diary

노션 `[2026]English Diary`를 단어 사전처럼 찾아보는 페이지입니다. 페이지: https://crimsontiger84.github.io/english-diary/

- `index.html`: 페이지 (파일을 바로 열어도 동작)
- `data/`: 노션에서 가져온 원문(`raw_pages.json`)과 화면용 데이터(`diary.js`)
- `tools/sync.py`: 노션 조회 결과 비교·반영. 매일 07:00경 Claude 예약 작업 `english-diary-sync`가 로컬에서 실행
- `tools/build_data.py`: 원문을 화면용 데이터로 변환
- `concepts.html`, `design-*.html`: 디자인 시안 A·B·C

노션은 읽기만 합니다. 바뀐 일기가 있는 날에는 `tools/sync.py publish`가 `data/`를 이 저장소에 올리고, 페이지도 함께 갱신됩니다.
