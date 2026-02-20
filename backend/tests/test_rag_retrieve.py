import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.core_api.main import app
from backend.shared.database import get_db


class TestRagRetrieve(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = lambda: MagicMock()

    def tearDown(self):
        app.dependency_overrides.clear()

    @patch("backend.rag.router.RetrievalService")
    @patch("backend.rag.router.get_openai_api_key")
    def test_retrieve_context_success(self, mock_openai_key, mock_retrieval_class):
        mock_openai_key.return_value = "test-key"
        mock_retrieval = mock_retrieval_class.return_value
        mock_retrieval.retrieve.return_value = [
            {
                "document_id": 1,
                "chunk_id": 11,
                "title": "미드 라인전 기본기",
                "snippet": "웨이브 관리 핵심",
                "tags": {"topic_tags": ["lane_fundamentals"], "lanes": ["MIDDLE"]},
                "score": 0.91,
                "source_url": None,
            }
        ]

        response = self.client.post(
            "/rag/retrieve",
            json={
                "query": "미드 라인전 피드백",
                "top_k": 8,
                "include_quarantined": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["hits"]), 1)
        self.assertEqual(body["hits"][0]["document_id"], 1)

    @patch("backend.rag.router.get_openai_api_key")
    def test_retrieve_context_requires_openai_key(self, mock_openai_key):
        mock_openai_key.return_value = ""
        response = self.client.post(
            "/rag/retrieve",
            json={"query": "정글 동선", "top_k": 4},
        )
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()

