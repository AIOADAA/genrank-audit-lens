# AI 마케팅 예산 계산기 · AI Spend Mixer (GenRank v3.0)

한국어 AI 6종이 실제로 인용한 **70,946건의 출처 DNA**와 **10개 업종 실측 매트릭스**(출처: **[GenRank.com](https://www.genrank.com)** `API v2`)를 결합해, **"월 광고·콘텐츠 예산을 네이버 블로그에 몰빵하면 매달 얼마를 허공에 쓰는지"** 원 단위로 계산해 주는 실무 시뮬레이터입니다.

- **라이브 서비스:** https://aioadaa.github.io/genrank-audit-lens/
- **데이터 출처:** **[GenRank.com](https://www.genrank.com)** (`2026-12-20` 주간 한국어 인덱스 · 2,938개 질문)
- **제작:** Dohyeon Kim (`AIOADAA`, 조선대학교 정보보안전공)

## 왜 단순 순위표가 아닌가? (실측 발견 4가지)
1. **9.4배 포털 의존도 격차:** 같은 한국어 질문에도 `네이버 AI 브리핑`은 포털 비중이 **43.2%**, `Claude Haiku 5.5`는 **4.6%**에 불과합니다.
2. **같은 네이버 안에서도 정반대:** `네이버 AI 브리핑`(포털 43.2%)과 `네이버 AI 탭`(디렉토리 43.5% + 쇼핑 11.8%)이 전혀 다른 출처를 읽습니다.
3. **1위 추천 합의율 60.0%:** 10개 업종 150쌍 비교 결과 40%는 1위 브랜드가 엇갈립니다. 가장 다른 쌍은 `GPT-6 Luna` vs `Gemini 3.5 Flash-Lite` (`r=+0.882`, 평균 편차 `3.62pp`), 가장 비슷한 쌍은 `Claude Haiku 5.5` vs `Google AI 개요` (`r=+0.958`).
4. **AI 인용 피드백 루프:** 10개 업종 전체에서 `blog.naver.com` (`11,010건`, 10/10) 다음으로 `genrank.com` 자체도 전역 4위(`3,379건`, 10/10) 인용 출처입니다.

## v3.0 핵심 기능
- **실시간 6채널 원 단위 예산 배분기:** 업종·월 예산(`50~3,000만 원`)·타깃 AI 6종·기존 마케팅 습관 선택 즉시 **권장 예산표(합계 100.0%, 1원 오차 없음)**와 **월 낭비 추정액(Total Variation Distance)** 산출
- **결과 이후 4대 실무 액션:**
  1. `기획서 다운로드 (.md)` — 보고서용 1페이지 요약 브리프
  2. `예산표 저장 (.csv)` — 엑셀·구글시트용 UTF-8 BOM CSV
  3. `시뮬레이션 링크 복사` — `?cat=&budget=&models=&habit=` URL 상태 복원
  4. `이번 주 기준안 저장` — `localStorage` 기반 재방문 시 지난주/기준안 대비 차이 표시
- **정적 SEO 14페이지:** 메인 계산기 + `/categories/<key>/` 10개 업종 페이지(업종별 300만 원 기본 배분표 포함) + `/brands/<slug>/` 3개 기업 19종 크롤러 실측 페이지 + `og-image.png` (`1200×630`) + `sitemap.xml`
- **더미 주소 0건 · 명확한 장애/빈 상태 처리:** `robots.txt` 도우미는 사용자 직접 입력 또는 실측 기업 버튼 클릭 시에만 생성하며, 빈 검색 결과·느린 응답·API/네트워크 오류 시 안내 배너와 `다시 시도`/`초기화` 버튼을 제공합니다.

## 호출하는 GenRank.com API v2 경로 (전체 목록)

| 메서드 및 경로 | 용도 | 인증 |
| --- | --- | --- |
| `GET /api/v2/runs?language=ko&weeks=4` | 최신 주간 측정 실행 상태 확인 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/models?language=ko` | 한국어 측정 AI 패널 목록·가중치 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/sources?language=ko&scope=all&limit=40` | 인덱스 전체 인용 출처·전역 HHI·모델별 채널 DNA | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories?language=ko&limit=250` | 카테고리 탐색 및 핵심 10종 선정 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/matrix?language=ko&limit=12` | 카테고리별 4주 언급 수/시도 수 매트릭스 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/citations?language=ko&limit=20&urls=2` | 카테고리별 출처 유형·상위 인용 도메인·HHI | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/history?language=ko` | 카테고리별 주간 순위 추이 및 변동성 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/entities/{id}/overview?language=ko` | 대표 브랜드 공식 사이트·19종 AI 크롤러 개방 상태 | Bearer (`GENRANK_API_KEY`) |

> **보안 원칙:** 정적 프론트엔드·HTML·JSON에는 API 키를 **절대 포함하지 않습니다.** 수집 스크립트(`scripts/fetch_snapshot.py`)에서만 환경변수(`GENRANK_API_KEY`) 또는 GitHub Actions Secrets로 호출합니다.

## 로컬 빌드 · 테스트 · 실행
```bash
# 1. 스냅샷 갱신 (GENRANK_API_KEY 필요)
python scripts/fetch_snapshot.py

# 2. v3.0 정적 멀티 페이지 + og-image.png + sitemap.xml 생성
python scripts/build_site.py

# 3. 단위·정적·보안·수학·더미주소 0건 검증 테스트
python -m unittest discover -s tests -v
```
