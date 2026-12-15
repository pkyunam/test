"""HOME — 홈 화면 (notes/FEATURE_CHECKLIST.md 2절).

축소판 트리(build_site)의 홈을 본다. 섹션 개수 상한(4 · 3 · 6)은 레거시 템플릿의 자르기이고, 자식 수는 축소판 기준
(빵 5 · 매장 4 · 글 6)이다. 히어로 배경 이미지의 rendition 파일 이름은 보지 않는다([판]).
테스트하지 않는 것: Q-10(섹션1 help_text 「three」와 실제 4개의 차이)은 관리 화면 문구라 범위 밖이다.
"""
from django.test import tag

from . import legacy as L
from .checks import is_subsequence, link_texts, links, media_image_alts, visible_text
from .factories import make_blog_post, unpublish, update_page
from .fixtures import SiteTestCase


class HomeTests(SiteTestCase):

    # 기능: 홈 히어로에 제목, 소개 문구, 「Learn more about Wagtail」 링크가 보인다 · F-HOME-001 · T-HOME-001-FUNC-001~002
    @tag("F-HOME-001")
    def test_hero(self):
        with self.subTest(tid="T-HOME-001-FUNC-001"):                     # 정: 제목 · 소개 · 링크
            r = self.get("/")                                              # When: 홈 요청
            self.assertEqual(r.status_code, 200)
            text = visible_text(r)                                         # Then: 보이는 글자와 링크
            self.assertIn(L.HOME["title"], text)
            self.assertIn(L.HOME["hero_text"], text)
            self.assertIn(L.HOME_HERO_LINK, links(r))
        with self.subTest(tid="T-HOME-001-FUNC-002"):                     # 누: hero_cta_link가 없으면 글자만
            update_page(self.site.home, hero_cta_link=None)                # Given: 링크 대상 제거
            r = self.get("/")                                              # When
            self.assertIn(L.HOME["hero_cta"], visible_text(r))             # Then: 글자는 보이고
            self.assertNotIn(L.HOME["hero_cta"], link_texts(r))            #       링크는 없다

    # 기능: 홈 프로모 영역에 이미지, 「Our most excellent bread」, 홍보 문구가 보인다 · F-HOME-002 · T-HOME-002-FUNC-001~002
    @tag("F-HOME-002")
    def test_promo(self):
        with self.subTest(tid="T-HOME-002-FUNC-001"):                     # 정: 이미지 · 제목 · 문구
            r = self.get("/")                                              # When: 홈 요청
            self.assertIn(L.HOME_PROMO_ALT, media_image_alts(r))                # Then: /media/ 아래 img, alt
            text = visible_text(r)
            self.assertIn(L.HOME["promo_title"], text)
            self.assertIn(L.HOME_PROMO_TEXT, text)
        with self.subTest(tid="T-HOME-002-FUNC-002"):                     # 누: 셋 다 없으면 영역이 숨는다
            update_page(self.site.home, promo_image=None, promo_title="", promo_text="")  # Given
            r = self.get("/")                                              # When
            self.assertEqual(r.status_code, 200)                           # Then: 오류 없이 영역만 빠진다
            self.assertNotIn(L.HOME_PROMO_ALT, media_image_alts(r))
            text = visible_text(r)
            self.assertNotIn(L.HOME["promo_title"], text)
            self.assertNotIn(L.HOME_PROMO_TEXT, text)

    # 기능: 홈의 추천 섹션(Breads, Locations, Blog)이 각 화면과 자식 페이지로 링크된다 · F-HOME-003 · T-HOME-003-FUNC-001~004
    @tag("F-HOME-003")
    def test_featured_sections(self):
        r = self.get("/")                                                  # Given: 표준 트리 / When: 홈 요청
        found = links(r)
        cases = [  # (tid, 나와야 할 (글자, href) 순서, 잘려서 빠질 항목)
            ("T-HOME-003-FUNC-001", L.HOME_SECTION_BREADS, ("Bhakri", "/breads/bhakri/")),     # 경: 5개 → 상한 4개
            ("T-HOME-003-FUNC-002", L.HOME_SECTION_LOCATIONS, ("Höfn", "/locations/hofn/")),  # 경: 4개 → 상한 3개
            ("T-HOME-003-FUNC-003", L.HOME_SECTION_BLOG, None),                               # 정: 6개 전부(상한 6)
        ]
        for tid, expected, cut in cases:
            with self.subTest(tid=tid):
                self.assertTrue(is_subsequence(expected, found), found)    # Then: 자식 링크가 트리 순서로
                if cut:
                    self.assertNotIn(cut, found)                           #       상한 다음 항목은 없다
        with self.subTest(tid="T-HOME-003-FUNC-004"):                     # 정: 매장 소개는 15단어 + …
            update_page(self.site.locations["new-york"], introduction=L.HOF_INTRO)  # Given: 원본 소개 문구
            text = visible_text(self.get("/"))                             # When
            self.assertIn(L.HOF_INTRO_HOME, text)                          # Then: 잘린 문구가 보이고
            self.assertNotIn(L.HOF_INTRO, text)                            #       전체 문구는 없다

    # 기능: 홈의 추천 섹션(Breads, Locations, Blog)이 각 화면과 자식 페이지로 링크된다 · F-HOME-003 · T-HOME-003-INT-001~003
    @tag("F-HOME-003")
    def test_featured_sections_follow_data(self):
        with self.subTest(tid="T-HOME-003-INT-001"):                      # 상: 비공개 자식은 빠지고 다음이 올라온다
            unpublish(self.site.breads["anadama-bread"])                   # Given: Anadama 비공개
            found = links(self.get("/"))                                   # When
            self.assertNotIn(L.HOME_SECTION_BREADS[0], found)              # Then
            self.assertTrue(is_subsequence(L.HOME_SECTION_BREADS[1:] + [("Bhakri", "/breads/bhakri/")], found), found)
        with self.subTest(tid="T-HOME-003-INT-002"):                      # 경: 글이 7개면 6개에서 자른다
            extra = make_blog_post(self.site.index["blog"], "seventh-post", "Seventh Test Post")  # Given: 트리 끝에 7번째
            found = links(self.get("/"))                                   # When
            self.assertTrue(is_subsequence(L.HOME_SECTION_BLOG, found), found)  # Then: 앞 6개 그대로
            self.assertNotIn(("Seventh Test Post", extra.url), found)      #       7번째는 없다
        with self.subTest(tid="T-HOME-003-INT-003"):                      # 누: featured_section이 비면 그 섹션이 없다
            update_page(self.site.home, featured_section_2=None)           # Given: 섹션2 연결 해제
            r = self.get("/")                                              # When
            self.assertEqual(r.status_code, 200)
            found = links(r)
            for item in L.HOME_SECTION_LOCATIONS:                          # Then: 매장 링크가 홈에서 사라진다
                self.assertNotIn(item, found)
            self.assertTrue(is_subsequence(L.HOME_SECTION_BLOG, found), found)  # 다른 섹션은 그대로

    # 기능: 홈 본문 문단이 보인다 · F-HOME-004 · T-HOME-004-FUNC-001
    @tag("F-HOME-004")
    def test_body_paragraph(self):
        with self.subTest(tid="T-HOME-004-FUNC-001"):                     # 정: 문단 글자와 내부 링크
            r = self.get("/")                                              # When: 홈 요청
            self.assertIn(L.HOME_BODY_TEXT, visible_text(r))               # Then
            self.assertIn(L.HOME_BODY_LINK, links(r))
