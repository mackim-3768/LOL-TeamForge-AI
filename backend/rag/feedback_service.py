import json
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import HTTPException
from openai import OpenAI
from sqlalchemy.orm import Session

from backend.rag.models import get_gen_model, get_openai_api_key
from backend.rag.retrieval_service import RetrievalService
from backend.rag.schemas import (
    RagRetrieveFilters,
    RagRetrieveRequest,
    SpectateFeedbackReference,
    SpectateFeedbackRequest,
    SpectateFeedbackResponse,
)
from backend.shared.database import MatchDetail, MatchPerformance, RagFeedbackLog, Summoner


class SpectateFeedbackService:
    def __init__(self, db: Session):
        self.db = db
        self.retrieval = RetrievalService(db)
        api_key = get_openai_api_key()
        if not api_key:
            raise HTTPException(status_code=503, detail="OPENAI_API_KEY is required")
        self.client = OpenAI(api_key=api_key)

    def _resolve_summoner(self, name: str) -> Summoner:
        summoner = self.db.query(Summoner).filter(Summoner.summoner_name == name).first()
        if not summoner:
            raise HTTPException(status_code=404, detail="Summoner not found")
        return summoner

    def _from_match_performance(self, summoner: Summoner, request: SpectateFeedbackRequest) -> Dict:
        if request.match_id:
            match = (
                self.db.query(MatchPerformance)
                .filter(
                    MatchPerformance.summoner_id == summoner.id,
                    MatchPerformance.match_id == request.match_id,
                )
                .first()
            )
            if not match:
                raise HTTPException(status_code=404, detail="Match not found for summoner")
        else:
            match = (
                self.db.query(MatchPerformance)
                .filter(MatchPerformance.summoner_id == summoner.id)
                .order_by(MatchPerformance.game_creation.desc())
                .first()
            )
            if not match:
                raise HTTPException(status_code=404, detail="No match data found")

        detail = self.db.query(MatchDetail).filter(MatchDetail.match_id == match.match_id).first()
        opponent_champion = request.opponent_champion
        if detail and not opponent_champion:
            opponent_champion = self._guess_opponent_champion(
                detail.raw or {},
                summoner_name=summoner.summoner_name,
                lane=(request.focus_lane or match.lane or "").upper(),
            )

        return {
            "match_id": match.match_id,
            "lane": (request.focus_lane or match.lane or "").upper() or None,
            "champion": request.focus_champion or match.champion_name,
            "opponent_champion": opponent_champion,
            "kda": round(float(match.kda or 0.0), 2),
            "kills": int(match.kills or 0),
            "deaths": int(match.deaths or 0),
            "assists": int(match.assists or 0),
            "win": bool(match.win),
            "cs": int(match.total_minions_killed or 0),
            "damage": int(match.total_damage_dealt_to_champions or 0),
            "gpm": round(float(match.gold_per_min or 0.0), 1),
            "vision": int(match.vision_score or 0),
        }

    @staticmethod
    def _guess_opponent_champion(raw_match: Dict, summoner_name: str, lane: str) -> Optional[str]:
        info = raw_match.get("info", {})
        participants = info.get("participants", []) or []
        me = None
        for p in participants:
            raw_name = p.get("riotIdGameName") or p.get("summonerName") or ""
            if raw_name == summoner_name:
                me = p
                break
        if not me:
            return None

        my_team = me.get("teamId")
        lane_key = lane or me.get("teamPosition") or me.get("lane")
        for p in participants:
            if p.get("teamId") == my_team:
                continue
            p_lane = (p.get("teamPosition") or p.get("lane") or "").upper()
            if lane_key and p_lane == lane_key:
                return p.get("championName")
        return None

    @staticmethod
    def _extract_json(raw: str) -> Dict:
        try:
            return json.loads(raw or "{}")
        except Exception:
            return {}

    def _build_retrieve_request(self, request: SpectateFeedbackRequest, match_ctx: Dict) -> RagRetrieveRequest:
        lanes = [match_ctx["lane"]] if match_ctx.get("lane") else None
        champions = [match_ctx["champion"]] if match_ctx.get("champion") else None
        matchup_tags = None
        if match_ctx.get("champion") and match_ctx.get("opponent_champion"):
            matchup_tags = [f"matchup:{match_ctx['champion']}:{match_ctx['opponent_champion']}"]

        query_parts = [
            request.question or "",
            f"라인: {match_ctx.get('lane') or 'ALL'}",
            f"챔피언: {match_ctx.get('champion') or 'unknown'}",
            f"상대 챔피언: {match_ctx.get('opponent_champion') or 'unknown'}",
            f"매치 요약 KDA {match_ctx.get('kda')} / CS {match_ctx.get('cs')} / 시야 {match_ctx.get('vision')}",
        ]
        query = " | ".join([p for p in query_parts if p]).strip()
        return RagRetrieveRequest(
            query=query,
            top_k=8,
            include_quarantined=False,
            filters=RagRetrieveFilters(
                lanes=lanes,
                champions=champions,
                matchup_tags=matchup_tags,
                language="ko",
            ),
        )

    def generate_feedback(self, summoner_name: str, request: SpectateFeedbackRequest) -> SpectateFeedbackResponse:
        summoner = self._resolve_summoner(summoner_name)
        match_ctx = self._from_match_performance(summoner, request)
        retrieve_request = self._build_retrieve_request(request, match_ctx)
        hits = self.retrieval.retrieve(retrieve_request)

        if not hits:
            raise HTTPException(
                status_code=409,
                detail="No RAG context found. Register context documents before spectate feedback.",
            )

        context_blocks = []
        for idx, hit in enumerate(hits, start=1):
            context_blocks.append(
                f"[CTX-{idx}] doc={hit['document_id']} chunk={hit['chunk_id']} title={hit['title']}\n{hit['snippet']}"
            )

        prompt = (
            "다음은 소환사 관전 피드백 요청입니다.\n"
            "행동 가능한 피드백만 작성하고 반드시 JSON만 출력하세요.\n"
            "JSON 키: summary, strengths, mistakes, next_game_checklist, reference_ids\n"
            "reference_ids는 사용한 chunk_id 숫자 배열.\n\n"
            f"[소환사] {summoner_name}\n"
            f"[매치] {match_ctx}\n"
            f"[질문] {request.question or '관전 피드백'}\n\n"
            "[컨텍스트]\n"
            + "\n\n".join(context_blocks)
        )

        response = self.client.chat.completions.create(
            model=get_gen_model(),
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": "당신은 LoL 코치입니다. 한국어로 간결하고 실행 가능한 피드백을 제공합니다.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        parsed = self._extract_json(response.choices[0].message.content or "{}")

        strengths = parsed.get("strengths") if isinstance(parsed.get("strengths"), list) else []
        mistakes = parsed.get("mistakes") if isinstance(parsed.get("mistakes"), list) else []
        checklist = (
            parsed.get("next_game_checklist")
            if isinstance(parsed.get("next_game_checklist"), list)
            else []
        )
        summary = parsed.get("summary") or "관전 피드백을 생성했습니다."
        ref_ids = parsed.get("reference_ids") if isinstance(parsed.get("reference_ids"), list) else []
        used_chunk_ids = {int(x) for x in ref_ids if str(x).isdigit()}

        references: List[SpectateFeedbackReference] = []
        for hit in hits:
            if used_chunk_ids and hit["chunk_id"] not in used_chunk_ids:
                continue
            references.append(
                SpectateFeedbackReference(
                    document_id=hit["document_id"],
                    chunk_id=hit["chunk_id"],
                    title=hit["title"],
                    source_url=hit.get("source_url"),
                    score=hit["score"],
                )
            )

        if not references:
            references = [
                SpectateFeedbackReference(
                    document_id=hit["document_id"],
                    chunk_id=hit["chunk_id"],
                    title=hit["title"],
                    source_url=hit.get("source_url"),
                    score=hit["score"],
                )
                for hit in hits[:3]
            ]

        now = datetime.utcnow()
        log = RagFeedbackLog(
            summoner_id=summoner.id,
            match_id=match_ctx.get("match_id"),
            request_json={
                "summoner_name": summoner_name,
                "request": request.dict(),
                "match_ctx": match_ctx,
                "retrieve_request": retrieve_request.dict(),
            },
            response_json={
                "summary": summary,
                "strengths": strengths,
                "mistakes": mistakes,
                "next_game_checklist": checklist,
                "references": [r.dict() for r in references],
            },
            created_at=now,
        )
        self.db.add(log)
        self.db.commit()

        return SpectateFeedbackResponse(
            summary=str(summary),
            strengths=[str(x) for x in strengths],
            mistakes=[str(x) for x in mistakes],
            next_game_checklist=[str(x) for x in checklist],
            references=references,
            generated_at=now,
        )

