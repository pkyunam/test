"""SEARCH — 검색 (notes/FEATURE_CHECKLIST.md 6절).

판 중립: 결과 전체 집합과 순서는 보지 않는다. 「고유어 → 그 페이지가 결과에 포함된다」만 본다(7절).
테스트하지 않는 것:
- Q-03(공백만 있는 검색어, `"` → 500)과 Q-05(오탐), Q-07(페이지 링크 없음)은 의심이라 굳히지 않는다(D-02).
- F-SEARCH-002의 「DB에 쓰지 않는다」: 검색어 기록 모델(Query)이 판마다 위치가 달라 판 중립으로 셀 수 없어 보류.
"""
from django.test import tag

from . import legacy as L
from .checks import has_link, links, no_raw_script, tight_text, visible_text
from .factories import make_blog_post
from .fixtures import SiteTestCase

SEARCH_HEADING = "Search results"          # F-SEARCH-001: <h1>
SEARCHED_FOR = "You searched for"          # F-SEARCH-001: 「You searched for "q"」
PAGER_WORD = "Zebrabake"                    # F-SEARCH-004: 경계 데이터에만 있는 고유어


class SearchTests(SiteTestCase):

    def search(self, q, **params):
        return self.client.get("/search/", {"q": q, **params})

    # 기능: 검색하면 맞는 블로그 글, 빵, 매장이 라벨과 링크로 나온다 · F-SEARCH-001 · T-SEARCH-001-FUNC-001~005
    @tag("F-SEARCH-001")
    def test_results_show_label_and_link(self):
        cases = [  # (tid, 검색어, 라벨 종류, (링크 글자, href))
            ("T-SEARCH-001-FUNC-001", "yeast", "blog", ("Tracking Wild Yeast", "/blog/wild-yeast/")),   # 정: 블로그 제목
            ("T-SEARCH-001-FUNC-002", "Anadama", "bread", ("Anadama", "/breads/anadama-bread/")),       # 정: 빵 제목
            ("T-SEARCH-001-FUNC-003", "Reykjavik", "location", ("Reykjavik", "/locations/reykjavik/")),  # 정: 매장 제목
            ("T-SEARCH-001-FUNC-004", "Laugavegur", "location", ("Reykjavik", "/locations/reykjavik/")),  # 정: 매장 주소
            ("T-SEARCH-001-FUNC-005", "Hofn", "location", ("Höfn", "/locations/hofn/")),                # 경: 악센트 무시
        ]
        for tid, q, kind, link in cases:
            with self.subTest(tid=tid, q=q):
                r = self.search(q)                                         # When: 검색
                self.assertEqual(r.status_code, 200)
                text = visible_text(r)                                     # Then: 제목, 검색어 안내, 라벨 + 링크
                self.assertIn(SEARCH_HEADING, text)
                self.assertIn(f"{SEARCHED_FOR} “{q}”", text)
                self.assertTrue(has_link(r, *link), links(r))
                self.assertIn(f"{L.SEARCH_LABELS[kind]} {link[0]}", tight_text(r))

    # 기능: 검색하면 맞는 블로그 글, 빵, 매장이 라벨과 링크로 나온다 · F-SEARCH-001 · T-SEARCH-001-FUNC-006~009
    @tag("F-SEARCH-001")
    def test_results_exclude_other_pages_and_fields(self):
        cases = [  # (tid, 검색어) — 맞는 글 · 빵 · 매장이 없으므로 「No results found」
            ("T-SEARCH-001-FUNC-006", "zzzz"),      # 누: 어디에도 없는 낱말
            ("T-SEARCH-001-FUNC-007", "Gallery"),   # 상: 검색 대상이 아닌 페이지(Gallery)의 제목
            ("T-SEARCH-001-FUNC-008", "Japan"),     # 누: 원산지(Anpan)는 색인 필드가 아님
            ("T-SEARCH-001-FUNC-009", "Hopkins"),   # 누: 작성자 이름도 색인 필드가 아님
        ]
        for tid, q in cases:
            with self.subTest(tid=tid, q=q):
                r = self.search(q)                                         # When: 검색
                self.assertEqual(r.status_code, 200)
                self.assertIn(L.SEARCH_NONE, visible_text(r))             # Then: 결과 없음 안내

    # 기능: 검색어 없이 검색하면 안내 문구가 나온다 · F-SEARCH-002 · T-SEARCH-002-FUNC-001~002
    @tag("F-SEARCH-002")
    def test_empty_query_shows_guidance(self):
        cases = [
            ("T-SEARCH-002-FUNC-001", "/search/"),       # 누: q 없음
            ("T-SEARCH-002-FUNC-002", "/search/?q="),    # 경: 빈 q
        ]
        for tid, path in cases:
            with self.subTest(tid=tid):
                r = self.get(path)                                         # When
                self.assertEqual(r.status_code, 200)                       # Then: 200 + 안내 문구, 결과 없음 문구는 없다
                text = visible_text(r)
                self.assertIn(L.SEARCH_EMPTY, text)
                self.assertNotIn(L.SEARCH_NONE, text)

    # 기능: 검색어에 HTML을 넣어도 화면에서 실행되지 않는다 · F-SEARCH-003 · T-SEARCH-003-FUNC-001~002
    @tag("F-SEARCH-003")
    def test_html_query_is_not_executed(self):
        payload = "<script>alert(1)</script>"
        with self.subTest(tid="T-SEARCH-003-FUNC-001"):                    # 비: 결과 없음 → 검색어 출력 없이 안내만
            r = self.search(payload)                                       # When
            self.assertEqual(r.status_code, 200)
            self.assertIn(L.SEARCH_NONE, visible_text(r))                  # Then: 안내 문구, script 원문 없음
            self.assertTrue(no_raw_script(r, payload))
        make_blog_post(self.site.index["blog"], "script-alert", "Script alert")   # Given: 검색어 낱말이 든 글
        with self.subTest(tid="T-SEARCH-003-FUNC-002"):                    # 비: 결과 있음 → 검색어는 이스케이프되어 보인다
            tag_only = "<script>"                                          # 낱말 하나(script)만 남는 검색어
            r = self.search(tag_only)                                      # When
            self.assertEqual(r.status_code, 200)
            self.assertTrue(has_link(r, "Script alert", "/blog/script-alert/"), links(r))   # Then: 결과가 나오고
            self.assertIn(f"{SEARCHED_FOR} “{tag_only}”", visible_text(r))                #       검색어는 글자로만
            self.assertTrue(no_raw_script(r, tag_only))

    # 기능: 검색 결과는 10개씩 나뉘고, 잘못된 page 값은 200으로 처리된다 · F-SEARCH-004 · T-SEARCH-004-FUNC-001~008
    @tag("F-SEARCH-004")
    def test_pagination_by_ten(self):
        def hits(r):  # 고유어가 든 결과 링크 수
            return len([t for t, _h in links(r) if PAGER_WORD in t])

        blog = self.site.index["blog"]
        for i in range(1, L.SEARCH_PER_PAGE + 1):                          # Given: 고유어가 든 글 10개
            make_blog_post(blog, f"pager-{i}", f"{PAGER_WORD} post {i}")
        cases_ten = [  # (tid, page 값, 기대 결과 수) — 결과 10개
            ("T-SEARCH-004-FUNC-001", None, 10),     # 경: 10개 → 1페이지에 모두
            ("T-SEARCH-004-FUNC-002", "2", 10),      # 경: 없는 2페이지 → 마지막(=1)페이지
        ]
        for tid, page, expected in cases_ten:
            with self.subTest(tid=tid):
                r = self.search(PAGER_WORD, **({"page": page} if page else {}))   # When
                self.assertEqual(r.status_code, 200)                                 # Then
                self.assertEqual(hits(r), expected)

        make_blog_post(blog, "pager-11", f"{PAGER_WORD} post 11")          # Given: 11번째 글
        cases_eleven = [  # 결과 11개
            ("T-SEARCH-004-FUNC-003", None, 10),     # 경: 11개 → 1페이지는 10개
            ("T-SEARCH-004-FUNC-004", "2", 1),       # 경: 2페이지에 나머지 1개
            ("T-SEARCH-004-FUNC-005", "abc", 10),    # 비: 숫자가 아님 → 1페이지
            ("T-SEARCH-004-FUNC-006", "0", 1),       # 비: 0 → 마지막 페이지
            ("T-SEARCH-004-FUNC-007", "-1", 1),      # 비: 음수 → 마지막 페이지
            ("T-SEARCH-004-FUNC-008", "99999", 1),   # 비: 아주 큰 수 → 마지막 페이지
        ]
        for tid, page, expected in cases_eleven:
            with self.subTest(tid=tid, page=page):
                r = self.search(PAGER_WORD, **({"page": page} if page else {}))   # When
                self.assertEqual(r.status_code, 200)                                 # Then
                self.assertEqual(hits(r), expected)
