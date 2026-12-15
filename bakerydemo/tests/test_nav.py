"""NAV — 헤더 · 메뉴 · 공통 틀 (notes/FEATURE_CHECKLIST.md 1절).

테스트하지 않는 것: F-NAV-003(☰ 메뉴)은 브라우저가 필요해 ui_tests/에서 본다.
F-NAV-009(favicon)는 DEBUG 전용이라 제외(D-06).
"""
from django.test import tag

from . import legacy as L
from .checks import is_subsequence, links, page_title, parse, redirect_path, visible_text
from .factories import hide_from_menu, unpublish
from .fixtures import SiteTestCase

MENU_PAGES = ["/", "/breads/", "/blog/wild-yeast/", "/locations/reykjavik/", "/contact-us/", "/about/"]


class NavTests(SiteTestCase):

    # 기능: 모든 화면 위쪽에 로고와 메뉴 6개가 정해진 순서로 나온다 · F-NAV-001 · T-NAV-001-FUNC-001~006
    @tag("F-NAV-001")
    def test_menu_on_every_screen(self):
        cases = [(f"T-NAV-001-FUNC-{i:03d}", path) for i, path in enumerate(MENU_PAGES, start=1)]  # 정: 화면 6종
        for tid, path in cases:
            with self.subTest(tid=tid, path=path):
                r = self.get(path)                                        # When: 화면 요청
                self.assertEqual(r.status_code, 200)
                found = links(r)                                           # Then: 로고 + 메뉴 6개가 이 순서로
                self.assertIn(L.LOGO, found)
                self.assertTrue(is_subsequence(L.MENU, found), found)

    # 기능: 모든 화면 위쪽에 로고와 메뉴 6개가 정해진 순서로 나온다 · F-NAV-001 · T-NAV-001-INT-001~002
    @tag("F-NAV-001")
    def test_menu_follows_page_state(self):
        cases = [  # (tid, 상태 변형, 빠질 메뉴 항목)
            ("T-NAV-001-INT-001", hide_from_menu, ("Gallery", "/gallery/")),   # 상: show_in_menus=False
            ("T-NAV-001-INT-002", unpublish, ("About", "/about/")),            # 상: 비공개
        ]
        removed = []  # subTest 사이에는 롤백이 없으므로 앞 행의 변형이 누적된다
        for tid, change, gone in cases:
            with self.subTest(tid=tid):
                slug = gone[1].strip("/")
                change(self.site.index[slug])                              # Given: 페이지 상태 변형
                removed.append(gone)
                r = self.get("/")                                          # When
                found = links(r)
                self.assertNotIn(gone, found)                              # Then: 그 항목만 빠지고
                rest = [m for m in L.MENU if m not in removed]
                self.assertTrue(is_subsequence(rest, found), found)        #       나머지는 순서 그대로

    # 기능: 지금 보는 화면의 상위 메뉴가 강조(active)된다 · F-NAV-002 · (UI 성격 — 판 중립 셀렉터 미정이라 보류)

    # 기능: 헤더 검색창에 검색어를 넣고 Enter를 누르면 검색 결과 화면으로 간다 · F-NAV-004 · T-NAV-004-FUNC-001~002
    @tag("F-NAV-004")
    def test_header_search_goes_to_results(self):
        r = self.get("/")
        with self.subTest(tid="T-NAV-004-FUNC-001"):                       # 정: 검색 폼이 /search 로 q를 보낸다
            forms = parse(r).forms
            self.assertTrue(any(f.get("action", "").rstrip("/") == "/search" and f.get("method", "").lower() == "get"
                                for f in forms), forms)
            self.assertIn("q", [n for _t, _ty, n, _v in parse(r).fields])
        with self.subTest(tid="T-NAV-004-FUNC-002"):                       # 경: 슬래시 없는 /search → /search/ (쿼리 유지)
            r2 = self.get("/search?q=yeast")
            self.assertIn(r2.status_code, (301, 302))
            self.assertEqual(redirect_path(r2), "/search/?q=yeast")

    # 기능: 상세 화면에 상위 경로 빵 부스러기가 보인다 · F-NAV-005 · T-NAV-005-FUNC-001~003
    @tag("F-NAV-005")
    def test_breadcrumbs(self):
        cases = [  # (tid, 경로, 있어야 할 링크, 마지막 글자)
            ("T-NAV-005-FUNC-001", "/breads/bhakri/", [("Breads", "/breads/")], "Bhakri"),            # 경: 깊이 4
            ("T-NAV-005-FUNC-002", "/blog/wild-yeast/", [("Blog", "/blog/")], "Tracking Wild Yeast"),  # 경: 깊이 4
            ("T-NAV-005-FUNC-003", "/blog/", [], "Blog"),                                          # 경: 깊이 3
        ]
        for tid, path, crumbs, last in cases:
            with self.subTest(tid=tid):
                r = self.get(path)
                found = links(r)
                for crumb in crumbs:
                    self.assertIn(crumb, found)
                self.assertIn(last, visible_text(r))

    # 기능: 모든 화면 아래쪽에 푸터(외부 링크 3개와 저작권 문구)가 보인다 · F-NAV-006 · T-NAV-006-FUNC-001~002
    @tag("F-NAV-006")
    def test_footer(self):
        cases = [("T-NAV-006-FUNC-001", "/"), ("T-NAV-006-FUNC-002", "/blog/wild-yeast/")]  # 정: 화면 2종
        for tid, path in cases:
            with self.subTest(tid=tid):
                r = self.get(path)
                hrefs = [h for _t, h in links(r)]
                for url in L.FOOTER_LINKS:
                    self.assertIn(url, hrefs)
                text = visible_text(r)
                for piece in L.FOOTER_TEXTS:
                    self.assertIn(piece, text)

    # 기능: 브라우저 탭 제목이 「Wagtail demo bakery {seo_title 또는 title}」이다 · F-NAV-007 · T-NAV-007-FUNC-001~003
    @tag("F-NAV-007")
    def test_tab_title(self):
        cases = [
            ("T-NAV-007-FUNC-001", "/", f"{L.TITLE_PREFIX} Home"),                       # 정: seo_title
            ("T-NAV-007-FUNC-002", "/blog/", f"{L.TITLE_PREFIX} Wagtail Bakeries Blog"),  # 정: seo_title
            ("T-NAV-007-FUNC-003", "/breads/bhakri/", f"{L.TITLE_PREFIX} Bhakri"),       # 정: title
        ]
        for tid, path, expected in cases:
            with self.subTest(tid=tid):
                self.assertEqual(page_title(self.get(path)), expected)

    # 기능: 주소 끝에 `/`가 없으면 `/`가 붙은 주소로 옮겨지고, 대소문자는 구분한다 · F-NAV-008 · T-NAV-008-FUNC-001~004
    @tag("F-NAV-008")
    def test_trailing_slash_and_case(self):
        cases = [
            ("T-NAV-008-FUNC-001", "/blog", "redirect", "/blog/"),                  # 경: 슬래시 없음
            ("T-NAV-008-FUNC-002", "/api/v2/pages", "redirect", "/api/v2/pages/"),  # 경: 슬래시 없음(API)
            ("T-NAV-008-FUNC-003", "/Blog/", 404, None),                            # 비: 대소문자
            ("T-NAV-008-FUNC-004", "/home/", 404, None),                            # 비: 홈 slug 경로
        ]
        for tid, path, expected, target in cases:
            with self.subTest(tid=tid):
                r = self.get(path)
                if expected == "redirect":
                    self.assertIn(r.status_code, (301, 302))
                    self.assertEqual(redirect_path(r), target)
                else:
                    self.assertEqual(r.status_code, expected)
