from datetime import date

from app.models import Source
from app.repository import clear_notice_cache, get_notice, list_bookmarks, list_notifications, list_notices, reset_state, upsert_crawled_notices
from app.services.crawler_service import CrawlerService, parse_notice_detail, parse_notice_links


LIST_HTML = """
<html><body>
  <a href="/cse/notice.do?articleNo=1001&mode=view">공지사항 게시판읽기 ( AI 세미나 신청 안내 )</a>
  <a href="/cse/notice.do?articleNo=1002&mode=view">장학금 신청 안내</a>
</body></html>
"""

SKKU_INTEGRATION_LIST_HTML = """
<html><body>
  <a href="?mode=view&link=null&amp;viewBoardId=138880&amp;itemId=159367&amp;article.offset=0&amp;articleLimit=10">
    [수강신청공지] 공학기초수학1,2 교과목 증원 안내
  </a>
</body></html>
"""

SKKU_MAIN_NOTICE_LIST_HTML = """
<html><body>
  <a href="/skku/campus/skk_comm/notice01.do?article.offset=0&amp;articleLimit=10&amp;articleNo=25102&amp;mode=view">
    [채용/모집] 성균관대학교 경기 RISE 사업단 전담직원 모집
  </a>
</body></html>
"""


DETAIL_HTML = """
<html><body>
  <h4>[학사] AI 세미나 신청 안내</h4>
  <span>소프트웨어학과</span>
  <span>2026-05-20</span>
  <div class="board-view-content">
    <p>성균관대학교 소프트웨어융합대학에서 AI 세미나를 개최합니다.</p>
    <table><tbody><tr><th>신청 마감</th><td>2026. 5. 30.</td></tr></tbody></table>
    <a href="/cse/file/download.do?fileId=abc">첨부파일</a>
    <script>alert("xss")</script>
    <img src="/cse/images/poster.png" onerror="alert(1)" style="width:9999px" />
  </div>
</body></html>
"""

SKKU_INTEGRATION_DETAIL_HTML = """
<html><body>
  <div class="board-view-title-wrap">
    <h4><span class="c-board-view-category">[수강신청공지]</span> 공학기초수학 증원 안내</h4>
    <ul class="board-etc-wrap"><li>공과대학</li><li>2026-05-20 13:31</li></ul>
  </div>
  <div class="board-view-content-wrap board-view-txt">
    2026학년도 여름 계절학기 공학기초수학 교과목 수강 인원 증원을 안내합니다.
  </div>
</body></html>
"""

SKKU_MAIN_NOTICE_DETAIL_HTML = """
<html>
  <head>
    <title>공지사항 게시판읽기 ( [10-15분 이내 소요/2000원_선착순 모집: 집에서 편하게 언어학 실험 하고 기프티콘 받자] ) | 성균관대학교</title>
  </head>
  <body>
    <a href="#jwxe_main_content">본문 바로가기</a>
    <nav>주메뉴 바로가기 서브메뉴 바로가기 ENG 발전기금 KingoGPT</nav>
    <h4>학생지원</h4>
    <div id="jwxe_main_content" class="content">
      <table class="board_view">
        <thead>
          <tr>
            <th scope="col">
              <span class="category">[채용/모집]</span>
              <em class="ellipsis">[10-15분 이내 소요/2000원_선착순 모집: 집에서 편하게 언어학 실험 하고 기프티콘 받자]</em>
              <span class="date">최종 수정일 : 2026.05.22</span>
              <input id="expireDt" type="hidden" value="2026-06-05" />
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <div class="boardView_txtWrap">김나연 SNS 공유 : 첨부파일 ( 0 )</div>
              <dl class="board-write-box board-write-box-v03">
                <dt class="hide replyNone">게시글 내용</dt>
                <dd>
                  <pre class="pre">[선착순 모집: 집에서 편하게 언어학 실험 하고 기프티콘 받자]

성균관대학교 영어영문학과 Language and Cognition Lab에서 국제공동연구를 진행하고 있습니다.
참여를 희망하시는 분께서는 해당 구글폼을 작성해 주세요.
https://docs.google.com/forms/d/e/example/viewform</pre>
                </dd>
              </dl>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </body>
</html>
"""


def test_parse_notice_links_from_skku_board_html():
    links = parse_notice_links(LIST_HTML, "https://skb.skku.edu/cse/notice.do?mode=list")

    assert links == [
        "https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
        "https://skb.skku.edu/cse/notice.do?articleNo=1002&mode=view",
    ]


def test_parse_notice_links_from_current_skku_integration_board_html():
    links = parse_notice_links(SKKU_INTEGRATION_LIST_HTML, "https://cscience.skku.edu/cscience/community/total_notice.do")

    assert links == [
        "https://cscience.skku.edu/cscience/community/total_notice.do?mode=view&link=null&viewBoardId=138880&itemId=159367&article.offset=0&articleLimit=10"
    ]


def test_parse_notice_links_from_skku_main_notice_board_html():
    links = parse_notice_links(SKKU_MAIN_NOTICE_LIST_HTML, "https://www.skku.edu/skku/campus/skk_comm/notice01.do")

    assert links == [
        "https://www.skku.edu/skku/campus/skk_comm/notice01.do?article.offset=0&articleLimit=10&articleNo=25102&mode=view"
    ]


def test_parse_notice_detail_extracts_title_content_and_date():
    notice = parse_notice_detail(
        DETAIL_HTML,
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )

    assert notice.title == "[학사] AI 세미나 신청 안내"
    assert notice.posted_at == date(2026, 5, 20)
    assert "AI 세미나" in notice.content


def test_parse_notice_detail_preserves_safe_original_content_html():
    notice = parse_notice_detail(
        DETAIL_HTML,
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )

    assert "<p>성균관대학교 소프트웨어융합대학에서 AI 세미나를 개최합니다.</p>" in notice.content_html
    assert "<table>" in notice.content_html
    assert 'href="https://skb.skku.edu/cse/file/download.do?fileId=abc"' in notice.content_html
    assert 'src="https://skb.skku.edu/cse/images/poster.png"' in notice.content_html
    assert "script" not in notice.content_html
    assert "onerror" not in notice.content_html
    assert "style=" not in notice.content_html


def test_parse_notice_detail_wraps_loose_faq_text_lines():
    notice = parse_notice_detail(
        """
        <html><body>
          <h4>[학사] 연구학점제 FAQ 안내</h4>
          <span>2026-05-20</span>
          <div class="board-view-content-wrap">
            <p>○ FAQ</p>
            1-1.) 학점인정신청서를 내야 되는지 모르겠어요.\r\n
            ※지도교수 소속대학과 학점인정 받고자 하는 대학이 같은 경우 제출할 필요 없음\r\n\r\n
            2) 혼자 참여할 수 있나요?\r\n
            4인 이하의 팀 연구를 진행하는 것을 원칙으로 합니다.
          </div>
        </body></html>
        """,
        source_id="src-ee",
        source_url="https://eee.skku.edu/eee/notice.do?articleNo=faq&mode=view",
    )

    assert "<p>1-1.) 학점인정신청서를 내야 되는지 모르겠어요.</p>" in notice.content_html
    assert "<p>※지도교수 소속대학과 학점인정 받고자 하는 대학이 같은 경우 제출할 필요 없음</p>" in notice.content_html
    assert "<p>2) 혼자 참여할 수 있나요?</p>" in notice.content_html


def test_parse_notice_detail_extracts_deadline_from_title_date():
    notice = parse_notice_detail(
        DETAIL_HTML.replace("[학사] AI 세미나 신청 안내", "[채용/모집] KOICA 프로젝트 봉사단 모집 ~ 5.26.(화) 16:00 마감"),
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )

    assert notice.deadline == date(2026, 5, 26)


def test_parse_notice_detail_extracts_deadline_from_content_range():
    notice = parse_notice_detail(
        DETAIL_HTML.replace(
            "성균관대학교 소프트웨어융합대학에서 AI 세미나를 개최합니다.",
            "모집기간: 5/20(수) ~ 6/8(월) 17:00 지원서를 제출하세요.",
        ),
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )

    assert notice.deadline == date(2026, 6, 8)


def test_parse_notice_detail_does_not_infer_deadline_from_project_period():
    notice = parse_notice_detail(
        DETAIL_HTML.replace(
            "성균관대학교 소프트웨어융합대학에서 AI 세미나를 개최합니다.",
            "프로젝트 운영 기간: 2023-10-01부터 2023-10-15까지 자세한 내용은 소프트웨어학과 공지사항을 확인하세요.",
        ).replace("<table><tbody><tr><th>신청 마감</th><td>2026. 5. 30.</td></tr></tbody></table>", ""),
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )

    assert notice.deadline is None


def test_parse_notice_detail_extracts_current_skku_view_content():
    notice = parse_notice_detail(
        SKKU_INTEGRATION_DETAIL_HTML,
        source_id="src-natural",
        source_url="https://cscience.skku.edu/cscience/community/total_notice.do?mode=view&itemId=159367",
    )

    assert notice.title == "[수강신청공지] 공학기초수학 증원 안내"
    assert notice.posted_at == date(2026, 5, 20)
    assert notice.content == "2026학년도 여름 계절학기 공학기초수학 교과목 수강 인원 증원을 안내합니다."
    assert "board-view-content-wrap" in notice.content_html


def test_parse_notice_detail_extracts_skku_main_notice_board_view_without_navigation():
    notice = parse_notice_detail(
        SKKU_MAIN_NOTICE_DETAIL_HTML,
        source_id="src-skku-notice",
        source_url="https://www.skku.edu/skku/campus/skk_comm/notice01.do?articleNo=137291&mode=view",
    )

    assert notice.title == "[채용/모집] [10-15분 이내 소요/2000원_선착순 모집: 집에서 편하게 언어학 실험 하고 기프티콘 받자]"
    assert notice.posted_at == date(2026, 5, 22)
    assert "성균관대학교 영어영문학과" in notice.content
    assert "본문 바로가기" not in notice.content
    assert "주메뉴 바로가기" not in notice.content
    assert "학생지원" not in notice.content
    assert "SNS 공유" not in notice.content


def test_parse_notice_detail_formats_skku_main_notice_pre_content():
    notice = parse_notice_detail(
        SKKU_MAIN_NOTICE_DETAIL_HTML,
        source_id="src-skku-notice",
        source_url="https://www.skku.edu/skku/campus/skk_comm/notice01.do?articleNo=137291&mode=view",
    )

    assert "<pre" not in notice.content_html
    assert '<div class="skku-preformatted-notice">' in notice.content_html
    assert "<p>[선착순 모집: 집에서 편하게 언어학 실험 하고 기프티콘 받자]</p>" in notice.content_html
    assert "<p>성균관대학교 영어영문학과 Language and Cognition Lab에서 국제공동연구를 진행하고 있습니다.</p>" in notice.content_html
    assert 'href="https://docs.google.com/forms/d/e/example/viewform"' in notice.content_html
    assert ">https://docs.google.com/forms/d/e/example/viewform</a>" in notice.content_html


def test_crawler_service_fetches_list_and_detail_pages():
    pages = {
        "https://skb.skku.edu/cse/notice.do?mode=list": LIST_HTML,
        "https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view": DETAIL_HTML,
        "https://skb.skku.edu/cse/notice.do?articleNo=1002&mode=view": DETAIL_HTML.replace("AI 세미나", "장학금"),
    }

    def fetch(url: str) -> str:
        return pages[url]

    service = CrawlerService(fetcher=fetch, max_items_per_source=2)
    source = Source(id="src-sw", name="소프트웨어학과", college="소프트웨어융합대학", crawl_url="https://skb.skku.edu/cse/notice.do?mode=list")

    notices = service.crawl_source(source)

    assert len(notices) == 2
    assert notices[0].source_id == "src-sw"


def test_upsert_crawled_notices_deduplicates_similar_content():
    reset_state()
    original = parse_notice_detail(
        DETAIL_HTML,
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )
    upsert_crawled_notices([original])
    before = len(list_notices())
    incoming = parse_notice_detail(
        DETAIL_HTML.replace("[학사] AI 세미나 신청 안내", "2026 AI 세미나 참가 신청 안내"),
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=duplicate&mode=view",
    )

    result = upsert_crawled_notices([incoming])

    assert result["duplicates"] == 1
    assert len(list_notices()) == before


def test_upsert_crawled_notices_keeps_similar_notices_from_different_sources():
    reset_state()
    first = parse_notice_detail(
        DETAIL_HTML,
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=1001&mode=view",
    )
    second = parse_notice_detail(
        DETAIL_HTML.replace("[학사] AI 세미나 신청 안내", "[행사/세미나] AI 세미나 신청 안내"),
        source_id="src-ee",
        source_url="https://eee.skku.edu/eee/notice.do?articleNo=1001&mode=view",
    )

    result = upsert_crawled_notices([first, second])

    assert result["added"] == 2
    assert result["duplicates"] == 0
    assert {notice.source_id for notice in list_notices()} == {"src-sw", "src-ee"}


def test_upsert_crawled_notices_adds_new_notice():
    reset_state()
    incoming = parse_notice_detail(
        DETAIL_HTML.replace("AI 세미나", "캡스톤디자인 설명회"),
        source_id="src-sw",
        source_url="https://skb.skku.edu/cse/notice.do?articleNo=new&mode=view",
    )

    result = upsert_crawled_notices([incoming])

    assert result["added"] == 1
    assert get_notice(incoming.id).title == "[학사] 캡스톤디자인 설명회 신청 안내"


def test_clear_notice_cache_removes_notices_and_dependent_state():
    reset_state()

    clear_notice_cache()

    assert list_notices() == []
    assert list_bookmarks("user-local") == []
    assert list_notifications("user-local") == []
