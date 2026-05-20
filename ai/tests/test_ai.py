from skku_sns_ai import classify_tags, summarize_notice
from skku_sns_ai.config import AISettings


KNOWN_TAGS = ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"]


def test_summarize_notice_returns_korean_summary_lines():
    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
    )

    assert "AI 세미나" in summary
    assert 1 <= len([line for line in summary.splitlines() if line.strip()]) <= 3


def test_summarize_notice_extracts_action_deadline_and_topic_not_title_prefix():
    summary = summarize_notice(
        "[채용/모집] 2026 SBS 미디어그룹 신입사원 공개채용",
        "2026 SBS 미디어그룹 신입사원 공개채용 모집기간: 5/20(수) ~ 6/8(월) 17:00 2026 SBS 미디어그룹 공개채용은 SBS와 드라마 제작사를 대상으로 진행됩니다.",
    )

    assert summary.splitlines() == [
        "핵심: SBS 미디어그룹 신입사원 공개채용",
        "기간: 5/20(수)~6/8(월) 17:00",
        "할 일: 기간 내 지원",
    ]
    assert not summary.startswith("[채용/모집]")


def test_summarize_notice_structures_topic_period_and_action_for_students():
    summary = summarize_notice(
        "[장학] 2026 이공계 장학금 신청 안내",
        "대상: 자연과학대학 재학생 신청 기간: 5/20 ~ 5/30 제출 서류를 학과 사무실로 제출하세요.",
    )

    assert summary.splitlines() == [
        "핵심: 이공계 장학금 신청 안내",
        "대상: 자연과학대학 재학생",
        "기간: 5/20~5/30",
        "할 일: 제출 서류를 학과 사무실로 제출",
    ]


def test_classify_tags_uses_known_srs_tags():
    tags = classify_tags(
        "글로벌 인턴십 및 취업 설명회",
        "해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.",
        KNOWN_TAGS,
    )

    assert "취업·인턴" in tags
    assert set(tags).issubset(set(KNOWN_TAGS))


class FakeClient:
    def __init__(self, response: str):
        self.response = response
        self.calls = []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.response


class FailingClient:
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        raise RuntimeError("network unavailable")


def test_summarize_notice_uses_configured_llm_client():
    settings = AISettings(provider="openai-compatible", api_key="test-key", model="demo-model")
    client = FakeClient("AI가 생성한 공지 요약입니다.\n신청 마감은 5월 30일입니다.")

    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.",
        client=client,
        settings=settings,
    )

    assert summary == "AI가 생성한 공지 요약입니다.\n신청 마감은 5월 30일입니다."
    assert client.calls
    assert "구조화" in client.calls[0][0]
    assert "핵심:" in client.calls[0][0]
    assert "할 일:" in client.calls[0][0]


def test_summarize_notice_falls_back_when_llm_fails():
    settings = AISettings(provider="openai-compatible", api_key="test-key", model="demo-model")

    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.",
        client=FailingClient(),
        settings=settings,
    )

    assert summary == "핵심: AI 세미나 참가 신청 안내\n내용: 성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다."


def test_classify_tags_uses_configured_llm_client_and_filters_unknown_tags():
    settings = AISettings(provider="openai-compatible", api_key="test-key", model="demo-model")
    client = FakeClient('["AI", "세미나", "개인정보"]')

    tags = classify_tags(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.",
        KNOWN_TAGS,
        client=client,
        settings=settings,
    )

    assert tags == ["AI", "세미나"]
