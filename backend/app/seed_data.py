from __future__ import annotations

from datetime import date, datetime

from skku_sns_ai import classify_tags, summarize_notice

from .models import Bookmark, Notification, Source, User
from .models import Notice


KNOWN_TAGS = ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"]
NOW = datetime(2026, 5, 20, 9, 0, 0)


def seed_sources() -> list[Source]:
    return [
        Source(id="src-sw", name="소프트웨어학과", college="소프트웨어융합대학", crawl_url="https://skb.skku.edu/cse/notice.do?mode=list"),
        Source(id="src-global-business", name="글로벌경영학과", college="경영대학", crawl_url="https://skb.skku.edu/gba/notice.do?mode=list"),
        Source(id="src-ee", name="전자전기공학부", college="정보통신대학", crawl_url="https://eee.skku.edu/eee/notice.do?mode=list"),
        Source(id="src-humanities", name="인문과학대학", college="인문과학대학", crawl_url="https://liberalarts.skku.edu/liberal/community/notice.do?mode=list"),
        Source(id="src-natural", name="자연과학대학", college="자연과학대학", crawl_url="https://cscience.skku.edu/cscience/community/notice.do?mode=list"),
    ]


def _notice(id_: str, source_id: str, title: str, content: str, posted_at: date, deadline: date | None) -> Notice:
    tags = classify_tags(title, content, KNOWN_TAGS)
    return Notice(
        id=id_,
        source_id=source_id,
        title=title,
        content=content,
        source_url=f"https://www.skku.edu/notice/{id_}",
        posted_at=posted_at,
        deadline=deadline,
        ai_summary=summarize_notice(title, content),
        tags=tags,
        dedup_hash=f"{source_id}:{title}",
        is_expired=bool(deadline and deadline < date(2026, 5, 20)),
        created_at=NOW,
    )


def seed_notices() -> list[Notice]:
    return [
        _notice("noti-ai-seminar", "src-sw", "2026 AI 세미나 참가 신청 안내", "성균관대학교 소프트웨어융합대학에서 AI 연구 세미나를 개최합니다. 참가 신청은 5월 30일까지 가능합니다.", date(2026, 5, 18), date(2026, 5, 30)),
        _notice("noti-scholarship", "src-natural", "이공계 장학금 신청 공지", "2026학년도 이공계 장학금 신청을 접수합니다. 등록금 지원 대상자는 서류를 제출해주세요.", date(2026, 5, 15), date(2026, 5, 22)),
        _notice("noti-intern", "src-global-business", "글로벌 인턴십 및 취업 설명회", "해외 기업 인턴십, 채용 상담, 취업 특강을 진행합니다.", date(2026, 5, 14), date(2026, 5, 27)),
        _notice("noti-exchange", "src-humanities", "2026 가을학기 교환학생 파견 모집", "해외 파견 교환학생 모집을 시작합니다. 지원 자격과 서류 제출 일정을 확인하세요.", date(2026, 5, 13), date(2026, 5, 24)),
        _notice("noti-course", "src-sw", "여름 계절학기 수강 신청 안내", "여름 계절학기 수강 신청 기간과 졸업 요건 인정 과목을 안내합니다.", date(2026, 5, 12), date(2026, 5, 21)),
        _notice("noti-competition", "src-ee", "캠퍼스 창의 공모전 참가팀 모집", "학생 대상 창의 공모전과 대회 참가팀을 모집합니다.", date(2026, 5, 10), date(2026, 6, 3)),
        _notice("noti-research", "src-sw", "학부 연구생 학술 포스터 모집", "연구실 학부 연구생과 학술 포스터 발표자를 모집합니다.", date(2026, 5, 9), None),
        _notice("noti-expired", "src-sw", "졸업 심사 서류 제출 마감 안내", "학사 졸업 심사 서류 제출이 마감되었습니다.", date(2026, 4, 28), date(2026, 5, 10)),
    ]


def seed_user() -> User:
    return User(
        id="user-demo",
        student_id="2026000000",
        name="Demo Student",
        department="소프트웨어학과",
        college="소프트웨어융합대학",
        subscribed_sources=["src-sw", "src-global-business"],
        subscribed_tags=["AI", "취업·인턴", "연구·학술"],
        created_at=NOW,
    )


def seed_bookmarks() -> list[Bookmark]:
    return [Bookmark(id="bm-research", user_id="user-demo", notice_id="noti-research", created_at=NOW)]


def seed_notifications() -> list[Notification]:
    return [
        Notification(id="notif-ai", user_id="user-demo", notice_id="noti-ai-seminar", type="new_notice", sent_at=NOW, is_read=False),
        Notification(id="notif-course", user_id="user-demo", notice_id="noti-course", type="deadline_reminder", sent_at=NOW, is_read=False),
    ]
