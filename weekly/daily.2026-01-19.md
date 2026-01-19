# Daily Idea Log (2026-01-19)

## 1. Discovery (Ideas)

### 1. 플레이 스타일 태그 상세 분석 (Tag Explainer)
- **적용 위치**: `SummonerDetail` 페이지 > 플레이 스타일 태그 영역
- **문제**: 유저는 자신에게 부여된 "초반 주도형" 같은 태그가 구체적으로 어떤 게임 내 행동이나 지표(킬 관여율, 라인전 골드 차이 등)에 의해 결정되었는지 알 수 없음.
- **가치**: 분석 결과의 근거를 투명하게 제공(Explainability)하여 서비스 신뢰도를 높이고, 유저가 구체적으로 어떤 플레이를 강화했는지 이해하게 도움.

### 2. 팀 빌더 시너지 매트릭스 (Synergy Matrix)
- **적용 위치**: `TeamBuilder` 페이지
- **문제**: 5명의 소환사를 선택했을 때, 전체 조합의 AI 평가는 나오지만 개별 팀원 간의 구체적인 호흡(예: 정글-미드 시너지)이 좋은지 나쁜지 시각적으로 파악하기 어려움.
- **가치**: AI 추천 이전에 유저가 직관적으로 팀 구성의 강점과 약점을 파악할 수 있도록 UX 명확성(UX Clarity) 제공.

### 3. 매치 리스트 하이라이트/MVP 배지
- **적용 위치**: `SummonerDetail` 페이지 > Recent Matches
- **문제**: 승/패 여부만 색상으로 구분되어 있어, 패배했지만 잘한 판(ACE)이나 압도적으로 캐리한 판(MVP)을 리스트에서 한눈에 찾기 어려움.
- **가치**: 유저의 성취감을 고취시키고, 분석하고 싶은 주요 매치를 빠르게 탐색할 수 있게 함.

### 4. 소환사 1:1 정밀 비교 (Head-to-Head)
- **적용 위치**: 신규 페이지 또는 모달 (Compare)
- **문제**: 친구나 라이벌과 나의 실력을 비교할 때, 단순히 티어나 승률만으로는 구체적인 플레이 스타일 차이(공격성 vs 안정성 등)를 알 수 없음.
- **가치**: 단순 조회를 넘어 '비교와 경쟁'이라는 재미 요소를 더하고, 육각형 그래프 오버레이 등을 통해 깊이 있는 인사이트(Insight Depth) 제공.

### 5. 챔피언 숙련도 및 역할군 풀 분석
- **적용 위치**: `SummonerDetail` 페이지
- **문제**: 유저가 탑 라인에서 탱커를 잘하는지, 칼챔(Fighter)을 잘하는지 등 챔피언 풀의 특성을 파악하기 위해 전적을 일일이 훑어봐야 함.
- **가치**: 팀 구성 시 '조합 밸런스'를 맞추기 위한 핵심 정보 제공.

---

## 2. Triage

- **Selection**: **플레이 스타일 태그 상세 분석 (Tag Explainer)**
- **Reasoning**:
  - **Explainability(설명력)**: 현재 백엔드(`playstyle_tags.py`)에는 가중치와 임계값 등 정교한 로직이 존재하지만, 프론트엔드에서는 단순 텍스트 태그만 노출되어 정보의 비대칭이 큼. 이를 해소하는 것이 프로젝트의 핵심 가치인 'AI/데이터 분석'의 설득력을 높이는 가장 효율적인 방법임.
  - **Feasibility(실현 가능성)**: 데이터가 이미 계산 과정에 존재하므로, 대규모 인프라 변경 없이 API 응답 구조 개선과 프론트엔드 Tooltip 추가만으로 구현 가능.
  - 다른 아이디어(시너지 매트릭스, 1:1 비교)는 신규 UI/로직 개발 비용이 상대적으로 높음.

---

## 3. Spec Draft (Top 1)

### Feature Name
플레이 스타일 태그 상세 정보(Tooltip) 기능

### Problem Statement
유저는 태그가 부여된 구체적인 이유(점수, 기여 지표)를 알지 못해 분석 결과를 100% 신뢰하거나 활용하기 어렵다.

### MVP Scope
- **Backend**:
  - 태그 계산 로직(`evaluate_tags_for_role`) 수정: 태그 ID 외에 `score`(획득 점수), `threshold`(기준 점수), `key_factors`(주요 기여 지표명 및 가중치) 반환.
  - DB(`SummonerPlaystyleTag`) JSON 구조에 위 상세 정보 포함하여 저장.
- **Frontend**:
  - 태그 칩(Chip) 컴포넌트에 `Tooltip` 적용.
  - Hover 시 "점수: 0.85 (기준 0.75)", "주요 요인: 초반 교전, 라인전 리드" 등의 정보 표시.

### Optional Scope
- 태그 점수에 따른 시각적 강조(예: 기준 점수를 훨씬 상회하면 금색 테두리 표시).
- 주요 요인별 구체적 수치(예: "초반 교전 지표가 상위 5%입니다") 표시 (데이터 확보 필요하므로 후순위).

### Acceptance Criteria
1. 태그 API 응답에 `meta: { score: number, threshold: number, factors: string[] }` 형태의 데이터가 포함되어야 한다.
2. `SummonerDetail` 페이지에서 태그에 마우스를 올리면 Tooltip이 즉시 표시되어야 한다.
3. Tooltip 내용에 획득 점수와 기준 점수가 명시되어야 한다.

---

## 4. Backlog Draft

### Suggested GitHub Issue Title
`[Daily][2026-01-19] Implement Playstyle Tag Detail Tooltips`

### Task Breakdown
1. **Backend**: `backend/core_api/playstyle_tags.py` 수정
   - `evaluate_tags_for_role` 함수 리턴 타입 변경 (메타데이터 포함).
   - `compute_playstyle_tags_for_summoner` 함수에서 메타데이터 집계 로직 추가.
2. **Backend**: `backend/shared/database.py` (변경 불필요하나 데이터 구조 확인)
   - JSON 컬럼 스키마 호환성 확인 (Migration 불필요).
3. **Frontend**: `frontend/src/api.ts`
   - `PlaystyleTag` 인터페이스에 상세 정보 필드 추가.
4. **Frontend**: `frontend/src/pages/SummonerDetail.tsx`
   - MUI `Tooltip` 컴포넌트 추가 및 렌더링 로직 구현.

---

## 5. Docs / Notes

### Suggested README Update
- `Features` 섹션 내 `Playstyle Analysis` 항목 업데이트:
  - "Rule-based tagging system with **transparent scoring insights** (score details available on hover)."

### Questions / Uncertainties
1. 태그 상세 정보 텍스트(예: "초반 교전")를 백엔드에서 다국어 처리할 것인가, 프론트에서 매핑할 것인가? (일단 백엔드 `label_ko` 활용)
2. 기존에 저장된 태그 데이터(Legacy Data)는 상세 정보가 없을 텐데, 프론트엔드에서 어떻게 예외 처리할 것인가? (상세 정보 없으면 Tooltip 미표시)
3. 모바일 터치 환경에서의 Tooltip 동작 방식 확인 필요 (Click to show 등).
