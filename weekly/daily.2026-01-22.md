# Daily Idea Log (2026-01-22)

## 1. Discovery (Ideas)

### 1. 롤별 상세 지표 레이더 (Role Detail Radar)
- **위치**: `SummonerDetail` 페이지
- **문제**: 현재 제공되는 5각형 레이더는 역할군(Role)별 종합 점수만 보여주어, 유저가 구체적으로 어떤 플레이(공격성, 시야, 파밍 등)가 부족한지 알 수 없음.
- **가치**: 백엔드 `playstyle_tags.py`에서 이미 계산하고 있는 `DimensionScores`(Aggro, Farm, Vision 등)를 시각화함으로써 구체적이고 실행 가능한 피드백을 제공. 설명력(Explainability) 강화.

### 2. 라인전 상대 격차 표시 (Lane Opponent Diff)
- **위치**: `MatchDetail` 모달
- **문제**: 매치 상세 정보에서 본인의 KDA만으로는 라인전의 유불리를 파악하기 어려움.
- **가치**: 맞라이너(Lane Opponent)와의 CS, 골드, 경험치 차이를 명시적으로 보여주어 실력을 객관화하고 분석 깊이를 더함.

### 3. 태그 획득 원인 툴팁 (Tag Explanation Tooltip)
- **위치**: `SummonerDetail` 플레이 스타일 태그 영역
- **문제**: '초반 주도형', '시야 사령관' 등의 태그가 붙었을 때, 구체적으로 어떤 수치가 높아서 붙었는지 유저가 알기 어려움.
- **가치**: 태그에 마우스를 올리면 해당 태그의 트리거 조건(예: Vision Control > 0.8)과 내 수치를 비교해 보여주어 분석 신뢰도 향상.

### 4. 최근 성장세 그래프 (Score Trend Graph)
- **위치**: `SummonerDetail` 페이지 하단
- **문제**: 현재 점수가 과거에 비해 올랐는지 떨어졌는지 알 수 없어 동기 부여가 약함.
- **가치**: 최근 20게임 내에서의 종합 점수나 승률 변화 추이를 꺾은선 그래프로 보여주어 리텐션 확보. (단, 히스토리 저장 로직 필요)

### 5. 팀 시너지 시각화 (Team Synergy Visualizer)
- **위치**: `TeamBuilder` 페이지
- **문제**: AI 추천이 텍스트로만 제공되어 한눈에 팀의 강약점을 파악하기 어려움.
- **가치**: 팀원 5명의 스타일(공격, 수비, 운영 등) 분포를 시각화하여 "초반이 너무 약함", "탱커 부족" 등의 경고를 직관적으로 전달.

---

## 2. Triage

### **Selection: 1. 롤별 상세 지표 레이더 (Role Detail Radar)**

**선정 이유:**
- **구현 효율성 (High)**: 이미 `backend/core_api/playstyle_tags.py` 내부에 `DimensionScores` 계산 로직이 완벽하게 구현되어 있으나, API로 노출되지 않고 있음. UI 작업만으로 큰 가치를 창출 가능.
- **사용자 가치 (High)**: "내 점수가 왜 낮은가?"에 대한 직접적인 대답을 줄 수 있어 설명력(Explainability) 측면에서 가장 효과적.
- **포트폴리오 적합성**: 단순 데이터 나열이 아니라, 데이터를 가공하여 인사이트를 주는 '분석 서비스'로서의 정체성을 강화.

**탈락 이유:**
- **라인전 상대 격차**: 유의미하지만, 상대 라이너를 정확히 매칭하는 로직(스왑 등 고려)이 복잡할 수 있음.
- **성장세 그래프**: 현재 DB 구조상 스냅샷만 저장하므로 시계열 데이터 저장을 위한 스키마 변경이 선행되어야 함.
- **팀 시너지**: `TeamBuilder` 고도화는 `SummonerDetail` 완성도를 높인 후 진행하는 것이 순서상 적절.

---

## 3. Spec Draft (Role Detail Radar)

### Feature Name
롤별 상세 분석 레이더 (Role Detail Radar)

### Problem Statement
유저는 자신의 종합 점수(Score)는 알 수 있지만, 그 점수를 구성하는 세부 요인(전투력, 운영, 시야 등) 중 무엇이 강점이고 약점인지 파악할 수 없다.

### MVP Scope
1. **Backend**:
   - `GET /summoners/{name}/playstyle-tags` 엔드포인트 응답에 `role_scores` 필드 추가.
   - 각 역할군(TOP, JUNGLE 등)별로 계산된 `DimensionScores`(Aggro, Risk, Vision, Farm, Damage, Winrate) 데이터를 포함.
2. **Frontend**:
   - `SummonerDetail` 페이지의 레이더 차트 영역 개선.
   - 기본적으로는 'Role Performance(역할군별 종합 점수)'를 보여주되, 특정 역할을 클릭하거나 탭을 통해 선택하면 해당 역할의 '6대 지표 레이더(Aggro, Farm, Vision...)'로 전환.
   - 6대 지표 값을 0~100 스케일로 정규화하여 표시.

### Optional Scope
- MVP 이후, 6대 기본 지표 외에 `EarlyAggro`, `LateCarry` 등 9가지 심화 지표(Advanced Dimensions)를 보여주는 'Expert Mode' 토글 추가.

### Acceptance Criteria
- [ ] API는 `PlaystyleTagSnapshot` 요청 시 각 역할별 `DimensionScores`를 함께 반환해야 한다.
- [ ] 프론트엔드에서 특정 Role(예: JUNGLE)을 선택할 수 있는 UI가 있어야 한다.
- [ ] 선택된 Role에 대해 Aggro, Risk, Vision, Farm, Damage, Winrate 6가지 축을 가진 레이더 차트가 그려져야 한다.
- [ ] 데이터가 없는 Role 선택 시 "데이터 부족" 메시지를 표시해야 한다.

---

## 4. Backlog Draft

### Suggested Title
[Daily][2026-01-22] 롤별 상세 분석 레이더 기능 구현

### Task Breakdown
1. **[Backend] API 응답 스키마 확장**
   - `PlaystyleTagSnapshotResponse` Pydantic 모델에 `role_details` (Map[Role, DimensionScores]) 필드 추가.
   - `get_playstyle_tags` 함수에서 `DimensionScores`를 계산하여 응답에 포함하도록 로직 수정.
2. **[Frontend] 상세 레이더 차트 컴포넌트 개발**
   - `Recharts`를 사용하여 6각형 레이더 차트 컴포넌트 (`MetricRadarChart`) 신규 작성.
   - 각 축의 라벨(공격성, 생존력, 시야 등) 매핑.
3. **[Frontend] SummonerDetail UI 개선**
   - 기존 `RoleRadarChart` 옆이나 하단에 역할 선택 탭(Chips) 추가.
   - 역할 선택 시 차트 데이터 소스를 교체하는 로직 구현.

---

## 5. Docs / Notes

### Suggested README Update
- **Features 섹션**: "Role-based Performance Metrics" 항목에 "Detailed Playstyle Breakdown (Aggro, Vision, Farm, etc.)" 내용 추가.

### Questions for Next Cycle
1. `DimensionScores`를 매번 계산하는 것이 성능에 영향을 주지 않는가? (현재는 요청 시 계산하므로 캐싱 고려 필요)
2. 6대 지표 외에 9가지 심화 지표(Advanced Dimensions)는 일반 유저에게 너무 어렵지 않은가?
3. 비교군(티어 평균 데이터)이 없는데, 절대적인 수치(0.0~1.0)만으로 유저가 좋고 나쁨을 판단할 수 있을까? (일단 0~100 점수 환산으로 해결 시도)
