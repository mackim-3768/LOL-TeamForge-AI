import json
import os
import re
from functools import lru_cache
from typing import Dict, List, Optional, Set, Tuple

import requests
from openai import OpenAI

from backend.rag.models import (
    LANE_TAGS,
    TOPIC_TAGS,
    get_confidence_threshold,
    get_openai_api_key,
    get_tag_model,
)


TOPIC_KEYWORDS = {
    "lane_fundamentals": ["라인전", "웨이브", "라인관리", "동결", "푸시", "로밍", "주도권", "cs", "교환"],
    "champion_matchup": ["상성", "카운터", "matchup", "counter", "유리", "불리"],
    "macro_objective": ["오브젝트", "용", "바론", "전령", "타워", "스플릿", "운영", "합류"],
    "vision": ["시야", "와드", "핑와", "시야석", "부쉬", "체크"],
    "item_rune": ["아이템", "룬", "빌드", "코어템", "신발", "스펠"],
    "teamfight": ["한타", "포커싱", "진입", "포지셔닝", "CC 연계", "궁극기 연계"],
    "shotcall": ["콜", "오더", "호출", "타이밍", "인게임 리딩"],
}

LANE_KEYWORDS = {
    "TOP": ["탑", "top"],
    "JUNGLE": ["정글", "jungle"],
    "MIDDLE": ["미드", "middle", "mid"],
    "BOTTOM": ["원딜", "바텀", "adc", "bottom", "bot"],
    "UTILITY": ["서폿", "서포터", "support", "utility"],
}

DEFAULT_CHAMPION_KEYS = [
    "Aatrox",
    "Ahri",
    "Akali",
    "Ashe",
    "Darius",
    "Ezreal",
    "Garen",
    "Jinx",
    "Kaisa",
    "LeeSin",
    "Lux",
    "Yasuo",
    "Yone",
    "Zed",
]


def _normalize_text(text: str) -> str:
    collapsed = re.sub(r"\s+", " ", text or "").strip()
    return collapsed.lower()


@lru_cache(maxsize=1)
def get_champion_keys() -> List[str]:
    version = os.getenv("DDRAGON_VERSION", "14.23.1")
    url = f"https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US/champion.json"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        champions = data.get("data", {})
        if not champions:
            return DEFAULT_CHAMPION_KEYS
        keys = sorted(list(champions.keys()))
        return keys or DEFAULT_CHAMPION_KEYS
    except Exception:
        return DEFAULT_CHAMPION_KEYS


def _detect_topics_rule(text: str) -> List[str]:
    found: Set[str] = set()
    normalized = _normalize_text(text)
    for topic, keywords in TOPIC_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in normalized:
                found.add(topic)
                break
    if not found:
        found.add("general")
    return sorted([t for t in found if t in TOPIC_TAGS])


def _detect_lanes_rule(text: str) -> List[str]:
    found: Set[str] = set()
    normalized = _normalize_text(text)
    for lane, keywords in LANE_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in normalized:
                found.add(lane)
                break
    if not found:
        found.add("ALL")
    return sorted([l for l in found if l in LANE_TAGS])


def _detect_champions_rule(text: str) -> List[str]:
    keys = get_champion_keys()
    normalized = _normalize_text(text)
    found = []
    for key in keys:
        if key.lower() in normalized:
            found.append(key)
    return sorted(set(found))


def _detect_matchups_rule(text: str) -> List[str]:
    # ex) "Ahri vs Zed", "yasuo against akali"
    pattern = re.compile(r"\b([a-zA-Z]{2,20})\s*(?:vs|against)\s*([a-zA-Z]{2,20})\b", re.IGNORECASE)
    matchups = set()
    for m in pattern.finditer(text or ""):
        left = m.group(1)
        right = m.group(2)
        if left and right:
            matchups.add(f"matchup:{left}:{right}")
    return sorted(matchups)


def _rule_confidence(topics: List[str], lanes: List[str], champions: List[str]) -> float:
    score = 0.45
    if topics and topics != ["general"]:
        score += 0.2
    if lanes and lanes != ["ALL"]:
        score += 0.15
    if champions:
        score += 0.1
    return min(0.95, score)


def _safe_json_loads(raw: str) -> Dict:
    try:
        return json.loads(raw or "{}")
    except Exception:
        return {}


def _classify_with_llm(title: str, content: str) -> Dict:
    api_key = get_openai_api_key()
    if not api_key:
        return {}

    client = OpenAI(api_key=api_key)
    prompt = (
        "다음 LoL 문서를 분류해 주세요.\n"
        "반드시 JSON으로만 응답하고 키는 topic_tags, lanes, champions, matchup_tags, confidence 만 사용하세요.\n"
        f"허용 topic_tags: {TOPIC_TAGS}\n"
        f"허용 lanes: {LANE_TAGS}\n"
        "confidence는 0~1 사이 실수.\n"
        f"제목: {title}\n"
        f"본문:\n{content[:6000]}"
    )

    try:
        response = client.chat.completions.create(
            model=get_tag_model(),
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": "당신은 LoL 코칭 컨텍스트 분류기입니다. 정해진 스키마 외 출력 금지.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        raw = response.choices[0].message.content or "{}"
        return _safe_json_loads(raw)
    except Exception:
        return {}


def _merge_unique(values: List[str], allowed: Optional[Set[str]] = None) -> List[str]:
    result = []
    seen = set()
    for value in values:
        if not value:
            continue
        normalized = str(value).strip()
        if not normalized:
            continue
        if allowed is not None and normalized not in allowed:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)
    return result


def classify_tags(title: str, content: str, input_tags: Optional[List[str]] = None) -> Dict:
    rule_topics = _detect_topics_rule(f"{title}\n{content}")
    rule_lanes = _detect_lanes_rule(f"{title}\n{content}")
    rule_champions = _detect_champions_rule(f"{title}\n{content}")
    rule_matchups = _detect_matchups_rule(f"{title}\n{content}")
    rule_conf = _rule_confidence(rule_topics, rule_lanes, rule_champions)

    llm_result = _classify_with_llm(title, content)
    llm_topics = _merge_unique(llm_result.get("topic_tags", []), allowed=set(TOPIC_TAGS))
    llm_lanes = _merge_unique(llm_result.get("lanes", []), allowed=set(LANE_TAGS))
    llm_champions = _merge_unique(llm_result.get("champions", []))
    llm_matchups = _merge_unique(llm_result.get("matchup_tags", []))

    topics = _merge_unique(rule_topics + llm_topics, allowed=set(TOPIC_TAGS))
    if not topics:
        topics = ["general"]

    lanes = _merge_unique(rule_lanes + llm_lanes, allowed=set(LANE_TAGS))
    if not lanes:
        lanes = ["ALL"]

    champions = _merge_unique(rule_champions + llm_champions)
    matchup_tags = _merge_unique(rule_matchups + llm_matchups)
    manual_inputs = _merge_unique(input_tags or [])

    llm_conf = llm_result.get("confidence")
    try:
        llm_conf_value = float(llm_conf)
    except Exception:
        llm_conf_value = rule_conf
    llm_conf_value = min(1.0, max(0.0, llm_conf_value))
    confidence = round((rule_conf * 0.55) + (llm_conf_value * 0.45), 3)

    has_conflict = "ALL" in lanes and len(lanes) > 1
    threshold = get_confidence_threshold()
    is_quarantined = confidence < threshold or has_conflict

    return {
        "topic_tags": topics,
        "lanes": lanes,
        "champions": champions,
        "matchup_tags": matchup_tags,
        "input_tags": manual_inputs,
        "auto_confidence": confidence,
        "is_quarantined": is_quarantined,
        "conflict": has_conflict,
        "threshold": threshold,
        "tagger": "rule+llm",
    }

