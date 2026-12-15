"""SEC — 공개 상태 · 접근 · 보안 응답 (notes/FEATURE_CHECKLIST.md 10절).

판 중립: 리다이렉트는 경로만(D-04), 보안 헤더는 체크리스트가 고정한 두 개만(D-05) 본다.
관리 화면 자체는 범위 밖이다(CLAUDE.md 5절). 로그인으로 옮겨지는 것만 지킨다.
"""
from django.test import tag

from .checks import api_item_paths, api_json, links, redirect_path, sitemap_paths, visible_text
from .factories import restrict, save_draft, unpublish
from .fixtures import SiteTestCase


class SecTests(SiteTestCase):

    def hrefs(self, path):
        return [h for _t, h in links(self.get(path))]

    # 기능: 공개되지 않은(unpublished) 페이지는 어디에도 나오지 않는다 · F-SEC-001 · T-SEC-001-INT-001~007
    @tag("F-SEC-001")
    def test_unpublished_page_is_nowhere(self):
        s = self.site
        gone = {  # 비공개로 바꿀 페이지 → 공개 경로
            "post": (s.posts["bread-circuses"], "/blog/bread-circuses/"),
            "bread": (s.breads["anpan"], "/breads/anpan/"),
            "location": (s.locations["london"], "/locations/london/"),
            "about": (s.about, "/about/"),
        }
        paths = [p for _pg, p in gone.values()]
        before = self.hrefs("/") + self.hrefs("/blog/") + self.hrefs("/breads/") + self.hrefs("/locations/")
        for p in paths:                                                    # Given: 전환 전에는 보인다(전제)
            self.assertIn(p, before)
        ids = {k: pg.id for k, (pg, _p) in gone.items()}
        for page, _p in gone.values():                                     # Given: 공개 → 비공개 전환
            unpublish(page)

        with self.subTest(tid="T-SEC-001-INT-001"):                        # 상: 그 주소는 404
            for p in paths:
                self.assertEqual(self.get(p).status_code, 404, p)
        with self.subTest(tid="T-SEC-001-INT-002"):                        # 상: 위 메뉴에서 빠진다
            self.assertNotIn(("About", "/about/"), links(self.get("/")))
        with self.subTest(tid="T-SEC-001-INT-003"):                        # 상: 홈 섹션(빵 · 매장 · 블로그)에서 빠진다
            home = self.hrefs("/")
            for p in paths[:3]:
                self.assertNotIn(p, home)
        with self.subTest(tid="T-SEC-001-INT-004"):                        # 상: 목록 화면에서 빠진다
            for index, p in (("/blog/", paths[0]), ("/breads/", paths[1]), ("/locations/", paths[2])):
                self.assertNotIn(p, self.hrefs(index), index)
        with self.subTest(tid="T-SEC-001-INT-005"):                        # 상: 검색 결과에서 빠진다
            for q, p in (("Circuses", paths[0]), ("Anpan", paths[1]), ("Klettsvegi", paths[2])):
                self.assertNotIn(p, [h for _t, h in links(self.client.get("/search/", {"q": q}))], q)
        with self.subTest(tid="T-SEC-001-INT-006"):                        # 상: API 목록과 상세에서 빠진다
            for key, (page, p) in gone.items():
                r = self.get(f"/api/v2/pages/?slug={page.slug}")
                self.assertNotIn(p, api_item_paths(r), key)
                self.assertEqual(self.get(f"/api/v2/pages/{ids[key]}/").status_code, 404, key)
        with self.subTest(tid="T-SEC-001-INT-007"):                        # 상: sitemap에서 빠진다
            locs = sitemap_paths(self.get("/sitemap.xml"))
            self.assertIn("/blog/wild-yeast/", locs)                       # 공개 페이지는 남아 있다
            for p in paths:
                self.assertNotIn(p, locs)

    # 기능: 비공개 설정(비밀번호/로그인 제한)된 페이지는 공개로 접근할 수 없다 · F-SEC-002 · T-SEC-002-FUNC-001
    @tag("F-SEC-002")
    def test_restricted_page_hides_content(self):
        secret = "About this demo."                                        # About 본문(공개 상태에서는 보인다)
        self.assertIn(secret, visible_text(self.get("/about/")))           # Given: 제한 전 전제
        restrict(self.site.about)                                          # Given: 비밀번호 제한
        with self.subTest(tid="T-SEC-002-FUNC-001"):                       # 권: 비로그인 접근
            r = self.get("/about/")                                        # When
            self.assertIn(r.status_code, (200, 302))                       # Then: 비밀번호 화면 또는 로그인으로 이동
            self.assertNotIn(secret, visible_text(r))                      #       본문은 보이지 않는다

    # 기능: 저장만 하고 게시하지 않은 수정(draft)은 공개 화면에 나오지 않는다 · F-SEC-003 · T-SEC-003-FUNC-001~003
    @tag("F-SEC-003")
    def test_draft_changes_not_public(self):
        post = self.site.posts["wild-yeast"]
        live_title, draft_title, draft_intro = "Tracking Wild Yeast", "Draft Only Headline", "Draft only intro."
        save_draft(post, title=draft_title, introduction=draft_intro)      # Given: draft만 바꾼다
        cases = [
            ("T-SEC-003-FUNC-001", "/blog/wild-yeast/"),   # 상: 글 상세
            ("T-SEC-003-FUNC-002", "/blog/"),              # 상: 블로그 목록
        ]
        for tid, path in cases:
            with self.subTest(tid=tid):
                text = visible_text(self.get(path))                        # When
                self.assertIn(live_title, text)                            # Then: 공개판만 보인다
                self.assertNotIn(draft_title, text)
                self.assertNotIn(draft_intro, text)
        with self.subTest(tid="T-SEC-003-FUNC-003"):                       # 상: API 상세
            body = api_json(self.get(f"/api/v2/pages/{post.id}/"))
            self.assertEqual(body["title"], live_title)

    # 기능: 관리 화면 주소에 비로그인으로 가면 로그인 화면으로 옮겨진다 · F-SEC-004 · T-SEC-004-FUNC-001~002
    @tag("F-SEC-004")
    def test_admin_redirects_to_login(self):
        cases = [
            ("T-SEC-004-FUNC-001", "/admin/"),          # 권: Wagtail 관리 화면
            ("T-SEC-004-FUNC-002", "/django-admin/"),   # 권: Django 관리 화면
        ]
        for tid, path in cases:
            with self.subTest(tid=tid):
                r = self.get(path)                                         # When: 비로그인 요청
                self.assertEqual(r.status_code, 302)                       # Then: 로그인 경로로
                self.assertIn("login", redirect_path(r))

    # 기능: 응답에 기본 보안 헤더가 붙는다 · F-SEC-005 · T-SEC-005-FUNC-001~003
    @tag("F-SEC-005")
    def test_security_headers(self):
        expected = {"X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"}
        cases = [
            ("T-SEC-005-FUNC-001", "/"),                 # 정: 페이지 화면
            ("T-SEC-005-FUNC-002", "/search/"),          # 정: 검색 뷰
            ("T-SEC-005-FUNC-003", "/api/v2/pages/"),    # 정: API
        ]
        for tid, path in cases:
            with self.subTest(tid=tid):
                r = self.get(path)                                         # When
                for name, value in expected.items():                       # Then: 두 헤더의 값
                    self.assertEqual(r.get(name), value, name)
