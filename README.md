# AI 출처 투시기 · Source X-Ray v7.0

웹사이트 하나를 고르면 AI 6곳의 한국어 답변(`2026-12-20` 주간 스냅샷 기준, 출처: [GenRank.com](https://www.genrank.com/ko-kr/))에서 실제로 인용됐는지, 관측되지 않았는지 즉시 투시하는 **오프라인 북마크릿 + 4대 실측 발견 + 주간 출처 추리 + `llms.txt` 대응 생성기**입니다.

- 라이브 배포: https://aioadaa.github.io/genrank-audit-lens/
- 데이터 출처: https://www.genrank.com/ko-kr/ (API v2 주간 한국어 인덱스, `API 키 비노출`)

## 화면 미리보기 (Playwright 실측 캡처)

| 모바일 (`390×844`) | 데스크톱 (`1440×900`) |
|---|---|
| ![Mobile Source X-Ray preview](docs/screenshots/preview_mobile.png) | ![Desktop Source X-Ray preview](docs/screenshots/preview_desktop.png) |

## 핵심 기능 (`v7.0`)

1. **AI 출처 투시기 & 오프라인 북마크릿 (`#source-xray`)**
   - 5개 대표 사이트(`blog.naver.com`, `genrank.com`, `daangn.com`, `youtube.com`, `map.naver.com`)와 임의 도메인/URL 입력으로 **AI 6곳별 인용 답변 수 / 전체 답변 수(`rate%`, 양수 소수값 `<0.1%` 표시)**를 즉시 확인합니다.
   - `scripts/bookmarklet.js`에서 컴파일되는 **`javascript:` 오프라인 북마크릿**을 북마크바로 드래그해 방문 중인 사이트 위에서 바로 띄울 수 있습니다(`Shadow DOM` 격리, `innerHTML`/`eval`/`fetch` 0건).
2. **4가지 실측 발견 (`#discoveries`)**
   - `blog.naver.com`: 네이버 AI 브리핑 `5,654/6,544 (86.4%)` · Google AI 개요 `3,803/6,416 (59.3%)` vs GPT·Claude·Gemini `0/19,647 (0.0%)`.
   - `genrank.com` 자기 인용 루프 관측: 네이버 AI 브리핑 답변 중 `3,067/6,544 (46.9%)` (6곳 합산 시 4곳에서 `3,379건`).
   - `daangn.com` vs `youtube.com`: GPT(`1,328건`)·Claude(`933건`)는 당근 합계 `2,261건`, Gemini는 당근 `0건`·유튜브 `1,876건`.
   - `map.naver.com` (`3,510/6,548`, `53.6%`) & `place.naver.com` (`3,479/6,548`, `53.1%`): 이번 주 6곳 중 네이버 AI 탭에서만 관측.
3. **60초 주간 AI 출처 추리 (`#detective`)**
   - 주간 스냅샷에서 자동 생성한 5문항, `localStorage` 주차별 연속 완료, `1080×1080` PNG 카드 저장, 매주 월요일 `.ics` 알림 다운로드.
4. **도메인별 `llms.txt` 출처 대응 체크리스트 (`#llms-kit`)**
   - 입력 도메인의 미관측 AI 기준 점검 항목과 복사·저장 가능한 `llms.txt` 초안 생성(확인되지 않은 URL 자동 날조 없음).

## 사용된 GenRank API v2 엔드포인트 및 자동 갱신

`scripts/fetch_snapshot.py` 및 GitHub Actions(`weekly-refresh.yml`)가 아래 엔드포인트를 수집해 `data/snapshot.json`을 갱신합니다(비밀 키는 GitHub Secrets 전용, 클라이언트/정적 JSON 미포함).

- `/api/v2/runs`
- `/api/v2/models`
- `/api/v2/sources`
- `/api/v2/categories`
- `/api/v2/categories/{key}/matrix`
- `/api/v2/categories/{key}/citations`
- `/api/v2/categories/{key}/history`
- `/api/v2/entities/{slug}/overview`

## 빌드 & 검증

```sh
python scripts/build_site.py
python -m unittest discover -s tests -v
```

## Build Provenance

- **제작일 / 단계:** `2026-12-30` · `v7.0` (`Source X-Ray`)
- **사용 모델 및 당시 제약:** `gpt-6.3-astra` 보조 구현·독립 감사 / 무의존성 정적 HTML·CSS·JS (GitHub Pages, API 키 비노출)
- **사람이 내린 핵심 판단:** `v6.0`의 추천 비교 형식(`독창성 0/10`)을 폐기하고, 오프라인 Shadow DOM 북마크릿과 4가지 실측 단서 중심으로 전면 피벗. `<0.1%` 소수값 오해 차단과 하위 10개 분야 페이지 구조 개편.
- **재현 가능한 검증 증거:** `unittest` 9/9 통과, 14개 HTML 페이지 `390×844` 오버플로우 0건, K2 독립 감사 지적(HIGH 3·MEDIUM 4·LOW 2) 전건 패치.
- **알려진 한계:** 인용 0건은 해당 주간 표본 미관측일 뿐 크롤러 차단이나 접근 불가의 단정이 아니며, 자기 인용 루프의 인과 영향은 단정할 수 없습니다.
