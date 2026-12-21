# GenRank AI Trust & Bias Lens

**GenRank.com API v2** 한국어 실측 데이터를 바탕으로 주요 AI 모델 간 추천 편차(**Model Divergence Index**)와 인용 출처 집중도(**Citation HHI**)를 분석하는 오픈소스 웹 애플리케이션입니다.

- 데이터 출처: **[GenRank.com](https://www.genrank.com)** (`API v2`, 주간 한국어 인덱스)
- 제작: Dohyeon Kim (`AIOADAA`, 조선대학교 정보보안전공)

## 핵심 기능
1. **Model Bias & Divergence Matrix** — 카테고리별 브랜드 × AI 표면 언급률 히트맵, `Spread(최대-최소 편차)` 정렬, 가장 의견이 갈리는 브랜드 자동 하이라이트
2. **Citation Ecosystem & HHI Trust Audit** — 도메인 점유율 기반 허핀달-허쉬만 지수(HHI) 집중도 측정 및 출처 유형별 비중 막대 차트
3. **Head-to-Head Brand Duel** — 카테고리 내 임의의 2개 브랜드를 선택해 AI 모델별 언급률을 1:1 대조
4. **Entity Site & AI Crawler Audit** — `/entities/{id}/overview` 실측 기반 대표 브랜드 웹·크롤러 상태 점검

## 보안 및 API 키 원칙
- 브라우저 정적 앱에는 API 키를 **절대 포함하지 않습니다**.
- 모든 API 호출은 `scripts/fetch_snapshot.py`에서만 `GENRANK_API_KEY` 환경변수(또는 로컬 `%LOCALAPPDATA%\doflow-secrets\genrank.env`)를 읽어 수행하고, 정제된 정적 `data/snapshot.json`만 생성합니다.

## 실행 방법
```bash
# 1. 데이터 스냅샷 갱신 (로컬에 GENRANK_API_KEY 필요)
python scripts/fetch_snapshot.py

# 2. 단위 테스트
python -m unittest discover -s tests -v

# 3. 로컬 웹 실행
python -m http.server 8765
# 브라우저에서 http://localhost:8765 열기
```
