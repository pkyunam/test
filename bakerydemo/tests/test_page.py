"""PAGE — 일반 · 갤러리 · 공통 블록 · 오류 화면 (notes/FEATURE_CHECKLIST.md 8절).

축소판 트리(build_site) 기준이다. 실데이터의 정확한 개수(갤러리 11장, sitemap 30개)는 DB 사본 스냅샷(harness/)이 본다.
테스트하지 않는 것: F-PAGE-006(`/media/` 파일 서빙)은 DEBUG 전용이라 제외(D-06). 대신 화면의 img src가 `/media/` 아래인지는
각 화면 테스트에서 본다. Q-11(캡션이 비어도 ` - `가 나옴)과 Q-12(갤러리 정렬)는 기대값으로 굳히지 않는다.
"""
from django.test import tag

from . import legacy as L
from .checks import media_image_alts, media_images, sitemap_paths, visible_text
from .factories import make_collection, streamfield, unpublish, update_page
from .fixtures import SiteTestCase


class PageTests(SiteTestCase):

    # 기능: 갤러리 화면에 「Bakeries」 컬렉션 이미지 11장이 제목 캡션과 함께 보인다 · F-PAGE-001 · T-PAGE-001-FUNC-001~003
    @tag("F-PAGE-001")
    def test_gallery(self):
        with self.subTest(tid="T-PAGE-001-FUNC-001"):                     # 정: 제목 · 소개 · 컬렉션 이미지(축소판 3장)
            r = self.get("/gallery/")                                      # When: 갤러리 요청
            self.assertEqual(r.status_code, 200)
            text = visible_text(r)                                         # Then
            self.assertIn(L.INDEX["gallery"][1], text)
            self.assertIn(L.INDEX["gallery"][3], text)
            for caption in L.GALLERY_IMAGES:                               # 캡션은 집합으로 본다(Q-12: 순서 미정)
                self.assertIn(caption, text)
            self.assertEqual(len(media_images(r)), len(L.GALLERY_IMAGES))
        with self.subTest(tid="T-PAGE-001-FUNC-002"):                     # 상: 다른 컬렉션 이미지는 나오지 않는다
            text = visible_text(self.get("/gallery/"))                     # Given: Sprint Crew · Misc Breads는 기본 컬렉션
            for other in (L.ABOUT["image"], L.HOME_PROMO_ALT):
                self.assertNotIn(other, text)
        with self.subTest(tid="T-PAGE-001-FUNC-003"):                     # 누: 컬렉션이 비면 0장
            update_page(self.site.gallery, collection=make_collection("Empty Test Collection"))  # Given
            r = self.get("/gallery/")                                      # When
            self.assertEqual(r.status_code, 200)                           # Then: 오류 없이 0장
            self.assertEqual(media_images(r), [])
            text = visible_text(r)
            for caption in L.GALLERY_IMAGES:
                self.assertNotIn(caption, text)

    # 기능: About 화면에 이미지, 제목, 본문이 보인다 · F-PAGE-002 · T-PAGE-002-FUNC-001
    @tag("F-PAGE-002")
    def test_about(self):
        with self.subTest(tid="T-PAGE-002-FUNC-001"):                     # 정: 이미지 · 제목 · 본문
            r = self.get("/about/")                                        # When: About 요청
            self.assertEqual(r.status_code, 200)
            self.assertIn(L.ABOUT["image"], media_image_alts(r))           # Then: /media/ 아래 img, alt
            text = visible_text(r)
            self.assertIn(L.INDEX["about"][1], text)
            self.assertIn(L.ABOUT["heading"], text)

    # 기능: 본문 블록(문단, 제목 h2~h4, 이미지와 캡션, 인용문)이 그려진다 · F-PAGE-003 · T-PAGE-003-INT-001~004
    @tag("F-PAGE-003")
    def test_body_blocks(self):
        with self.subTest(tid="T-PAGE-003-INT-001"):                      # 정: 문단(StandardPage)
            self.assertIn(L.ABOUT["heading"], visible_text(self.get("/about/")))
        with self.subTest(tid="T-PAGE-003-INT-002"):                      # 정: 제목 블록 h3(원본 DB에 쓰인 크기만, LocationPage)
            heading = L.LOCATION_H3_HEADINGS["new-york"]
            update_page(self.site.locations["new-york"],                   # Given: 원본과 같은 제목 블록
                        body=streamfield(("heading_block", {"heading_text": heading, "size": "h3"})))
            r = self.get("/locations/new-york/")                           # When
            self.assertEqual(r.status_code, 200)
            self.assertIn(heading, visible_text(r))                        # Then: 제목 글자
        with self.subTest(tid="T-PAGE-003-INT-003"):                      # 정: 이미지 블록과 캡션 · 출처(BlogPage)
            c = L.BLOG_BODY["joy-baking-soda"]
            r = self.get("/blog/joy-baking-soda/")
            text = visible_text(r)
            self.assertIn(c["caption"], text)
            self.assertIn(c["attribution"], text)
            self.assertIn(c["image"], media_image_alts(r))
        with self.subTest(tid="T-PAGE-003-INT-004"):                      # 정: 인용문과 출처(BlogPage)
            q = L.BLOG_BODY["sliced-bread"]
            text = visible_text(self.get("/blog/sliced-bread/"))
            self.assertIn(q["quote"], text)
            self.assertIn(q["quote_by"], text)

    # 기능: 없는 주소는 「Page not found」 화면과 404 상태를 낸다 · F-PAGE-004 · T-PAGE-004-FUNC-001
    @tag("F-PAGE-004")
    def test_not_found(self):
        with self.subTest(tid="T-PAGE-004-FUNC-001"):                     # 비: 없는 주소(DEBUG=False)
            r = self.get("/nope/")                                         # When
            self.assertEqual(r.status_code, 404)                           # Then: 상태 코드와 보이는 문구
            text = visible_text(r)
            for piece in L.NOT_FOUND_TEXTS:
                self.assertIn(piece, text)

    # 기능: `/sitemap.xml`에 공개 페이지 30개의 주소가 나온다 · F-PAGE-005 · T-PAGE-005-FUNC-001 · T-PAGE-005-INT-001
    @tag("F-PAGE-005")
    def test_sitemap(self):
        # 축소판 트리의 live 페이지(홈 + 1단 6 + 빵 · 매장 · 글) 경로 집합. 실데이터 30개는 스냅샷이 본다.
        s = self.site
        live = [s.home, *s.index.values(), *s.breads.values(), *s.locations.values(), *s.posts.values()]
        expected = {self.url(p) for p in live}
        with self.subTest(tid="T-PAGE-005-FUNC-001"):                     # 정: live 페이지 전체, 경로 집합
            r = self.get("/sitemap.xml")                                   # When
            self.assertEqual(r.status_code, 200)                           # Then
            self.assertTrue(r["Content-Type"].startswith("application/xml"), r["Content-Type"])
            paths = sitemap_paths(r)
            self.assertEqual(len(paths), len(set(paths)), paths)           # 중복 없음
            self.assertEqual(set(paths), expected)
        with self.subTest(tid="T-PAGE-005-INT-001"):                      # 상: 비공개 페이지는 빠진다
            gone = self.url(s.breads["bhakri"])
            unpublish(s.breads["bhakri"])                                  # Given
            paths = sitemap_paths(self.get("/sitemap.xml"))                # When
            self.assertNotIn(gone, paths)                                  # Then
            self.assertEqual(set(paths), expected - {gone})
