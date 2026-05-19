from skku_sns_ai.deduplicator import are_similar_notices


class FakeClient:
    def __init__(self, response: str):
        self.response = response

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        return self.response


def test_local_similarity_detects_near_duplicate_notice():
    first = {
        "title": "2026 AI 세미나 참가 신청 안내",
        "content": "소프트웨어융합대학에서 AI 세미나를 개최합니다. 신청 마감은 5월 30일입니다.",
    }
    second = {
        "title": "AI 세미나 신청 안내",
        "content": "소프트웨어융합대학 AI 세미나 개최 및 참가 신청 마감은 5월 30일입니다.",
    }

    result = are_similar_notices(first, second)

    assert result.is_duplicate is True
    assert result.score >= 0.72


def test_llm_similarity_accepts_yes_response():
    first = {"title": "A", "content": "same"}
    second = {"title": "B", "content": "same"}

    result = are_similar_notices(first, second, client=FakeClient('{"is_duplicate": true, "score": 0.91}'))

    assert result.is_duplicate is True
    assert result.score == 0.91
