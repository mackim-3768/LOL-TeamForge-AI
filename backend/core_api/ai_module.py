from abc import ABC, abstractmethod
from typing import List, Dict
from openai import OpenAI
from backend.collector.config import Config

class AIProvider(ABC):
    @abstractmethod
    def analyze_summoner_performance(self, summoner_name: str, role_stats: List[Dict]) -> str:
        """Returns a textual analysis of the summoner's strengths/weaknesses."""
        pass

    @abstractmethod
    def recommend_team_composition(self, summoners: List[str], summoner_stats: Dict[str, List[Dict]]) -> str:
        """Returns a recommendation for lane assignments."""
        pass

class MockAIProvider(AIProvider):
    def analyze_summoner_performance(self, summoner_name: str, role_stats: List[Dict]) -> str:
        return f"[MOCK AI] {summoner_name} shows strong mechanics in Top lane but needs better vision control."

    def recommend_team_composition(self, summoners: List[str], summoner_stats: Dict[str, List[Dict]]) -> str:
        return f"[MOCK AI] Recommended Comp: {summoners[0]} (Top), {summoners[1]} (Jungle), ..."

class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)
        self.api_key = api_key

    def analyze_summoner_performance(self, summoner_name: str, role_stats: List[Dict]) -> str:
        prompt = f"Analyze the performance of summoner {summoner_name} based on the following stats:\n{role_stats}\nProvide insights on strengths and weaknesses."
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a League of Legends coach assistant. Always respond in Korean. Use clear, natural Korean and keep explanations concise.",
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error calling OpenAI: {str(e)}"

    def recommend_team_composition(self, summoners: List[str], summoner_stats: Dict[str, List[Dict]]) -> str:
        formatted_lines = []
        for summoner in summoners:
            stats = summoner_stats.get(summoner)
            if stats:
                formatted_lines.append(f"- {summoner}: {stats}")
            else:
                formatted_lines.append(f"- {summoner}: No stats available")

        prompt = (
            "Given the following summoners and their stats, recommend the best team composition (assign roles):\n"
            f"Summoners: {summoners}\n"
            "Stats:\n"
            + "\n".join(formatted_lines)
        )
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a League of Legends team strategist. Always respond in Korean. Use clear, natural Korean and keep explanations concise.",
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error calling OpenAI: {str(e)}"

def get_ai_provider():
    if Config.OPENAI_API_KEY:
        return OpenAIProvider(Config.OPENAI_API_KEY)
    return MockAIProvider()
