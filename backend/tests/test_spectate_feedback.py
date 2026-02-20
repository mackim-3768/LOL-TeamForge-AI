import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.core_api.main import app
from backend.shared.database import get_db


class TestSpectateFeedback(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = lambda: MagicMock()

    def tearDown(self):
        app.dependency_overrides.clear()

    @patch("backend.core_api.main.SpectateFeedbackService")
    def test_generate_spectate_feedback(self, mock_service_class):
        mock_service = mock_service_class.return_value
        mock_service.generate_feedback.return_value = {
            "summary": "라인 주도권은 좋았지만 시야 연계가 부족했습니다.",
            "strengths": ["초반 CS 수급 안정적"],
            "mistakes": ["전령 타이밍 합류 지연"],
            "next_game_checklist": ["8분 전령 전 라인 푸시 후 합류"],
            "references": [
                {
                    "document_id": 3,
                    "chunk_id": 18,
                    "title": "정글-미드 전령 운영",
                    "source_url": None,
                    "score": 0.88,
                }
            ],
            "generated_at": datetime.utcnow().isoformat(),
        }

        response = self.client.post(
            "/analysis/summoner/Tester/spectate-feedback",
            json={
                "match_id": "KR_123",
                "focus_lane": "MIDDLE",
                "question": "한타 전 포지션 개선점 알려줘",
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("summary", body)
        self.assertTrue(len(body["references"]) >= 1)


if __name__ == "__main__":
    unittest.main()

