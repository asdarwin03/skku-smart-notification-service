KEYWORDS = {
    "장학금": ["장학", "등록금", "지원금"],
    "취업·인턴": ["취업", "인턴", "채용", "커리어"],
    "교환학생": ["교환학생", "해외", "파견"],
    "연구·학술": ["연구", "학술", "논문"],
    "AI": ["AI", "인공지능", "머신러닝", "딥러닝"],
    "세미나": ["세미나", "특강", "강연"],
    "행사·공모전": ["행사", "공모전", "대회", "캠프"],
    "학사·수강": ["학사", "수강", "수업", "졸업"],
}


def classify_tags(title: str, content: str, known_tags: list[str]) -> list[str]:
    text = f"{title} {content}".lower()
    selected = []
    for tag in known_tags:
        terms = KEYWORDS.get(tag, [tag])
        if any(term.lower() in text for term in terms):
            selected.append(tag)
    if selected:
        return selected[:4]
    return ["학사·수강"] if "학사·수강" in known_tags else []
