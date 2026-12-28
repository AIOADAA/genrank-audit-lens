# 둘에게 물어봐 · Ask-Two-AIs (GenRank v6.0)

**병원 예약·해외여행·가전 결제 1분 전, 방금 물어본 AI 하나만 믿어도 될까?**

한국어 AI 6종의 실측 추천 데이터(**70,946건 인용 출처 · 10개 분야 · 출처: [GenRank.com](https://www.genrank.com)**)를 분석해, **내가 방금 물어본 AI와 수학적으로 가장 정반대인 짝꿍 AI를 즉시 매칭하고 교차질문·재검증 캘린더(`.ics`) 알림까지 연결**해 주는 소비자 의사결정 안전장치입니다.

- **라이브 서비스:** https://aioadaa.github.io/genrank-audit-lens/
- **데이터 출처:** **[GenRank.com](https://www.genrank.com)** (`API v2` · `2026-12-20` 주간 한국어 인덱스 · 질문 2,938개)
- **제작:** Dohyeon Kim (`AIOADAA`, 조선대학교 정보보안전공)

## 핵심 실측 근거 (출처: GenRank.com)
- **6/10 분야에서 1위 추천이 갈림:** 해외여행지(`일본` 3 vs `베트남` 3), 병원(`서울대` 1 vs `서울아산` 5), 집·가전(`이케아` 4 vs `다이소` 1 vs `LG전자` 1), 반려견(4파전), 축제(3파전), 조직(4파전)
- **1위 추천 합의율 60.0%:** 10개 분야 150쌍 중 60쌍(40%)에서 1위 브랜드가 엇갈립니다.
- **33.2배 포털 의존도 격차:** `네이버 AI 브리핑` 포털 비중 **43.2%** (`5,701/13,183건`) vs `GPT-6 Luna` **1.3%** (`127/9,952건`) · `Claude Haiku 5.5` **4.6%** (`534/11,620건`, 9.4배)
- **AI 인용 피드백 루프:** `blog.naver.com` (`11,010건`, 10/10) 다음으로 `genrank.com` 자체도 전역 4위(`3,379건`, 10/10)

## v6.0 주요 기능

- **10초 AI 편향 영수증**: 상황과 AI를 고르면 언급률 1위가 다른 AI 수와 대안을 보여 줍니다. 포털 의존도는 해당 분야에서 선택한 AI의 전체 답변 중 포털을 인용한 답변 비율입니다. 영수증을 1080×1080 PNG로 저장하거나 교차질문을 복사할 수 있습니다.
1. **2탭 AI 교차검증 처방기:** 결제 직전 분야 + 방금 쓴 AI 선택 즉시 **상관계수 `r`가 가장 낮은 짝꿍 AI**와 **맞춤 반론 교차질문 프롬프트** 생성
2. **두 AI 답변 차이 비교 워크벤치 (`#diff-workbench`):** 직접 붙여넣은 두 AI 답변의 공통 키워드·숫자/금액·도메인 차이를 즉시 분리하고 **`1080×1080` Canvas PNG 비교 카드** 저장
3. **도메인 인용 에코체임버 지수 (파생 분석):** 전역 상위 도메인 인용 벡터의 **쌍별 코사인 유사도**로 같은 출처를 겹쳐 읽는 AI 쌍과 독립 출처 AI 쌍을 수치로 입증
4. **외부 실행 4종:** `짝꿍 AI 바로 열기(복사+새창)` · **`다음 주 재검증 캘린더(.ics)`** · **`가족·친구 공유(Web Share API)`** · **`4단계 체크리스트(localStorage)`**
5. **14개 사전 렌더링 SEO 페이지:** 모든 페이지(메인 + 10개 업종 + 3개 기업 크롤러 실측)마다 고유 `<meta name="description">`, `<link rel="canonical">`, `og:title`/`og:description`/`og:image`, 인라인 GenRank 원본 딥링크 및 측정 주 표기
6. **주간 자동 갱신 스케줄 (`.github/workflows/weekly-refresh.yml`):** 매주 월요일 `03:00 UTC (12:00 KST)` `cron: "0 3 * * 1"` 자동 스냅샷 갱신 → 정적 페이지 재빌드 → 단위 테스트 검증 (시크릿 미설정 시 커밋된 스냅샷으로 안전 재빌드)
7. **명확한 3가지 안정성 상태 UI:**
   - **빈 결과:** 검색어 일치 0건 시 `#split-empty` 안내 + `검색 초기화`
   - **느린 응답:** 갱신 지연 또는 `최신 데이터 다시 확인` 클릭 시 `#snapshot-loading-banner` 표시
   - **API/네트워크 오류:** 갱신 실패 시 `#snapshot-error-banner` + 검증된 오프라인 인덱스 폴백 + `다시 시도`

## 실제 렌더링 미리보기 (Desktop · Mobile 390×844)
- 에디토리얼 페이퍼 팔레트(`border-left` 색 띠·보라 그라데이션·이모지 아이콘 미사용), 1px 헤어라인 프레임, 모바일 반응형 테이블 스크롤 적용

| Desktop (`1280×800`) | Mobile (`390×844`) |
| --- | --- |
| ![Ask-Two-AIs Desktop](docs/preview_desktop.png) | ![Ask-Two-AIs Mobile](docs/preview_mobile.png) |

## 호출하는 GenRank.com API v2 경로 (전체 목록)

| 메서드 및 경로 | 용도 | 인증 |
| --- | --- | --- |
| `GET /api/v2/runs?language=ko&weeks=4` | 최신 주간 측정 실행 상태 확인 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/models?language=ko` | 한국어 측정 AI 패널 목록 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/sources?language=ko&scope=all&limit=40` | 전역 인용 출처·모델별 출처 식단 DNA | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories?language=ko&limit=250` | 카테고리 탐색 및 핵심 10종 선정 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/matrix?language=ko&limit=12` | 분야별 4주 언급 수/시도 수 매트릭스 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/citations?language=ko&limit=20&urls=2` | 분야별 출처 유형·상위 인용 도메인·HHI | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/categories/{key}/history?language=ko` | 주간 순위 추이 및 변동성 | Bearer (`GENRANK_API_KEY`) |
| `GET /api/v2/entities/{id}/overview?language=ko` | 대표 기업 19종 AI 크롤러 개방 상태 | Bearer (`GENRANK_API_KEY`) |

> **보안 원칙:** 정적 앱과 저장소에는 API 키가 **절대 포함되지 않습니다.** 수집은 `scripts/fetch_snapshot.py`에서만 `GENRANK_API_KEY` 환경변수로 수행합니다.

## 로컬 빌드 · 테스트
```bash
python scripts/fetch_snapshot.py
python scripts/build_site.py
python -m unittest discover -s tests -v
```
