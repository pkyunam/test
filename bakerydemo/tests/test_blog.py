"""BLOG — 블로그 (notes/FEATURE_CHECKLIST.md 3절).

테스트하지 않는 것: F-BLOG-006(태그 화면의 머리 부분)은 의심 Q-02라 기대값으로 굳히지 않는다(D-02).
F-BLOG-004의 태그 화면 글 「순서」도 Q-02라 보지 않고 「글 집합」만 본다.
같은 날짜 글의 순서(Q-12)와 글 화면 태그 버튼의 순서(정렬 없는 쿼리 → 태그 id 순)는 보지 않는다.
상태를 바꾸는 테스트는 fresh()로 DB에서 다시 읽은 페이지를 바꾼다(setUpTestData 객체가 테스트 사이에 공유되기 때문).
"""
from django.test import tag

from . import legacy as L
from .checks import images, links, order_of, redirect_path, visible_text
from .factories import fresh, make_blog_post, make_tag, person_by_name, unpublish
from .fixtures import SiteTestCase

TAG_PREFIX = "/blog/tags/"
NO_MESSAGE = object()  # 다음 화면에 「no blog posts tagged」 메시지가 없어야 한다


class BlogTests(SiteTestCase):

    def _cards(self, resp):
        """블로그 카드: href → 카드 링크 글자(제목 · 소개 · 날짜 · 작성자가 한 링크 안에 있다)."""
        return {href: text for text, href in links(resp) if href and href.startswith("/blog/")
                and not href.startswith(TAG_PREFIX) and href != "/blog/"}

    def _tag_links(self, resp):
        return [(text, href) for text, href in links(resp) if href and href.startswith(TAG_PREFIX)]

    # 기능: 블로그 목록은 발행일 최신순으로 나온다 · F-BLOG-001 · T-BLOG-001-FUNC-001~002
    @tag("F-BLOG-001")
    def test_list_newest_first(self):
        cases = [
            ("T-BLOG-001-FUNC-001", "/blog/"),          # 정: 6개 발행일 최신순
            ("T-BLOG-001-FUNC-002", "/blog/?page=2"),   # 비: 페이지 나눔 없음 → 같은 목록
        ]
        for tid, path in cases:
            with self.subTest(tid=tid):
                r = self.get(path)                                             # When: 목록 요청
                self.assertEqual(r.status_code, 200)                           # Then: 레거시 관측 순서
                self.assertEqual(order_of(L.BLOG_LIST_ORDER, r), L.BLOG_LIST_ORDER)

    # 기능: 블로그 목록은 발행일 최신순으로 나온다 · F-BLOG-001 · T-BLOG-001-FUNC-003~004, T-BLOG-001-INT-001
    @tag("F-BLOG-001")
    def test_list_follows_data_state(self):
        undated = "Undated Loaf"
        # subTest 사이에는 롤백이 없으므로 앞 행의 변형이 누적된다
        with self.subTest(tid="T-BLOG-001-FUNC-003"):                         # 누: date_published NULL → 맨 뒤, 날짜 · by 없음
            post = make_blog_post(fresh(self.site.index["blog"]), "undated-loaf", undated, date_published=None,
                                  authors=["Olivia Ava"], image_title="Yeast")  # Given
            r = self.get("/blog/")                                             # When
            self.assertEqual(order_of(L.BLOG_LIST_ORDER + [undated], r), L.BLOG_LIST_ORDER + [undated])  # Then
            card = self._cards(r)[self.url(post)]
            self.assertIn(undated, card)
            self.assertNotIn(" by ", f" {card} ")
        with self.subTest(tid="T-BLOG-001-INT-001"):                          # 상: 비공개 글은 빠진다
            unpublish(fresh(self.site.posts["bread-circuses"]))                # Given
            r = self.get("/blog/")                                             # When
            expected = [t for t in L.BLOG_LIST_ORDER if t != "Bread and Circuses"] + [undated]
            self.assertEqual(order_of(L.BLOG_LIST_ORDER + [undated], r), expected)  # Then
        with self.subTest(tid="T-BLOG-001-FUNC-004"):                         # 누: 공개 글 0개 → 안내 문구
            for p in list(self.site.posts.values()) + [post]:                  # Given: 모든 글을 비공개
                unpublish(fresh(p))
            r = self.get("/blog/")                                             # When
            self.assertEqual(r.status_code, 200)                               # Then
            self.assertIn(L.BLOG_EMPTY_TEXT, visible_text(r))
            self.assertEqual(order_of(L.BLOG_LIST_ORDER + [undated], r), [])

    # 기능: 블로그 카드에 제목, 소개(15단어), 날짜, 「by 작성자들」이 보인다 · F-BLOG-002 · T-BLOG-002-FUNC-001~003
    @tag("F-BLOG-002")
    def test_card_date_and_authors(self):
        cases = [  # (tid, slug, 제목, 날짜 줄) — 체크리스트 관측 문자열
            ("T-BLOG-002-FUNC-001", "joy-baking-soda", "The Joy of (Baking) Soda",
             "Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson"),                       # 정: 작성자 2명(sort_order)
            ("T-BLOG-002-FUNC-002", "sliced-bread", "The Greatest Thing Since Sliced Bread",
             "Feb. 2, 2019 by Roberta Johnson, Lightnin' Hopkins"),                       # 정: 작성자 순서가 반대인 글
            ("T-BLOG-002-FUNC-003", "icelandic-baking", "The Great Icelandic Baking Show",
             f"{L.BLOG_DATES['The Great Icelandic Baking Show']} by Lightnin' Hopkins"),  # 정: 작성자 1명, 긴 달 이름
        ]
        r = self.get("/blog/")                                                 # When: 목록 요청
        cards = self._cards(r)
        for tid, slug, title, byline in cases:
            with self.subTest(tid=tid):
                card = cards[self.url(self.site.posts[slug])]                  # Then: 카드에 제목과 날짜 줄
                self.assertTrue(card.startswith(title), card)
                self.assertIn(byline, card)

    # 기능: 블로그 카드에 제목, 소개(15단어), 날짜, 「by 작성자들」이 보인다 · F-BLOG-002 · T-BLOG-002-FUNC-004~005
    @tag("F-BLOG-002")
    def test_card_intro_and_no_author(self):
        with self.subTest(tid="T-BLOG-002-FUNC-004"):                         # 경: 소개 20단어 → 15단어까지만
            post = fresh(self.site.posts["wild-yeast"])
            post.introduction = " ".join(f"word{i:02d}" for i in range(1, 21))  # Given
            post.save()
            card = self._cards(self.get("/blog/"))[self.url(post)]            # When
            self.assertIn("word01", card)                                      # Then: 15번째까지 보이고 16번째부터 없다
            self.assertIn("word15", card)
            self.assertNotIn("word16", card)
        with self.subTest(tid="T-BLOG-002-FUNC-005"):                         # 누: 작성자 0명 → 「by」만 남는다
            post = fresh(self.site.posts["desserts-benefits"])
            post.blog_person_relationship = []                                 # Given
            post.save()
            card = self._cards(self.get("/blog/"))[self.url(post)]            # When
            self.assertTrue(card.endswith(f"{L.BLOG_DATES['Desserts with Benefits']} by"), card)  # Then
            self.assertNotIn("Olivia Ava", card)

    # 기능: 블로그 카드에 「by 작성자들」, 글 화면에 작성자가 보인다 · F-BLOG-002 · F-BLOG-007 · T-BLOG-002-INT-001
    @tag("F-BLOG-002", "F-BLOG-007")
    def test_person_rename_changes_list_and_detail(self):
        person = person_by_name("Olivia Ava")                                  # Given: People 이름 변경
        person.last_name = "Smith"
        person.save()
        post = self.site.posts["bread-circuses"]
        with self.subTest(tid="T-BLOG-002-INT-001"):
            card = self._cards(self.get("/blog/"))[self.url(post)]            # When: 목록과 상세
            detail = visible_text(self.get(self.url(post)))
            self.assertIn(f"{L.BLOG_DATES['Bread and Circuses']} by Olivia Smith", card)  # Then: 둘 다 바뀐다
            self.assertIn("Olivia Smith", detail)
            self.assertNotIn("Olivia Ava", card)
            self.assertNotIn("Olivia Ava", detail)

    # 기능: 블로그 목록 위에 쓰이고 있는 태그가 알파벳순 링크로 보인다 · F-BLOG-003 · T-BLOG-003-FUNC-001~003, T-BLOG-003-INT-001
    @tag("F-BLOG-003")
    def test_tag_cloud(self):
        expected = [(t, f"{TAG_PREFIX}{t}") for t in L.BLOG_TAG_CLOUD]        # 관측: href 끝에 / 없음
        # subTest 사이에는 롤백이 없으므로 앞 행의 변형이 누적된다
        with self.subTest(tid="T-BLOG-003-FUNC-001"):                         # 정: 8개 알파벳순
            self.assertEqual(self._tag_links(self.get("/blog/")), expected)
        with self.subTest(tid="T-BLOG-003-FUNC-002"):                         # 상: 쓰이지 않는 태그는 나오지 않는다
            for name in L.ORPHAN_TAGS:                                         # Given
                make_tag(name)
            self.assertEqual(self._tag_links(self.get("/blog/")), expected)    # When · Then
        with self.subTest(tid="T-BLOG-003-INT-001"):                          # 상: 비공개 글의 태그는 나오지 않는다
            unpublish(fresh(self.site.posts["desserts-benefits"]))             # Given: dessert 태그의 유일한 글
            self.assertEqual(self._tag_links(self.get("/blog/")),
                             [x for x in expected if x[0] != "dessert"])
        with self.subTest(tid="T-BLOG-003-FUNC-003"):                         # 누: 공개 글 0개 → 태그 목록 없음
            for p in self.site.posts.values():
                unpublish(fresh(p))
            self.assertEqual(self._tag_links(self.get("/blog/")), [])

    # 기능: 태그를 누르면 그 태그의 글만 남는다 · F-BLOG-004 · T-BLOG-004-FUNC-001~003, T-BLOG-004-INT-001
    @tag("F-BLOG-004")
    def test_tag_filter(self):
        make_tag("pineapple")                                                  # Given: 쓰이지 않는 태그
        cases = [  # (tid, 태그, 남아야 할 글) — 순서는 Q-02라 보지 않는다
            ("T-BLOG-004-FUNC-001", "yeast",
             {"Tracking Wild Yeast", "Bread and Circuses", "The Joy of (Baking) Soda"}),  # 정: 3개
            ("T-BLOG-004-FUNC-002", "dessert", {"Desserts with Benefits"}),            # 정: 1개
            ("T-BLOG-004-FUNC-003", "pineapple", set()),                               # 상: 쓰이지 않는 태그 → 빈 목록
        ]
        for tid, name, present in cases:
            with self.subTest(tid=tid):
                r = self.get(f"{TAG_PREFIX}{name}/")                           # When: 태그 화면
                self.assertEqual(r.status_code, 200)
                text = visible_text(r)                                         # Then: 머리 문구와 글 집합
                self.assertIn(f"{L.BLOG_TAG_HEADING} {name}", text)
                for title in L.BLOG_LIST_ORDER:
                    (self.assertIn if title in present else self.assertNotIn)(title, text)
                if not present:
                    self.assertIn(L.BLOG_EMPTY_TEXT, text)
        with self.subTest(tid="T-BLOG-004-INT-001"):                          # 상: 비공개 글은 빠진다
            unpublish(fresh(self.site.posts["bread-circuses"]))                # Given
            text = visible_text(self.get(f"{TAG_PREFIX}yeast/"))              # When
            self.assertIn("Tracking Wild Yeast", text)                         # Then
            self.assertIn("The Joy of (Baking) Soda", text)
            self.assertNotIn("Bread and Circuses", text)

    # 기능: 태그를 누르면 그 태그의 글만 남는다 · F-BLOG-004 · F-BLOG-003 · F-BLOG-007 · T-BLOG-004-INT-002
    @tag("F-BLOG-004", "F-BLOG-003", "F-BLOG-007")
    def test_tag_added_appears_everywhere(self):
        post = fresh(self.site.posts["desserts-benefits"])
        post.tags.add("pie")                                                   # Given: 글에 태그 추가
        post.save()
        with self.subTest(tid="T-BLOG-004-INT-002"):
            self.assertIn(("pie", f"{TAG_PREFIX}pie"), self._tag_links(self.get("/blog/")))   # Then: 목록 위 태그
            self.assertIn("Desserts with Benefits", visible_text(self.get(f"{TAG_PREFIX}pie/")))  # 태그 화면
            self.assertIn(("pie", f"{TAG_PREFIX}pie"), self._tag_links(self.get(self.url(post))))  # 글 화면

    # 기능: 태그 주소가 잘못되면 블로그 목록으로 돌아가거나 404다 · F-BLOG-005 · T-BLOG-005-FUNC-001~007
    @tag("F-BLOG-005")
    def test_bad_tag_address(self):
        no_tag = L.BLOG_NO_TAG_MESSAGE.split('"')[0].strip()                  # 「There are no blog posts tagged with」
        cases = [  # (tid, 경로, 기대: ("redirect", 다음 화면 메시지 | NO_MESSAGE | None=보지 않음) | 상태 코드)
            ("T-BLOG-005-FUNC-001", "/blog/tags/nonexist/",
             ("redirect", L.BLOG_NO_TAG_MESSAGE.format(tag="nonexist"))),                # 비: 없는 태그
            ("T-BLOG-005-FUNC-002", "/blog/tags/", ("redirect", NO_MESSAGE)),            # 누: 태그 없음 → 메시지 없음
            ("T-BLOG-005-FUNC-003", "/blog/tags/Yeast/", ("redirect", None)),            # 경: 대소문자 다름
            ("T-BLOG-005-FUNC-004", "/blog/tags/a.b/", 404),                             # 비: 형식 오류
            ("T-BLOG-005-FUNC-005", "/blog/tags/%3Cscript%3E/", 404),                    # 비: 형식 오류(꺾쇠)
            ("T-BLOG-005-FUNC-006", "/blog/tags/yeast/extra/", 404),                     # 비: 경로 초과
            ("T-BLOG-005-FUNC-007", "/blog/tags/%EB%B9%B5/",
             ("redirect", L.BLOG_NO_TAG_MESSAGE.format(tag="빵"))),                      # 비: 한글 태그
        ]
        for tid, path, expected in cases:
            with self.subTest(tid=tid):
                r = self.get(path)                                             # When
                if expected == 404:
                    self.assertEqual(r.status_code, 404)                       # Then: 404
                    continue
                self.assertIn(r.status_code, (301, 302))                       # Then: 블로그 목록으로
                self.assertEqual(redirect_path(r), "/blog/")
                _kind, message = expected
                text = visible_text(self.get(redirect_path(r)))                # 다음 화면(메시지는 한 번만 보인다)
                if message is NO_MESSAGE:
                    self.assertNotIn(no_tag, text)
                elif message is not None:
                    self.assertIn(message, text)

    # 기능: 블로그 글 화면에 제목, 부제, 소개, 작성자(아바타와 이름), 날짜, 본문, 태그 버튼이 보인다 · F-BLOG-007 · T-BLOG-007-FUNC-001
    @tag("F-BLOG-007")
    def test_post_detail(self):
        post = self.site.posts["joy-baking-soda"]
        r = self.get(self.url(post))                                           # When: 글 화면
        with self.subTest(tid="T-BLOG-007-FUNC-001"):                         # 정: /blog/joy-baking-soda/
            self.assertEqual(r.status_code, 200)
            text = visible_text(r)                                             # Then: 보이는 글자
            for piece in ["The Joy of (Baking) Soda",
                          "The ingredients of traditional soda bread are flour, bread soda, salt, and buttermilk.",
                          "The Joy of (Baking) Soda introduction.",
                          "Lightnin' Hopkins", "Roberta Johnson", "Feb. 8, 2019",
                          "Baking soda has many names.", "Fresh baked - Creative Commons", "Tagged with:"]:
                self.assertIn(piece, text)
            avatars = [(src, alt) for src, alt in images(r) if alt in ("Lightnin' Hopkins", "Roberta Johnson")]
            self.assertEqual(sorted(alt for _s, alt in avatars), ["Lightnin' Hopkins", "Roberta Johnson"])  # 아바타 2개
            self.assertTrue(all(src.startswith("/media/") for src, _a in avatars), avatars)
            self.assertEqual(sorted(self._tag_links(r)),                       # 태그 버튼 집합(순서는 보지 않음)
                             [("grain", f"{TAG_PREFIX}grain"), ("soda", f"{TAG_PREFIX}soda"),
                              ("yeast", f"{TAG_PREFIX}yeast")])

    # 기능: 블로그 글 화면에 제목, 부제, 소개, 작성자(아바타와 이름), 날짜, 본문, 태그 버튼이 보인다 · F-BLOG-007 · T-BLOG-007-FUNC-002~003
    @tag("F-BLOG-007")
    def test_post_detail_missing_parts(self):
        post = make_blog_post(fresh(self.site.index["blog"]), "plain-loaf", "Plain Loaf",
                              date_published=None)                             # Given: 태그 · 부제 · 이미지 · 작성자 없음
        r = self.get(self.url(post))                                           # When
        with self.subTest(tid="T-BLOG-007-FUNC-002"):                         # 누: 태그 0개 → 「Tagged with」 없음
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("Tagged with", visible_text(r))
            self.assertEqual(self._tag_links(r), [])
        with self.subTest(tid="T-BLOG-007-FUNC-003"):                         # 누: 대표 이미지 · 부제 없음 → 제목은 보인다
            self.assertEqual(r.status_code, 200)
            self.assertIn("Plain Loaf", visible_text(r))
