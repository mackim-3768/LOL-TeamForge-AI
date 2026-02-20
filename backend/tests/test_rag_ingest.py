import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.core_api.main import app
from backend.shared.database import get_db


class TestRagIngest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = lambda: MagicMock()

    def tearDown(self):
        app.dependency_overrides.clear()

    @patch("backend.rag.router.process_rag_ingestion")
    @patch("backend.rag.router.RagIngestService")
    @patch("backend.rag.router.get_openai_api_key")
    def test_import_text_context_queues_job(self, mock_openai_key, mock_service_class, mock_task):
        mock_openai_key.return_value = "test-key"
        mock_service = mock_service_class.return_value
        mock_service.queue_text_job.return_value = (
            SimpleNamespace(id=101, status="QUEUED", error=None),
            SimpleNamespace(id=9),
        )

        response = self.client.post(
            "/rag/contexts/import/text",
            json={
                "title": "테스트 문서",
                "content": "라인전 운영과 시야 장악에 대한 설명",
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["job_id"], 101)
        self.assertEqual(body["document_id"], 9)
        self.assertEqual(body["status"], "QUEUED")
        mock_task.delay.assert_called_once_with(101)

    @patch("backend.rag.router.get_openai_api_key")
    def test_import_text_context_requires_openai_key(self, mock_openai_key):
        mock_openai_key.return_value = ""
        response = self.client.post(
            "/rag/contexts/import/text",
            json={"title": "테스트", "content": "내용"},
        )
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
