# Daily Idea Log (2026-01-24)

## 1. Discovery (Ideas)

### 1. 플레이 스타일 지표 시각화 (Playstyle Dimensions Visualization)
- **위치**: 소환사 상세 페이지 (`SummonerDetail.tsx`)
- **문제**: 사용자는 `TOP_LANE_BULLY` 같은 태그를 받지만, 정확히 어떤 지표(초반 교전, 라인 주도권 등)가 높아서 이 태그를 받았는지 알 수 없음.
- **이유**: `backend/core_api/playstyle_tags.py`에서 이미 계산 중인 15가지 세부 지표(`DimensionScores`)를 시각화하여 분석의 투명성과 깊이를 제공해야 함.

### 2. 태그 설명 툴팁 (Tag Explainer Tooltip)
- **위치**: 소환사 상세 페이지 내 태그 칩
- **문제**: 태그의 의미와 획득 조건이 불명확함. "왜 내가 시야 사령관이지?"라는 질문에 답하지 못함.
- **이유**: 태그에 마우스를 올렸을 때 "최근 10게임 평균 시야 점수 1.5 이상 (내 점수: 1.8)"과 같은 구체적 근거를 제시하여 신뢰도 향상.

### 3. 최근 매치 퍼포먼스 트렌드 (Recent Match Performance Trend)
- **위치**: 소환사 상세 페이지 하단
- **문제**: 현재 리스트 형태의 매치 기록은 최근 실력 변화(상승세/하락세)를 한눈에 파악하기 어려움.
- **이유**: 최근 20게임의 KDA, 승률, 골드 획득량 변화를 선 그래프로 제공하여 현재 폼을 직관적으로 보여줌.

### 4. 챔피언 풀 스타일 클러스터링 (Champion Pool Style Clustering)
- **위치**: 소환사 상세 페이지
- **문제**: 많이 하는 챔피언 목록만으로는 플레이어의 성향(돌격형, 포킹형, 유틸형)을 종합적으로 파악하기 어려움.
- **이유**: 플레이한 챔피언들을 태그 기반으로 그룹화(예: "이니시 에이스 그룹", "안정적 파밍 그룹")하여 챔피언 폭의 특성을 시각화.

### 5. 태그 기반 듀오 파트너 추천 (Tag-based Duo Partner Recommendation)
- **위치**: 듀오 시너지 툴 (`DuoSynergyTool.tsx`)
- **문제**: 현재 단순 챔피언 조합 추천은 플레이어의 성향을 고려하지 않음.
- **이유**: "공격적 정글러"와 "로밍형 미드"처럼 플레이 스타일 태그 간의 시너지를 고려한 파트너 매칭 로직 도입.

## 2. Triage

- **Top 1 Feature**: **플레이 스타일 지표 시각화 (Playstyle Dimensions Visualization)**
- **선정 이유**:
  - **설명력(Explainability)**: 사용자가 가장 궁금해하는 "왜 내 플레이 스타일이 이런가?"에 대한 직접적인 해답을 제공.
  - **데이터 활용도**: 이미 백엔드에서 계산하고 버려지는(`DimensionScores`) 데이터를 활용하므로 구현 가성비가 매우 높음.
  - **시각적 임팩트**: 단순 텍스트 태그보다 육각형(Radar) 차트가 주는 시각적 정보 전달력이 월등함.
- **보류 이유**:
  - **태그 설명 툴팁**: 좋지만 시각화 차트가 더 상위 호환의 정보를 제공할 수 있음.
  - **트렌드 그래프**: 일반적인 전적 사이트에 흔한 기능이라 차별성이 낮음.
  - **듀오 파트너 추천**: 로직 검증 및 알고리즘 고도화가 필요하여 MVP 단계에서 다소 복잡함.

## 3. Spec Draft

### Feature Name
플레이 스타일 지표 레이더 차트 (Playstyle Dimension Radar Chart)

### Problem Statement
사용자는 `Playstyle Tag`를 통해 자신의 성향을 단편적으로만 알 수 있으며, 구체적으로 어떤 세부 지표(공격성, 안정성, 시야 등)가 높거나 낮은지 파악할 수 없다.

### MVP Scope
1. **Backend**:
   - `PlaystyleTagSnapshot` 모델 및 API 응답에 `dimension_scores` 필드 추가.
   - `compute_playstyle_tags_for_summoner` 함수가 `DimensionScores`를 평균내거나 주 포지션 기준으로 반환하도록 수정.
2. **Frontend**:
   - `recharts` 라이브러리를 사용하여 새로운 `PlaystyleRadarChart` 컴포넌트 개발.
   - 6가지 핵심 지표(Aggro, Risk(역수), Vision, Farm, Damage, Winrate) 또는 상위 지표 시각화.
   - 소환사 상세 페이지 태그 섹션 옆에 차트 배치.

### Optional Scope
- 각 지표별 마우스 오버 시 상세 설명 및 하위 지표(Advanced Scores) 표시.
- 티어 평균과의 비교 기능 (데이터 축적 후).

### Acceptance Criteria
1. `GET /playstyle/{summoner_name}` API 응답에 `dimension_scores` 객체가 포함되어야 한다.
2. 소환사 상세 페이지에 레이더 차트가 렌더링되어야 하며, 데이터가 없는 경우 빈 차트나 안내 메시지를 표시한다.
3. 차트의 축은 최소 5개 이상이어야 하며, 각 축의 값은 0~1 (또는 0~100) 사이로 정규화되어야 한다.
4. "태그 재계산" 버튼 클릭 시 차트 데이터도 함께 갱신되어야 한다.

## 4. Backlog Draft

### Title
[Daily][2026-01-24] 플레이 스타일 지표 시각화 구현

### Tasks
1. **Backend**: `DimensionScores` Pydantic 모델을 `PlaystyleTagSnapshot` 응답 스키마에 포함 및 DB/로직 연결.
2. **Backend**: 주 포지션 기준의 `DimensionScores` 계산 로직 수정 (단순 평균 or 주 포지션 우선).
3. **Frontend**: `PlaystyleRadarChart.tsx` 컴포넌트 구현 (Recharts 활용).
4. **Frontend**: `SummonerDetail.tsx`에 API 연동 및 차트 컴포넌트 배치.

## 5. Docs / Notes

### README Update
- **Section**: Features
- **Message**: "플레이 스타일 분석: 태그뿐만 아니라 공격성, 안정성 등 6각형 지표 차트를 통해 다각도로 분석 결과를 제공합니다."

### Questions
1. 15개의 세부 지표(`earlyAggro` 등)를 모두 보여줄 것인가, 6개 핵심 지표로 축소할 것인가? (MVP는 6개로 시작 권장)
2. `Risk` 지표는 낮을수록 좋은데(데스), 차트에서는 "안정성(Stability)"으로 치환하여 높을수록 좋게 표현하는 것이 직관적이지 않을까?
3. 모바일 뷰에서 차트와 태그 목록의 배치를 어떻게 할 것인가?
