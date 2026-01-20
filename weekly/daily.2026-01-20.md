# Daily Idea Log (2026-01-20)

## 1. Discovery (Ideas)

1.  **플레이 스타일 태그 상세 툴팁 (Detailed Playstyle Tooltip)**
    -   **적용 위치**: `SummonerDetail` 페이지의 태그 칩(Chip)
    -   **문제 해결**: 사용자는 시스템이 왜 특정 태그(예: "초반 주도형")를 부여했는지 구체적인 근거(데이터)를 알 수 없음.
    -   **가치**: 분석의 '설명 가능성(Explainability)'을 강화하여 신뢰도를 높이고, 단순 텍스트보다 깊이 있는 데이터를 제공함.

2.  **팀 빌더 역할 고정 기능 (Team Builder Role Lock)**
    -   **적용 위치**: `TeamBuilder` 페이지
    -   **문제 해결**: AI가 유저의 주 포지션이 아닌 역할을 추천할 때가 있어, 실제 친구들과의 파티 구성 시 실용성이 떨어짐.
    -   **가치**: 실제 사용 시나리오(5인큐)에서의 UX를 개선하고 AI 추천의 정확도를 보조함.

3.  **소환사 1:1 비교 분석 (Summoner Comparison)**
    -   **적용 위치**: 신규 페이지 또는 모달
    -   **문제 해결**: 두 소환사의 지표를 탭을 오가며 비교하기 어려움. 레이더 차트를 겹쳐서 보여주는 기능 필요.
    -   **가치**: 데이터 시각화 역량을 보여주는 좋은 포트폴리오 기능이며, 경쟁 심리를 자극함.

4.  **매치 상세 OP Score 시각화 (Match Detail Viz)**
    -   **적용 위치**: `SummonerDetail`의 매치 상세 모달
    -   **문제 해결**: OP Score가 테이블 내 숫자로만 존재하여, 해당 매치의 'Carry' 라인이 어디인지 한눈에 파악하기 힘듦.
    -   **가치**: 숫자를 그래프로 치환하여 정보 습득 속도를 높임 (UX Clarity).

5.  **최근 5경기 지표 트렌드 (Recent Performance Trend)**
    -   **적용 위치**: `SummonerDetail` 상단
    -   **문제 해결**: 평균 점수(Role Score)는 최근의 상승/하락세를 반영하지 못함.
    -   **가치**: 사용자의 현재 폼(Form)을 보여주어 분석의 깊이를 더함.

## 2. Triage

-   **Selection**: **플레이 스타일 태그 상세 툴팁 (Idea 1)**
-   **Reasoning**:
    -   **Explainability**: 이 프로젝트의 핵심 차별점인 'Tag 시스템'의 근거를 노출함으로써 가장 적은 비용으로 가장 큰 신뢰도 상승 효과를 기대할 수 있음.
    -   **Feasibility**: Backend에서 이미 계산하고 있는 `DimensionScores`를 API 응답에 포함시키기만 하면 되므로 구현 난이도가 낮음.
    -   **Portfolio**: "데이터 기반의 근거 있는 분석"이라는 점을 강조하기 좋음.
-   **Why others not selected**:
    -   *Role Lock*: AI 프롬프트 수정이 필요하며, 현재 MockAIProvider 환경에서는 효과 검증이 어려울 수 있음.
    -   *Comparison*: 별도 페이지 작업 등 Frontend 공수가 큼.
    -   *Trend/Viz*: 좋으나 태그 시스템의 고도화가 이 프로젝트의 아이덴티티에 더 부합함.

## 3. Spec Draft

### Feature: 플레이 스타일 태그 상세 근거 노출
### Problem Statement
사용자는 자신의 플레이 스타일 태그가 어떤 구체적인 지표(예: 초반 킬 관여율, 분당 CS 등)에 의해 결정되었는지 알 수 없어 분석 결과를 100% 신뢰하기 어렵다.

### MVP Scope
-   **Backend**: `playstyle_tags.py`에서 태그 선정 시, 해당 태그의 `weights`에 해당하는 실제 점수(Score)들을 태그 객체에 포함하여 반환.
-   **Frontend**: `SummonerDetail`에서 태그에 마우스 호버 시, 기여도가 높은 상위 3개 지표와 그 점수를 툴팁으로 표시.

### Optional Scope
-   지표 점수와 함께 해당 태그의 기준치(Threshold)도 표시하여 얼마나 여유 있게 달성했는지 보여줌.

### Acceptance Criteria
1.  API 응답(`PlaystyleTagSnapshot`)의 `tags` 리스트 내 각 항목에 `contributing_scores` (혹은 유사 필드)가 포함되어야 한다.
2.  Frontend에서 태그 호버 시 Tooltip이 나타나야 한다.
3.  Tooltip에는 해당 태그 결정에 영향을 준 주요 지표명(한글)과 수치(소수점 2자리)가 표시되어야 한다.

## 4. Backlog Draft

### Title
`[Daily][2026-01-20] 플레이 스타일 태그 상세 근거 데이터 추가 및 툴팁 구현`

### Task Breakdown
-   **Backend**: `backend/core_api/playstyle_tags.py` 수정
    -   `evaluate_tags_for_role` 함수가 태그 ID 뿐만 아니라 기여 지표(`weights` 키와 실제 값)를 포함한 딕셔너리를 반환하도록 변경.
-   **Frontend**: `frontend/src/pages/SummonerDetail.tsx` 수정
    -   MUI `Tooltip` 컴포넌트 적용.
    -   태그 데이터 구조 변경에 따른 타입 정의(`PlaystyleTag` interface) 업데이트.
-   **Docs**: 없음.

## 5. Docs / Notes

### README Update Recommendation
-   (Update needed later) 기능 구현 후 "Features - Playstyle Analysis" 섹션에 "Detailed metrics breakdown per tag" 내용 추가 권장.

### Questions to Explore
1.  `DimensionScores`의 각 필드명(예: `earlyAggro`)을 프론트엔드에서 보여줄 때 사용할 한글 매핑 테이블은 어디서 관리할 것인가? (현재는 `playstyle_tags.py` 내부에 로직이 숨어있음, 상수로 추출 필요)
2.  모바일 환경에서 Tooltip 터치 UX는 어떻게 처리할 것인가?
3.  태그가 많을 경우 데이터 페이로드 크기가 문제가 되지 않는가? (현재는 텍스트만 보내므로 문제없을 것으로 판단)
