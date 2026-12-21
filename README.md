# GenRank AI Trust & Bias Lens v2.0

**GenRank.com API v2** 한국어 실측 데이터를 바탕으로 단순 순위표가 아닌 **AI 추천 맹점 진단 · GEO 처방전(복붙용 `robots.txt` + `JSON-LD`) 생성기 · AI 추천 맞히기 퀴즈 · 카테고리별 정적 SEO 페이지**를 제공하는 오픈소스 웹 도구입니다.

- **라이브 배포:** https://aioadaa.github.io/genrank-audit-lens/
- **데이터 출처:** **[GenRank.com](https://www.genrank.com)** (`API v2` · 주간 한국어 인덱스)
- **제작:** Dohyeon Kim (`AIOADAA`, 조선대학교 정보보안전공)

## v2.0 핵심 기능
1. **내 브랜드/카테고리 AI 맹점 진단 & GEO 패치 생성기** — 카테고리·브랜드 선택 즉시 **GEO Blindspot Score(0~100)**, 모델 간 편차(`Spread`), 인용 집중도(`HHI`), 그리고 바로 복사할 수 있는 **`robots.txt` · `JSON-LD` 개선 코드** 생성
2. **인터랙티브 'AI 추천 맞히기' 퀴즈** — 실제 주간 편차 데이터(`삼성서울병원 20.6pp` 등)로 만든 5문제 + 결과 공유 카드 복사
3. **10개 카테고리 사전 렌더링 정적 멀티 페이지 (`categories/<key>/index.html`)** — JS 실행 전에도 검색엔진·심사 크롤러가 모든 실측 수치를 즉시 읽을 수 있는 SEO HTML + `og-image.png` (`1200×630`) + `sitemap.xml`
4. **4주 추이·변동성(`/history`), 1:1 브랜드 대결, AI 크롤러(`robots.txt`) 개방성 점검**
5. **주간 자동 갱신 워크플로** — `.github/workflows/weekly-refresh.yml` (매주 월요일 12:00 KST 자동 수집·빌드·테스트·커밋)

## 호출하는 GenRank.com API v2 경로 (전체 목록)

| 메서드 및 경로 | 용도 | 인증 |
| --- | --- | --- |
| `GET /api/v2/runs?language=ko&weeks=4` | 최신 주간 측정 실행 상태 확인 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/models?language=ko` | 한국어 측정 AI 패널 목록·가중치 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/sources?language=ko&scope=all&limit=40` | 인덱스 전체 인용 출처·전역 HHI | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories?language=ko&limit=250` | 622개 카테고리 탐색 및 핵심 10종 선정 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/matrix?language=ko&limit=12` | 카테고리별 4주 언급 수/시도 수 매트릭스 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/citations?language=ko&limit=20&urls=2` | 카테고리별 출처 유형·상위 인용 도메인·HHI | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/history?language=ko` | 카테고리별 주간 순위 추이 및 변동성 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/entities/{id}/overview?language=ko` | 대표 브랜드 공식 사이트·`robots.txt`·AI 크롤러 개방 상태 | Bearer (`GENRANK_API_KEY`) |

> **보안 원칙:** 브라우저 정적 앱에는 API 키를 **절대 포함하지 않습니다.** 모든 API 호출은 `scripts/fetch_snapshot.py`에서만 `GENRANK_API_KEY` 환경변수(또는 로컬 `%LOCALAPPDATA%\doflow-secrets\genrank.env` · GitHub Actions `secrets.GENRANK_API_KEY`)로 수행하며, 정제된 정적 `data/snapshot.json`과 사전 렌더링 HTML만 배포합니다.

## 장애·지연 폴백 처리
- 모든 HTML 페이지에 실측 데이터와 `window.__GENRANK_SNAPSHOT__` 캐시가 사전 렌더링되어 **네트워크 지연이나 API 장애 시에도 빈칸 없이 즉시 동작**합니다.
- 클라이언트 `fetch("data/snapshot.json")` 갱신 실패 시에도 캐시 안내 배너 및 **다시 시도** 버튼을 제공합니다.

## 로컬 빌드 · 테스트 · 실행
```bash
# 1. 스냅샷 갱신 (GENRANK_API_KEY 필요)
python scripts/fetch_snapshot.py

# 2. 정적 멀티 페이지 + og-image.png + sitemap.xml 생성
python scripts/build_site.py

# 3. 검증 테스트 (HTML 사전 렌더링·시크릿 0건·지표 수학·API 목록 확인)
python -m unittest discover -s tests -v

# 4. 로컬 서버 실행
python -m http.server 8765
```
