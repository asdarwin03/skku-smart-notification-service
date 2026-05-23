from __future__ import annotations

from datetime import datetime

from .models import Source, User

NOW = datetime(2026, 5, 20, 9, 0, 0)


def seed_sources() -> list[Source]:
    return [
        Source(id="src-skku-notice", name="성균광장 공지사항", college="성균관대학교", crawl_url="https://www.skku.edu/skku/campus/skk_comm/notice01.do"),
        Source(id="src-sw", name="소프트웨어학과", college="소프트웨어융합대학", crawl_url="https://skb.skku.edu/cse/notice.do?mode=list"),
        Source(id="src-global-business", name="글로벌경영학과", college="경영대학", crawl_url="https://skb.skku.edu/gba/notice.do?mode=list"),
        Source(id="src-ee", name="전자전기공학부", college="정보통신대학", crawl_url="https://eee.skku.edu/eee/notice.do?mode=list"),
        Source(id="src-humanities", name="문과대학", college="문과대학", crawl_url="https://liberalarts.skku.edu/liberal/community/total_notice.do"),
        Source(id="src-natural", name="자연과학대학", college="자연과학대학", crawl_url="https://cscience.skku.edu/cscience/community/total_notice.do"),
    ]

def seed_user() -> User:
    return User(
        id="user-local",
        student_id="2026000000",
        name="Local Student",
        department="소프트웨어학과",
        college="소프트웨어융합대학",
        subscribed_sources=["src-skku-notice", "src-sw", "src-global-business"],
        subscribed_tags=["AI", "취업·인턴", "연구·학술"],
        created_at=NOW,
    )
