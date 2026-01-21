# Daily Idea Log (2026-01-21)

## 1. Discovery (Ideas)

### 1. 플레이 스타일 태그 "Why" 툴팁 (Tag Explainability Tooltip)
- **위치**: `SummonerDetail` 페이지의 태그 목록 섹션
- **문제**: 사용자는 "초반 주도형"이라는 태그를 받았을 때, 구체적으로 어떤 지표(솔로킬, 15분 CS 등) 때문에 이 태그가 붙었는지 알 수 없음.
- **가치**: 분석의 투명성을 높이고 결과에 대한 신뢰도를 확보함. (Priority #2: Explainability)
- **적용**: 마우스 호버 시 "점수: 0.82 (기준: 0.7) / 주요 요인: 초반 솔로킬, 라인전 골드차이" 등을 표시.

### 2. 세부 지표(Dimension Score) 방사형 차트 확장 (Extended Radar Chart)
- **위치**: `SummonerDetail` 페이지 상단 차트
- **문제**: 현재 Role Score(0~100)만 보여주어, 구체적인 플레이 성향(공격성, 시야, 성장 등)의 밸런스를 한눈에 파악하기 어려움.
- **가치**: `DimensionScores`에 이미 계산된 15개 세부 지표를 시각화하여 더 깊이 있는 인사이트 제공.
- **적용**: "상세 보기" 버튼을 통해 Role Score 대신 Dimension Score(aggro, vision, farm 등)를 보여주는 레이더 차트로 전환.

### 3. 라인전 상성 별 AI 코칭 (Matchup Specific AI Analysis)
- **위치**: `MatchDetail` 모달 내부 혹은 AI 분석 탭
- **문제**: 현재 AI 분석은 소환사의 전반적인 통계에 기반하므로, 특정 챔피언 매치업(예: 가렌 vs 다리우스)에서의 구체적인 대처법이 부족함.
- **가치**: 사용자가 가장 궁금해하는 "이 매치업에서 내가 뭘 잘못했나?"를 해결해줌.
- **적용**: 매치 상세 정보(상대 라이너 챔피언, 아이템 트리)를 프롬프트에 포함하여 AI에게 구체적 피드백 요청.

### 4. 최근 5경기 요약 타임라인 (Recent 5 Games Timeline)
- **위치**: `SummonerDetail` 매치 리스트 상단
- **문제**: 매치 리스트를 일일이 스크롤해야 최근 흐름(연승/연패, KDA 변화)을 파악할 수 있음.
- **가치**: 소환사의 현재 폼(Form)을 직관적으로 보여주어 UX 편의성 증대.
- **적용**: 간단한 스파크라인(Sparkline) 차트로 최근 5~10경기의 승패 및 KDA 추이 시각화.

### 5. 티어 평균 대비 지표 비교 (Tier Average Comparison)
- **위치**: `SummonerDetail` 각 카드 섹션
- **문제**: 내 지표(예: 분당 CS 8.5)가 좋은 편인지 나쁜 편인지 절대값만으로는 판단하기 어려움.
- **가치**: 상대적인 위치를 알려주어 객관적인 실력 척도를 제공.
- **적용**: "브론즈/실버 평균" 데이터를 하드코딩된 상수로라도 제공하여 비교 그래프 표시.

---

## 2. Triage

### 선정: 1. 플레이 스타일 태그 "Why" 툴팁
- **선정 이유**:
  - **Explainability (설명 가능성)**: 현재 시스템은 복잡한 가중치(`playstyle_tags.py`)를 통해 태그를 부여하지만, 사용자에게는 결과만 "통보"하고 있음. "왜?"를 설명하는 것은 분석 서비스의 핵심 가치임.
  - **구현 용이성**: 백엔드 로직에 점수 반환 필드만 추가하고 프론트엔드에 Tooltip만 달면 되므로 MVP 스코프로 매우 적절함.
  - **즉각적인 UX 개선**: 별도의 페이지 이동 없이 마우스 오버만으로 정보 습득 가능.

- **보류된 아이디어들**:
  - **세부 지표 차트**: 차트 라이브러리 핸들링 공수가 큼. 툴팁 구현 후 연계하여 진행하면 좋음.
  - **매치업 AI 코칭**: MockAIProvider 환경에서는 프롬프트 튜닝의 효과를 검증하기 어려움.
  - **평균 비교**: 비교군 데이터(티어별 평균)를 수집하거나 정의하는 선행 작업이 필요함.

---

## 3. Spec Draft

### Feature: Playstyle Tag Explainability (태그 상세 분석 툴팁)

#### Problem Statement
사용자는 자신의 플레이 스타일 태그가 어떤 근거로 부여되었는지 알 수 없어, 분석 결과에 대한 신뢰도와 흥미가 떨어진다.

#### MVP Scope
1. **Backend**:
   - `evaluate_tags_for_role` 함수가 단순 태그 ID/Label 외에 `score`(계산된 점수), `threshold`(커트라인), `contributing_factors`(상위 가중치 2~3개 항목)를 함께 반환하도록 수정.
   - `SummonerPlaystyleTag` 저장 시 확장된 데이터 구조를 유지.
2. **Frontend**:
   - 태그 칩(Chip) 컴포넌트에 `Tooltip` 적용.
   - 툴팁 내용: "점수: 0.85 / 0.70", "주요 요인: 초반 킬 관여(50%), 라인전 리드(30%)" 형식으로 텍스트 표시.

#### Optional Scope (Nice to have)
- 점수 바(Progress Bar)를 툴팁 내에 시각적으로 표시.
- "거의 달성할 뻔한 태그" (점수가 0.05 차이로 미달된 태그) 추천.

#### Acceptance Criteria
- [ ] 태그 위에 마우스를 올리면 툴팁이 떠야 한다.
- [ ] 툴팁에는 해당 태그의 **획득 점수**와 **기준 점수(Threshold)**가 표시되어야 한다.
- [ ] 툴팁에는 해당 태그 획득에 기여한 **상위 2개 지표(Weights)**의 이름이 한글로 표시되어야 한다. (예: `earlyAggro` -> "초반 교전")

---

## 4. Backlog Draft

### [Daily][2026-01-21] 태그 설명력 강화 (Explainability)

#### Tasks
1. **[Backend] 태그 평가 로직 반환값 확장**
   - `playstyle_tags.py`의 `evaluate_tags_for_role` 수정.
   - `score`, `threshold`, `weights` 정보를 결과 딕셔너리에 포함.
2. **[Frontend] TagTooltip 컴포넌트 구현**
   - MUI `Tooltip`을 활용하여 태그 상세 정보를 보여주는 래퍼 컴포넌트 작성.
   - 영문 지표 키(`earlyAggro` 등)를 한글(`초반 교전`)로 매핑하는 유틸리티 추가.
3. **[Frontend] SummonerDetail 연동**
   - 기존 단순 텍스트 렌더링을 `TagTooltip` 컴포넌트로 교체.

---

## 5. Docs / Notes

### README Updates
- **Features 섹션**: "투명한 분석 로직(Explainable Metrics)" 항목 추가.

### Questions & Uncertainties
- 태그 가중치(`weights`)가 너무 많은 경우(3개 이상) 툴팁이 복잡해지지 않을까? -> 상위 2개만 보여주기로 결정.
- DB에 저장된 기존 태그 데이터(JSON)와의 하위 호환성? -> 버전(`v1`) 필드가 있으나, 데이터 구조가 바뀌므로 기존 데이터는 덮어쓰거나(재계산) 마이그레이션이 필요함. (MVP에서는 재계산 버튼으로 해결)
