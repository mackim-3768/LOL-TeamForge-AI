# Daily Idea Log: 2026-01-23

## 1. Discovery (Ideas)

### 1. 플레이 스타일 태그 상세 설명 (Playstyle Tag Explainability)
- **Where**: 소환사 상세 페이지 > 플레이 스타일 태그 섹션
- **Problem**: 사용자는 자신에게 부여된 태그(예: "초반 주도형", "시야 사령관")가 어떤 구체적인 데이터나 기준에 의해 선정되었는지 알 수 없다.
- **Why**: 정교하게 계산된 백엔드 로직(가중치, 임계값)을 사용자에게 투명하게 공개함으로써 분석 결과의 신뢰도와 설명 가능성(Explainability)을 높인다.

### 2. 상세 지표 레이더 차트 (Advanced Dimension Radar)
- **Where**: 소환사 상세 페이지 > Role Performance
- **Problem**: 현재 레이더 차트는 기본 5대 지표(Aggro, Risk, Vision 등)만 시각화하여, `Early Aggro`, `Late Carry` 같은 세부 분석 지표는 직관적으로 파악하기 어렵다.
- **Why**: 사용자가 자신의 강점을 더 세밀하게(Deep Insight) 파악할 수 있게 돕는다.

### 3. AI 분석 컨텍스트 강화 (AI Analysis Context Injection)
- **Where**: `ai_module.py` (AI 분석 요청 로직)
- **Problem**: 현재 AI 프롬프트에는 기본 스탯만 전달되어, 태그 시스템이 이미 분석해낸 고차원적 특징(예: "지표상으로는 낮지만 로밍 효율이 좋음")을 AI가 놓치는 경우가 발생한다.
- **Why**: 기존 규칙 기반 분석(태그)과 생성형 AI 분석 간의 정합성을 높이고, 더 풍부한 내러티브를 제공한다.

### 4. 매치별 플레이 스타일 배지 (Match-Level Playstyle Badges)
- **Where**: 매치 히스토리 리스트
- **Problem**: 전체 평균 태그는 알 수 있지만, 개별 게임에서 내가 어떤 스타일로 플레이했는지(예: "이 판은 내가 시야 장악함")에 대한 피드백이 부족하다.
- **Why**: 게임 단위의 즉각적인 분석 피드백을 제공하여 사용자의 성취감을 고취한다.

### 5. 듀오 시너지 상세 분석 (Duo Synergy Detail)
- **Where**: 듀오 시너지 도구 (`DuoSynergyTool.tsx`)
- **Problem**: 두 소환사의 시너지 점수만 표시되고, 구체적으로 어떤 부분이 잘 맞는지(예: "탑의 공격성과 정글의 커버 능력이 조화됨")에 대한 설명이 부족하다.
- **Why**: 친구와 함께 플레이하는 사용자들에게 단순 점수 이상의 전략적 통찰을 제공한다.

---

## 2. Triage

### **Selection: Top 1 - 플레이 스타일 태그 상세 설명**

- **Reasoning**:
  - **Explainability (설명 가능성)**: 이 프로젝트의 핵심 가치는 "데이터 기반 분석"이다. 현재 태그 시스템은 내부적으로 매우 정교한 로직(가중치 합산, 임계값 판정)을 가지고 있음에도, UI상에서는 단순한 텍스트로만 표현되어 사용자에게 "왜?"에 대한 답을 주지 못하고 있다. 이를 해결하는 것이 UX와 신뢰도 측면에서 가장 시급하다.
  - **Feasibility (구현 용이성)**: 새로운 데이터를 수집하거나 복잡한 연산을 추가할 필요 없이, 이미 계산 중인 중간 데이터를 저장하고 노출하기만 하면 되므로 MVP 단계에서 가성비가 매우 높다.

- **Why others were not selected**:
  - **상세 지표 레이더 차트**: UI 공간 확보 및 모바일 가독성 문제로 디자인 고민이 더 필요하다.
  - **AI 분석 컨텍스트 강화**: 사용자에게 직접적으로 보이는 UI 변화가 적어 포트폴리오 시각적 임팩트가 약하다.
  - **매치별 배지**: 매치 데이터 저장 구조에 대한 마이그레이션이 필요할 수 있어 작업 공수가 크다.

---

## 3. Spec Draft

### **Feature Name**: 플레이 스타일 태그 상세 설명 (Playstyle Tag Reason Tooltip)

### **Problem Statement**
사용자는 "초반 주도형"이라는 태그를 보고 직관적으로 이해할 수 있으나, 구체적으로 어떤 지표(Early Aggro, Lane Lead 등)가 높아서 이 태그가 붙었는지, 그리고 기준치(Threshold) 대비 내 점수가 얼마나 높은지 알 수 없다.

### **MVP Scope**
1. **Backend**:
   - `compute_playstyle_tags_for_summoner` 함수 수정: 태그 선정 시 계산된 `score`와 해당 태그의 `TagDefinition`(가중치 정보)을 결과 데이터에 포함.
   - API 응답(`PlaystyleTagSnapshot`)에 각 태그별 `details` 필드 추가 (ex: `{"metrics": {"earlyAggro": 0.8}, "threshold": 0.7, "myScore": 0.85}`).
2. **Frontend**:
   - `SummonerDetail.tsx`의 태그 칩에 마우스 오버(Hover) 또는 클릭 시 `Tooltip`(또는 Popover) 노출.
   - 툴팁 내용: 태그 설명, 핵심 기여 지표 및 수치, 기준치 통과 여부 시각화.

### **Optional Scope**
- 지표 점수를 그래프(Progress Bar) 형태로 시각화.
- 전체 상위 % (백분위) 표시 (데이터 누적 필요하므로 제외).

### **Acceptance Criteria**
- [ ] 태그 칩에 마우스를 올리면 툴팁이 즉시 나타나야 한다.
- [ ] 툴팁에는 해당 태그의 이름과 설명(Label)이 포함되어야 한다.
- [ ] 툴팁에는 태그 선정에 기여한 주요 지표명과 가중치가 표시되어야 한다.
- [ ] 사용자의 계산된 점수와 해당 태그의 커트라인(Threshold)이 명시되어야 한다.

---

## 4. Backlog Draft

### **Suggested GitHub Issue Title**
`[Daily][2026-01-23] 플레이 스타일 태그 상세 근거 노출 (Explainability)`

### **Task Breakdown**
1. **Backend - 태그 계산 로직 확장**
   - `playstyle_tags.py` 내 `evaluate_tags_for_role` 함수가 단순 태그 ID뿐만 아니라, 계산된 `score`와 주요 `weights` 정보를 함께 반환하도록 수정.
2. **Backend - API 응답 스키마 수정**
   - `PlaystyleTagSnapshot` 모델의 `tags` 필드가 확장된 정보(상세 근거)를 포함하도록 타입 정의 업데이트.
3. **Frontend - 툴팁 컴포넌트 구현**
   - MUI `Tooltip`을 활용하여 태그 칩을 감싸는 래퍼 컴포넌트 작성.
   - 툴팁 내부 콘텐츠 레이아웃 구성 (Typography, Box 활용).
4. **Frontend - 데이터 연동 및 테스트**
   - 변경된 API 응답을 받아 실제 수치(점수, 기준치)가 올바르게 표시되는지 확인.

---

## 5. Docs / Notes

### **Suggested README Update**
- **Section**: Features > Playstyle Analysis
- **Message**: "각 플레이 스타일 태그는 단순히 부여되는 것이 아니라, 15가지 세부 지표의 가중 평균을 통해 산출됩니다. 이제 태그에 마우스를 올려 정확한 선정 근거와 수치를 확인할 수 있습니다."

### **Questions / Uncertainties**
1. **가중치 표시 범위**: 태그 정의에 포함된 모든 가중치 지표를 다 보여줄 것인가, 아니면 기여도가 높은 상위 2~3개만 보여줄 것인가? (일단 전체 노출로 시작)
2. **모바일 UX**: 모바일에서는 호버가 불가능하므로 클릭 시 다이얼로그나 바텀 시트로 띄워야 하는가? (MUI Tooltip의 `enterTouchDelay` 활용 검토)
3. **과거 데이터 호환성**: 이미 저장된 스냅샷에는 상세 점수 데이터가 없다. 이 경우 재계산을 유도하거나 "상세 정보 없음"으로 처리해야 한다. (재계산 버튼 유도로 해결 가능)
