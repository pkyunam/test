"""API — `/api/v2/` (notes/FEATURE_CHECKLIST.md 9절) — Factory(축소판 트리)로 볼 수 있는 부분.

D-04: Factory 테스트에서 URL은 경로만 본다. D-05: 레거시 키는 모두 있고 값이 같아야 한다(새 키는 허용).
오류 응답은 상태 코드와 `message` 키만 본다.
테스트하지 않는 것: 실데이터의 값(id, 개수 30 · 37, :8000 절대 URL — F-API-001/002/005의 값)은
DB 사본 스냅샷(harness/)이 본다(D-03). Q-13(`/pages/abc/`가 HTML 404)은 의심이라 굳히지 않는다.
"""
from django.test import tag

from . import legacy as L
from .checks import api_item_paths, api_json, path_of, redirect_path
from .compat import Page
from .fixtures import SiteTestCase

API = "/api/v2/pages/"
FORM_MAIL_KEYS = ["to_address", "from_address", "subject"]  # F-API-007: 나오면 안 되는 키
FIELDS_STAR_EXTRA = ["show_in_menus", "seo_title", "search_description", "alias_of"]  # F-API-003: ?fields=* 목록 meta


class ApiTests(SiteTestCase):

    def api(self, path=API, **params):
        r = self.client.get(path, params)
        return r, (api_json(r) if r.get("Content-Type", "").startswith("application/json") else None)

    # 기능: `/api/v2/pages/` 목록의 항목 이름과 값이 그대로다 · F-API-001 · T-API-001-FUNC-001~003
    @tag("F-API-001")
    def test_page_list_keys(self):
        r, body = self.api()                                               # When: 기본 목록
        with self.subTest(tid="T-API-001-FUNC-001"):                       # 정: 최상위와 항목의 레거시 키
            self.assertEqual(r.status_code, 200)
            self.assertIn("total_count", body["meta"])
            for item in body["items"]:
                for key in ("id", "title", "meta"):
                    self.assertIn(key, item)
                for key in L.API_PAGE_LIST_META_KEYS:
                    self.assertIn(key, item["meta"], item["meta"])
        with self.subTest(tid="T-API-001-FUNC-002"):                       # 경: 기본 limit 20(축소판 페이지는 20개보다 많다)
            self.assertGreater(body["meta"]["total_count"], L.API_LIMIT_MAX)
            self.assertEqual(len(body["items"]), L.API_LIMIT_MAX)
        with self.subTest(tid="T-API-001-FUNC-003"):                       # 정: 기본 순서는 트리 순서(홈이 먼저), 값은 경로로
            home = body["items"][0]
            self.assertEqual(home["meta"]["type"], "base.HomePage")
            self.assertEqual(path_of(home["meta"]["html_url"]), "/")
            self.assertEqual(path_of(home["meta"]["detail_url"]), f"{API}{home['id']}/")
            self.assertEqual(home["meta"]["locale"], "en")

    # 기능: `/api/v2/pages/{id}/` 상세의 항목 이름과 값이 그대로다 · F-API-002 · T-API-002-FUNC-001~002
    @tag("F-API-002")
    def test_page_detail_keys(self):
        post, blog = self.site.posts["wild-yeast"], self.site.index["blog"]
        with self.subTest(tid="T-API-002-FUNC-001"):                       # 정: 블로그 글 상세
            r, body = self.api(f"{API}{post.id}/")                         # When
            self.assertEqual(r.status_code, 200)
            for key in ("id", "meta", "title"):                            # Then: 레거시 키와 값
                self.assertIn(key, body)
            meta = body["meta"]
            for key in L.API_PAGE_DETAIL_META_KEYS:
                self.assertIn(key, meta, meta)
            self.assertEqual((body["id"], body["title"]), (post.id, "Tracking Wild Yeast"))
            self.assertEqual(meta["type"], "blog.BlogPage")
            self.assertEqual(meta["slug"], "wild-yeast")
            self.assertEqual(path_of(meta["html_url"]), "/blog/wild-yeast/")
            self.assertEqual(path_of(meta["detail_url"]), f"{API}{post.id}/")
            self.assertEqual((meta["show_in_menus"], meta["seo_title"], meta["search_description"], meta["alias_of"]),
                             (False, "", "", None))
            self.assertEqual(meta["locale"], "en")
            parent = meta["parent"]
            self.assertEqual((parent["id"], parent["title"]), (blog.id, "Blog"))
            for key in ("type", "detail_url", "html_url"):
                self.assertIn(key, parent["meta"])
            self.assertEqual(path_of(parent["meta"]["html_url"]), "/blog/")
        with self.subTest(tid="T-API-002-FUNC-002"):                       # 경: 홈의 parent는 null
            r, body = self.api(f"{API}{self.site.home.id}/")
            self.assertEqual(r.status_code, 200)
            self.assertIsNone(body["meta"]["parent"])

    # 기능: API 조회 파라미터가 같은 결과를 낸다 · F-API-003 · T-API-003-FUNC-001~008
    @tag("F-API-003")
    def test_query_filters(self):
        s = self.site
        cases = [  # (tid, 파라미터, 기대 total_count, 들어 있어야 할 경로) — 개수는 축소판 트리 기준
            ("T-API-003-FUNC-001", {"type": "blog.BlogPage"}, 6, "/blog/wild-yeast/"),                  # 정: 타입
            ("T-API-003-FUNC-002", {"child_of": s.index["blog"].id}, 6, "/blog/wild-yeast/"),           # 정: 자식
            ("T-API-003-FUNC-003", {"descendant_of": s.index["breads"].id}, 5, "/breads/anpan/"),       # 정: 자손
            ("T-API-003-FUNC-004", {"slug": "anpan"}, 1, "/breads/anpan/"),                              # 정: slug
            ("T-API-003-FUNC-005", {"show_in_menus": "true"}, 6, "/about/"),                             # 정: 메뉴 페이지
            ("T-API-003-FUNC-006", {"search": "yeast", "type": "blog.BlogPage"}, 1, "/blog/wild-yeast/"),  # 정: 검색
            ("T-API-003-FUNC-007", {"slug": "no-such-slug"}, 0, None),                                   # 누: 맞는 것 없음
        ]
        for tid, params, total, path in cases:
            with self.subTest(tid=tid, params=params):
                r, body = self.api(**params)                               # When
                self.assertEqual(r.status_code, 200)                       # Then: 개수와 포함 경로
                self.assertEqual(body["meta"]["total_count"], total)
                if path:
                    self.assertIn(path, api_item_paths(r))
        with self.subTest(tid="T-API-003-FUNC-008"):                       # 정: locale=en은 전체와 같다
            _r, all_ = self.api()
            r, body = self.api(locale="en")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(body["meta"]["total_count"], all_["meta"]["total_count"])

    # 기능: API 조회 파라미터가 같은 결과를 낸다 · F-API-003 · T-API-003-FUNC-009~011
    @tag("F-API-003")
    def test_query_fields_and_order(self):
        with self.subTest(tid="T-API-003-FUNC-009"):                       # 정: fields=* → 목록 meta에 상세 키가 더해진다
            r, body = self.api(fields="*")
            self.assertEqual(r.status_code, 200)
            for item in body["items"]:
                for key in FIELDS_STAR_EXTRA:
                    self.assertIn(key, item["meta"], item["meta"])
        with self.subTest(tid="T-API-003-FUNC-010"):                       # 정: fields=_,title → title만
            r, body = self.api(fields="_,title")
            self.assertEqual(r.status_code, 200)
            for item in body["items"]:
                self.assertIn("title", item)
                self.assertNotIn("meta", item)
        with self.subTest(tid="T-API-003-FUNC-011"):                       # 정: order=title → About이 먼저
            r, body = self.api(order="title")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(body["items"][0]["title"], "About")

    # 기능: API 조회 파라미터가 같은 결과를 낸다 · F-API-003 · T-API-003-FUNC-012~015
    @tag("F-API-003")
    def test_query_paging_and_find(self):
        _r, all_ = self.api()
        total = all_["meta"]["total_count"]
        cases = [  # (tid, 파라미터, 기대 항목 수)
            ("T-API-003-FUNC-012", {"limit": "20"}, 20),        # 경: 상한 그대로
            ("T-API-003-FUNC-013", {"limit": "0"}, 0),          # 경: 0개
            ("T-API-003-FUNC-014", {"offset": "99999"}, 0),     # 경: 범위 밖 offset → 빈 목록
        ]
        for tid, params, count in cases:
            with self.subTest(tid=tid, params=params):
                r, body = self.api(**params)                               # When
                self.assertEqual(r.status_code, 200)                       # Then: 항목 수, total은 그대로
                self.assertEqual(len(body["items"]), count)
                self.assertEqual(body["meta"]["total_count"], total)
        with self.subTest(tid="T-API-003-FUNC-015"):                       # 정: find → 그 페이지 상세로 302
            r = self.client.get(f"{API}find/", {"html_path": "/blog/wild-yeast/"})
            self.assertEqual(r.status_code, 302)
            self.assertEqual(redirect_path(r), f"{API}{self.site.posts['wild-yeast'].id}/")

    # 기능: 잘못된 API 요청은 400/404와 JSON `message`로 거절된다 · F-API-004 · T-API-004-FUNC-001~012
    @tag("F-API-004")
    def test_bad_requests_rejected(self):
        root_id = Page.objects.get(depth=1).id
        cases = [  # (tid, 경로, 파라미터, 상태 코드)
            ("T-API-004-FUNC-001", API, {"limit": "21"}, 400),          # 경: 상한 + 1
            ("T-API-004-FUNC-002", API, {"limit": "-1"}, 400),          # 비
            ("T-API-004-FUNC-003", API, {"limit": "abc"}, 400),         # 비
            ("T-API-004-FUNC-004", API, {"offset": "-1"}, 400),         # 비
            ("T-API-004-FUNC-005", API, {"offset": "abc"}, 400),        # 비
            ("T-API-004-FUNC-006", API, {"type": "foo.Bar"}, 400),      # 비: 없는 타입
            ("T-API-004-FUNC-007", API, {"fields": "nope"}, 400),       # 비: 없는 필드
            ("T-API-004-FUNC-008", API, {"unknown": "1"}, 400),         # 비: 모르는 파라미터
            ("T-API-004-FUNC-009", API, {"order": "nope"}, 400),        # 비: 없는 정렬 키
            ("T-API-004-FUNC-010", f"{API}99999/", {}, 404),            # 누: 없는 id
            ("T-API-004-FUNC-011", f"{API}{root_id}/", {}, 404),        # 권: 루트 페이지
            ("T-API-004-FUNC-012", API, {"locale": "de"}, 404),         # 누: 없는 locale
        ]
        for tid, path, params, status in cases:
            with self.subTest(tid=tid, path=path, params=params):
                r, body = self.api(path, **params)                         # When
                self.assertEqual(r.status_code, status)                    # Then: 상태 코드 + message 키
                self.assertIsNotNone(body)
                self.assertIn("message", body)

    # 기능: `/api/v2/images/`의 항목 이름과 값이 그대로다 · F-API-005 · T-API-005-FUNC-001~002
    @tag("F-API-005")
    def test_image_keys(self):
        with self.subTest(tid="T-API-005-FUNC-001"):                       # 정: 목록 항목의 레거시 키
            r, body = self.api("/api/v2/images/")
            self.assertEqual(r.status_code, 200)
            self.assertIn("total_count", body["meta"])
            self.assertTrue(body["items"])
            for item in body["items"]:
                for key in ("id", "title", "meta"):
                    self.assertIn(key, item)
                meta = item["meta"]
                for key in ("type", "detail_url", "tags", "download_url"):
                    self.assertIn(key, meta, meta)
                self.assertEqual(meta["type"], "wagtailimages.Image")
                self.assertTrue(path_of(meta["download_url"]).startswith("/media/original_images/"), meta)
            ids = [item["id"] for item in body["items"]]
            self.assertEqual(ids, sorted(ids))                             # 기본 순서는 id 오름차순
        with self.subTest(tid="T-API-005-FUNC-002"):                       # 정: 상세에는 width와 height가 더 있다
            first = body["items"][0]
            r, detail = self.api(f"/api/v2/images/{first['id']}/")
            self.assertEqual(r.status_code, 200)
            for key in ("width", "height"):
                self.assertIn(key, detail)

    # 기능: `/api/v2/documents/`는 빈 목록이다 · F-API-006 · T-API-006-FUNC-001
    @tag("F-API-006")
    def test_documents_empty(self):
        with self.subTest(tid="T-API-006-FUNC-001"):                       # 누: 문서 0건
            r, body = self.api("/api/v2/documents/")                       # When
            self.assertEqual(r.status_code, 200)                           # Then
            self.assertEqual(body["meta"]["total_count"], 0)
            self.assertEqual(body["items"], [])

    # 기능: API는 문의 폼의 메일 설정을 노출하지 않는다 · F-API-007 · T-API-007-FUNC-001~003
    @tag("F-API-007")
    def test_form_mail_settings_hidden(self):
        form_id = self.site.form.id
        cases = [
            ("T-API-007-FUNC-001", f"{API}{form_id}/", {}),                                 # 권: 상세
            ("T-API-007-FUNC-002", API, {"fields": "*", "slug": "contact-us"}),             # 권: 목록 fields=*
            ("T-API-007-FUNC-003", API, {"fields": "*", "type": "base.FormPage"}),          # 권: 타입 지정 + fields=*
        ]
        for tid, path, params in cases:
            with self.subTest(tid=tid):
                r, body = self.api(path, **params)                         # When
                self.assertEqual(r.status_code, 200)
                objs = body["items"] if "items" in body else [body]
                self.assertTrue(objs)
                for obj in objs:                                           # Then: 메일 키가 어디에도 없다
                    for key in FORM_MAIL_KEYS:
                        self.assertNotIn(key, obj)
                        self.assertNotIn(key, obj.get("meta", {}))
