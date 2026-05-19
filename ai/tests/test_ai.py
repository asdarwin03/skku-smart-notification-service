from skku_sns_ai import classify_tags, summarize_notice


KNOWN_TAGS = ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"]


def test_summarize_notice_returns_korean_summary_lines():
    summary = summarize_notice(
        "2026 AI 세미나 참가 신청 안내",
        "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.",
    )

    assert "AI 세미나" in summary
    assert 1 <= len([line for line in summary.splitlines() if line.strip()]) <= 3


def test_classify_tags_uses_known_srs_tags():
    tags = classify_tags(
        "글로벌 인턴십 및 취업 설명회",
        "해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.",
        KNOWN_TAGS,
    )

    assert "취업·인턴" in tags
    assert set(tags).issubset(set(KNOWN_TAGS))
