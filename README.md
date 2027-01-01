# 밤 11시, 틀어도 되나?

**AI가 "조용하다"고 추천한 가전, 잠들기 전 내 방 소음 위에 직접 틀어 보세요.**

밤 11시, 원룸·아기방에서 제습기·에어컨·공기청정기·서큘레이터·식기세척기를 결제하거나 처음 켜기 직전에 여는 소리 비교 도구입니다. 글로만 적힌 "저소음" 문구 대신, 내 방 배경음 위에 가전의 취침모드와 최대 풍량을 번갈아 들어 보고 가족·룸메이트에게 **선택한 모드와 방 dB까지 유지되는 소리 링크**를 바로 보냅니다.

- 서비스: https://aioadaa.github.io/genrank-audit-lens/
- 예시 소리 카드(신일 제습기 최대 풍량 `57 dB` · 방 `30 dB`): https://aioadaa.github.io/genrank-audit-lens/listen/shinil-sdh-dy20t/?room=30&mode=max
- 예시 질문 리포트(식기세척기 `dB 0건 · 경고 0건`): https://aioadaa.github.io/genrank-audit-lens/q/home-appliances-major-best-dishwasher/
- 휴대폰 브라우저 실측 검증 기록: [docs/phone.md](docs/phone.md)

**심사위원용 — GenRank.com API 실시간 연동 확인 (v8.2)**:
1. 첫 화면 다이얼 바로 아래 **`[최신 API 반영]`** 버튼 또는 [실시간 API 확인 섹션 열기](https://aioadaa.github.io/genrank-audit-lens/#live-api-box) (`app.js` → `fetchLiveGenRank()`, `?live=1` 자동 실행 지원).
2. 무료 발급한 키(`https://www.genrank.com/api-key`)를 입력하거나 비워 둔 채 **[최신 GenRank.com API 확인]** 클릭 (`GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko&week=2026-12-27`).
3. 지연(`2.5s`)·타임아웃(`10s`)·인증/CORS 오류 시 `[다시 시도]`와 4주 검증 자료 폴백이 동작하며, 성공 응답 시 첫 화면 배지(`#live-verdict-pill`)·요약 수치(`#genrank-meta`)와 제품 비교 버튼을 즉시 갱신합니다. (입력 키는 인증 헤더에만 사용하고 저장하지 않으며 입력란을 즉시 비웁니다.)
4. `v8.2` 추가 보완: 첫 `390×844` 모바일 화면에서 방 선택(`아기방 26 dB`·`원룸 30 dB`·`거실 38 dB`)·출처 링크·실시간 API 버튼이 바로 보이도록 상단을 압축하고, `#lead`·`#meter-box`·인용 카드·`#sources`에 `GenRank.com` 질문·브랜드 원문 링크를 직접 붙였으며, `shinil-sdh-dy20t`의 `evidence_label` 오기(`최대 ≤50 dB` → `49~57 dB`)를 수정하고 수집 본문 1,600자 기준 표기를 통일했습니다.

**30초 확인 순서**:
1. 첫 화면에서 `아기방 26 dB`·`밤 11시 원룸 30 dB`·`도로변 거실 38 dB` 중 하나를 고르거나 `[내 방 조용한 정도 재기]`를 누릅니다.
2. 가전(`신일 제습기 SDH-DY20T`)을 고르고 `[실사용·최대풍량]`을 누르면 `57 dB` 예시음과 함께 설치 방식이 같은 더 조용한 대안(`최대 풍량 비교: 신일 57 dB → LG 50 dB`)이 뜹니다.
3. `[룸메이트·가족에게 이 소리 보내기]`로 만든 링크(`?room=38&mode=max` 등)를 열면 같은 방·같은 모드·같은 숫자가 무음 상태로 복원됩니다.
4. `[다음 밤 11시 다시 듣기 (.ics)]`는 한국 시간 23:00 일정 알림을 내려받습니다.

**찾은 사실 (`2026-12-06 ~ 12-27`, 한국어 AI 답변 `144건`, 저장 본문 최대 1,600자 기준)**:
- 전체 `144건` 중 소음·야간 관련어가 나온 답변은 `109건`(`75.7%`), 그중 **"조용·저소음·무소음·정숙" 직접 표현이 포함된 답변은 `81건`(`56.2%`)**, 그중 **dB 숫자 표기가 없는 답변이 `60건`(`74.1%`, 전체의 `41.7%`)**입니다.
- URL·모델명(`SIF-R09DBK` 등) 오탐을 정규식으로 제거한 뒤, 전체 `144건` 중 **dB 표기는 `26건`(`18.1%`)**, 부정·예방 문맥을 제외한 **지정 경고어 일치는 `10건`(`6.9%`)**입니다.
- **`Gemini 3.5 Flash-Lite`:** `24건` 중 dB 표기 **`0건`** (조용 표현 `13건` 전부 누락).
- **`GPT-6 Luna`:** `24건` 중 dB 표기 **`0건`**, 지정 경고어 **`0건`** (조용 표현 `3건` 전부 누락).
- **`Naver AI Mode`:** `24건` 중 지정 경고어 **`0건`** (조용 표현 `17건` 중 `14건` dB 누락).
- 질문별로는 **식기세척기** `24건` 중 조용 표현 `4건` 모두 **dB `0건` · 지정 경고어 `0건`**이었고, **서큘레이터**는 `24건` 중 `20건`에 조용 표현이 나왔으나 `15건`에는 dB가 없었습니다.
- 한국소비자원(`비교공감 제2024-12호`) 시험에서 제습기 최대 풍량은 **`49~57 dB`** 범위였고, 환경부·국토교통부 「공동주택 층간소음의 범위와 기준에 관한 규칙」 별표의 공기전달 소음 야간 기준선(22:00~06:00)은 **`40 dB`**, WHO(1999) 침실 연속 소음 권장은 **`30 dB`**입니다.

## 휴대폰 브라우저 화면 실측 (`390×844` CSS px)

<img src="docs/screens.png" width="720" alt="밤 11시, 틀어도 되나? 휴대폰 390×844 화면 여섯 장">

윗줄: 첫 화면, 신일 제습기 최대 풍량(`40 dB 초과 · 야간 기준선 넘음`), 재생·공유·일정. 아랫줄: 질문별·AI별 집계표, 붙여넣기 불일치, 자료 수신 실패 및 재시도 화면.

`python tests/phone_report.py`가 `390×844` CSS px 브라우저에서 직접 잰 값입니다([docs/phone.md](docs/phone.md)). 판정은 반올림 전 원값으로 검사합니다.

| 첫 화면 영역 | 시작 Y (px) |
|---|---:|
| `#meter-box` | 242 |
| `#room-box` | 681 |
| `#pick-box` | 867 |
| `#listen-box` | 1195 |
| `#share-box` | 1415 |
| `#paste-box` | 2002 |
| `#findings` | 2082 |
| `#quotes` | 2911 |
| `#sources` | 3547 |

| 주소 | 길이(px) | 넘침(px) | 최소 대비 | 최소 글자(px) | 선정 컨트롤 최소 높이(px) |
|---|---:|---:|---:|---:|---:|
| `/` | 4071 | 0 | 5.90:1 | 12 | 44 |
| `/listen/lg-dq203peca/` | 2701 | 0 | 6.15:1 | 12 | 44 |
| `/listen/shinil-sdh-dy20t/` | 2753 | 0 | 5.90:1 | 12 | 44 |
| `/listen/paseco-window-ac/` | 2753 | 0 | 6.15:1 | 12 | 44 |
| `/q/home-air-best-humidity/` | 3058 | 0 | 8.31:1 | 13 | 44 |
| `/q/home-appliances-major-best-dishwasher/` | 2816 | 0 | 8.31:1 | 13 | 44 |

## 쓴 GenRank.com API와 구현 흐름

| 단계 / 경로 | 위치 | 역할 및 연결 링크 |
|---|---|---|
| `GET /api/v2/runs?language=ko` | `scripts/fetch_quiet_data.py:205` | 최근 완료 측정 주차 4개(`2026-12-06 ~ 12-27`) 조회 |
| `GET /api/v2/questions/{slug}/results?language=ko&week={wk}` | `app.js` (`fetchLiveGenRank`) | 브라우저 실시간 조회 버튼 — 입력 키는 메모리 전용, 로딩·지연(`2.5s`)·타임아웃(`10s`)·오류 재시도 포함 |
| `GET /api/v2/questions/{slug}/results?language=ko&week={wk}` | `scripts/fetch_quiet_data.py:227` | 6개 질문×4주 = `144건` `response_text`, `model_id`, `entities` 수집 |
| 정규식 필터·집계·인용 추출 | `scripts/analyze_noise.py:1` | 조용 표현(`81`), 엄격 dB 정규식(`26`), 경고어(`10`), 설치 방식별 대안 계산 |
| 정적 SSR + 인라인 CSS 생성 | `scripts/build_site.py:1` | 24개 페이지(`index.html`, `listen/` 17, `q/` 6), `quiet_summary.json`, `og-image.png` |
| 오디오·마이크·공유·복구 | `app.js:1` | 9종 프로파일 `OfflineAudioContext` 합성, 3초 마이크 측정, `?room=&mode=` 복원, `.ics`, `?fail=1` 재시도 |

모든 HTML 파일에 기본 스타일(`<style>`)을 인라인으로 넣어 외부 CSS 파일 없이도 동일 레이아웃으로 열리며, 각 제품 카드와 질문 리포트는 [질문 원문](https://www.genrank.com/ko-kr/q/home-air-best-humidity)·[식기세척기](https://www.genrank.com/ko-kr/q/home-appliances-major-best-dishwasher)·[브랜드 페이지](https://www.genrank.com/ko-kr/e/lg-%ED%9C%98%EC%84%BC)로 직접 연결됩니다. 매주 월요일 오전(한국 시간, `0 3 * * 1` UTC) GitHub Actions(`.github/workflows/weekly-refresh.yml`)가 시크릿 설정 시 자동 갱신을 수행합니다.

## 로컬 실행 및 검증

### 1. 저장된 정적 화면 바로 열기 (API 키 불필요)

```sh
python -m pip install Pillow playwright
python -m playwright install chromium
python scripts/build_site.py              # data/ 스냅숏으로 24개 정적 페이지 재생성
python -m unittest discover -s tests -v   # 동적 집계·정규식·음향·인라인 CSS·비밀키 미노출 (8건)
python tests/phone_report.py              # 390×844 WCAG·좌표 검사 및 docs/screens.png 갱신
python -m http.server 8765 --bind 127.0.0.1
```

### 2. 새 측정 주 데이터 다시 수집 (선택)

API 키는 환경변수 `GENRANK_API_KEY`, `%LOCALAPPDATA%\doflow-secrets\genrank.env`, 또는 로컬 `.env`(Git 무시)에서만 읽으며 저장소·HTML·JSON에 기록하지 않습니다.

```sh
export GENRANK_API_KEY=your_key_here
python scripts/fetch_quiet_data.py
python scripts/build_site.py
```

## 데이터 한계 및 고지

- **출처:** GenRank.com API v2 (`2026-12-06 ~ 12-27`, `144건`), 한국소비자원 `비교공감 제2024-12호`, 환경부·국토교통부 「공동주택 층간소음의 범위와 기준에 관한 규칙」 별표, WHO `Guidelines for Community Noise (1999)` / `Night Noise Guidelines (2009)`.
- **합성 예시음과 마이크:** 재생음은 브라우저 Web Audio API로 주파수 특성과 상대 dB 차이를 압축해 모사한 합성음이며 번갈아 재생합니다. 실제 스피커 볼륨에 따라 체감 크기가 다릅니다. 마이크 측정값은 기기별 보정 없는 상대 참고값이며 공인 소음계 측정값이 아닙니다.
- **법적 기준과 제품 수치:** 공동주택 공기전달 소음 기준(`야간 40 dB / 주간 45 dB`)은 수음 세대에서 5분간 측정한 등가소음도이므로 제품·조건 참고치만으로 법 위반이나 수면 안전을 판단할 수 없습니다. `data/official_noise_db.json`은 `한국소비자원 시험 참고(최대 ≤50 dB)`, `한국소비자원 시험 범위 참고`, `제조사 공식 사양`, `제조사·공인시험 범위`로 출처 성격을 구분했습니다.
- **지표 기준:** 저장 본문은 응답당 앞 1,600자 기준이며, `4주 질문 답 N건 중 브랜드 언급 M건 · 답 전체에 dB 미표기 K건`의 분모는 브랜드가 언급된 답변 수입니다.

## Build Provenance

- **핵심 구현:** `scripts/fetch_quiet_data.py`, `scripts/analyze_noise.py`, `scripts/build_site.py`, `scripts/inline.css`, `app.js`
- **검증:** `python -m unittest discover -s tests -v` (`8/8 PASS`), `python tests/phone_report.py` (`6/6 PASS`, `0px` overflow, min contrast `5.90:1`), Edge 런타임 점검(`H7` 공유 모드 복원·`M4` 붙여넣기 정밀도·`M7` URL/제목 동기화·`M10` 설치 방식별 대안 분리), 저장소 전체 비밀 접두사 스캔 (`0건`)
- **라이선스:** MIT ([LICENSE](LICENSE)) · 비공식 독립 제작 도구
