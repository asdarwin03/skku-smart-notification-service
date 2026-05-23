from skku_sns_ai import classify_tags, summarize_notice
from skku_sns_ai.config import AISettings
from skku_sns_ai.summarizer import load_summary_prompt, normalize_summary_format


KNOWN_TAGS = ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"]


def test_summarize_notice_returns_korean_summary_lines():
    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
    )

    assert "AI 연구 세미나" in summary
    assert len([line for line in summary.splitlines() if line.strip()]) == 4


def test_summarize_notice_extracts_action_deadline_and_topic_not_title_prefix():
    summary = summarize_notice(
        "[채용/모집] 2026 SBS 미디어그룹 신입사원 공개채용",
        "2026 SBS 미디어그룹 신입사원 공개채용 모집기간: 5/20(수) ~ 6/8(월) 17:00 2026 SBS 미디어그룹 공개채용은 SBS와 드라마 제작사를 대상으로 진행됩니다.",
    )

    assert summary.splitlines() == [
        "핵심: [SBS 미디어그룹 신입사원 공개채용]",
        "대상: [해당 공지 확인]",
        "지원방법: [5/20(수)~6/8(월) 17:00까지 지원]",
        "유의: [해당 없음]",
    ]
    assert not summary.startswith("[채용/모집]")


def test_summarize_notice_structures_topic_period_and_action_for_students():
    summary = summarize_notice(
        "[장학] 2026 이공계 장학금 신청 안내",
        "대상: 자연과학대학 재학생 신청 기간: 5/20 ~ 5/30 제출 서류를 학과 사무실로 제출하세요.",
    )

    assert summary.splitlines() == [
        "핵심: [이공계 장학금 신청 안내]",
        "대상: [자연과학대학 재학생]",
        "제출: [5/20~5/30까지 제출 서류를 학과 사무실로 제출]",
        "유의: [해당 없음]",
    ]


def test_summarize_notice_does_not_invent_application_period_from_project_dates():
    summary = summarize_notice(
        "[채용/모집] 2026 신용보증기금 X ICT콤플렉스 채용 연계형 기업 실무 프로젝트 참여자 모집",
        "소프트웨어학과 학생 대상 기업 실무 프로젝트입니다. 프로젝트 운영 기간: 2023-10-01부터 2023-10-15까지 자세한 내용은 소프트웨어학과 공지사항을 확인하세요.",
    )

    assert "신청기간:" not in summary
    assert "2023-10-01" not in summary
    assert "2023-10-15" not in summary
    assert "확인: [공지 내용 확인" in summary


def test_summarize_notice_extracts_caution_into_dedicated_field():
    summary = summarize_notice(
        "[채용/모집] 2026 SBS 미디어그룹 신입사원 공개채용",
        "모집 대상: 2026년 9월부터 인턴십 참여 가능자 모집기간: 5/20(수) ~ 6/8(월) 17:00 지원서를 제출하세요. 유의: 남자는 군필 또는 면제자",
    )

    assert "대상: [2026년 9월부터 인턴십 참여 가능자]" in summary
    assert "제출: [5/20(수)~6/8(월) 17:00까지 지원서를 제출]" in summary
    assert "유의: [남자는 군필 또는 면제자]" in summary


def test_summarize_notice_uses_context_specific_action_label():
    summary = summarize_notice(
        '[행사/세미나] [AX SW특강] "LLM 파인튜닝과 RAG 아키텍처 이해"',
        "AI 시스템 설계에 관심 있는 학생 신청: 2026년 6월 11일 14:00~16:00에 제1공학관 22동 22409호에서 참석, 신청은 https://forms.gle/example",
    )

    assert "신청: [2026년 6월 11일 14:00~16:00" in summary
    assert "할일:" not in summary


def test_summarize_notice_core_uses_content_specific_lecture_information():
    summary = summarize_notice(
        '[행사/세미나] 글로벌 IT전문가와 광고인의 만남 시즌2',
        "강연자: 일한이홈 변재경 개발자 강연 주제: 테크 기업들의 지원 환경과 제언. 대상: 모든 학생 참석: 5월 27일 12:00~13:00",
    )

    assert "핵심: [일한이홈 변재경 개발자가 테크 기업들의 지원 환경과 제언을 다룹니다.]" in summary
    assert "글로벌 IT전문가와 광고인의 만남 시즌2" not in summary.splitlines()[0]


def test_summarize_notice_keeps_core_and_target_distinct():
    summary = summarize_notice(
        "[행사/세미나] AI 연구 세미나 참가 신청 안내",
        "대상: AI에 관심 있는 학생 핵심: RAG 아키텍처와 LLM 파인튜닝 실습 중심 특강 신청: 5월 30일까지 온라인 신청",
    )

    lines = summary.splitlines()
    assert lines[0] == "핵심: [RAG 아키텍처와 LLM 파인튜닝 실습 중심 특강]"
    assert lines[1] == "대상: [AI에 관심 있는 학생]"
    assert "AI에 관심 있는 학생" not in lines[0]


def test_summary_prompt_file_defines_structured_bracket_format():
    prompt = load_summary_prompt()

    assert "핵심: [" in prompt
    assert "대상: [" in prompt
    assert "신청기간: [" in prompt
    assert "할일: [" not in prompt
    assert "유의: [" in prompt
    assert "Do not produce a free-form paragraph" in prompt
    assert "The 핵심 field must not merely restate the title" in prompt
    assert "lectures or seminars, prefer speaker names" in prompt
    assert "Do not repeat 대상 information in 핵심" in prompt


def test_normalize_summary_format_splits_inline_labels():
    summary = normalize_summary_format("핵심: AI 세미나 대상: AI에 관심 있는 학생 신청: 5월 30일까지 신청 유의: 해당 없음")

    assert summary == "핵심: [AI 세미나]\n대상: [AI에 관심 있는 학생]\n신청: [5월 30일까지 신청]\n유의: [해당 없음]"


def test_classify_tags_uses_known_srs_tags():
    tags = classify_tags(
        "글로벌 인턴십 및 취업 설명회",
        "해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.",
        KNOWN_TAGS,
    )

    assert "취업·인턴" in tags
    assert set(tags).issubset(set(KNOWN_TAGS))


def test_classify_tags_does_not_mark_overseas_hiring_as_exchange_student():
    tags = classify_tags(
        "[채용/모집] 글로벌 인턴십 및 취업 설명회",
        "해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.",
        KNOWN_TAGS,
    )

    assert "취업·인턴" in tags
    assert "교환학생" not in tags


def test_classify_tags_does_not_mark_email_text_as_ai():
    tags = classify_tags(
        "[학사] 수강 신청 문의 안내",
        "문의는 gimjaehyun@skku.edu 로 보내주세요.",
        KNOWN_TAGS,
    )

    assert "AI" not in tags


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
    assert "SKKU:SNS Notice Summary Prompt" in client.calls[0][0]
    assert "핵심:" in client.calls[0][0]
    assert "신청기간:" in client.calls[0][0]


def test_summarize_notice_falls_back_when_llm_fails():
    settings = AISettings(provider="openai-compatible", api_key="test-key", model="demo-model")

    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.",
        client=FailingClient(),
        settings=settings,
    )

    assert summary == "핵심: [성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.]\n대상: [해당 공지 확인]\n신청: [공지 내용 확인 후 신청]\n유의: [성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다.]"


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
