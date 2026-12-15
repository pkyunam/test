"""BREAD — 빵 (notes/FEATURE_CHECKLIST.md 4절).

테스트하지 않는 것: 빵 페이지 링크의 모양(`?page=&amp;page=N`)과 1페이지일 때 페이지 영역 표시는 의심 Q-06이라 보지 않는다.
「보이는 대표 이미지가 1장」(F-BREAD-003)은 브라우저가 필요해 ui_tests/에서 본다.
"""
import datetime
import re

from django.test import tag

from .checks import images, links, order_of, visible_text
from .factories import fresh, make_bread, unpublish
from .fixtures import SiteTestCase

# F-BREAD-001: 실사이트 관측 순서(체크리스트 4절 표)를 축소판 빵 5개로 좁힌 것
BREAD_ORDER = ["Bhakri", "Arepa", "Appam", "Anpan", "Anadama"]
BREAD_CARDS = [  # (tid, 카드 링크 글자 = 「이름 Origin 원산지 Type 종류」, href) — 체크리스트 관측값
    ("T-BREAD-001-FUNC-002", "Bhakri Origin India Pakistan Type Unleavened Flatbread", "/breads/bhakri/"),
    ("T-BREAD-001-FUNC-003", "Arepa Origin South America (Northern) Type Cornbread", "/breads/arepa/"),
    ("T-BREAD-001-FUNC-004", "Appam Origin India (Kerala) Sri Lanka Type Varies widely", "/breads/appam-hoppers/"),
    ("T-BREAD-001-FUNC-005", "Anpan Origin Japan Type Sweet bun", "/breads/anpan/"),
    ("T-BREAD-001-FUNC-006", "Anadama Origin United States (New England) Type Yeast bread", "/breads/anadama-bread/"),
]
_CARD_HREF = re.compile(r"^/breads/[^/]+/$")
_LATER = datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)  # 축소판 빵(2019)보다 나중


class BreadTests(SiteTestCase):

    def _card_hrefs(self, resp):
        """빵 카드 링크의 href(문서 순서)."""
        return [href for _t, href in links(resp) if href and _CARD_HREF.match(href)]

    # 기능: 빵 목록에 빵마다 이름, 원산지, 종류가 최초 발행 최신순으로 보인다 · F-BREAD-001 · T-BREAD-001-FUNC-001~006
    @tag("F-BREAD-001")
    def test_list_newest_first_with_meta(self):
        r = self.get("/breads/")                                               # When: 빵 목록
        self.assertEqual(r.status_code, 200)
        with self.subTest(tid="T-BREAD-001-FUNC-001"):                        # 정: 최초 발행 최신순
            self.assertEqual(order_of(BREAD_ORDER, r), BREAD_ORDER)
        found = links(r)
        for tid, card, href in BREAD_CARDS:                                    # 정 · 경: 원산지 줄바꿈은 공백으로
            with self.subTest(tid=tid):
                self.assertIn((card, href), found)                             # Then: 이름 · Origin · Type

    # 기능: 빵 목록에 빵마다 이름, 원산지, 종류가 최초 발행 최신순으로 보인다 · F-BREAD-001 · T-BREAD-001-FUNC-007, T-BREAD-001-INT-001
    @tag("F-BREAD-001")
    def test_list_follows_data_state(self):
        # subTest 사이에는 롤백이 없으므로 앞 행의 변형이 누적된다
        with self.subTest(tid="T-BREAD-001-FUNC-007"):                        # 누: origin · type NULL → 그 줄이 없다
            bread = make_bread(fresh(self.site.index["breads"]), "plain-roll", "Plain Roll", published_at=_LATER,
                               image_title="Bhakri")                           # Given
            r = self.get("/breads/")                                           # When
            self.assertIn(("Plain Roll", self.url(bread)), links(r))           # Then: 카드에 이름만
            self.assertEqual(order_of(["Plain Roll"] + BREAD_ORDER, r), ["Plain Roll"] + BREAD_ORDER)
        with self.subTest(tid="T-BREAD-001-INT-001"):                         # 상: 비공개 빵은 빠진다
            unpublish(fresh(self.site.breads["arepa"]))                             # Given
            r = self.get("/breads/")                                           # When
            self.assertNotIn("/breads/arepa/", self._card_hrefs(r))            # Then
            self.assertEqual(order_of(BREAD_ORDER, r), [b for b in BREAD_ORDER if b != "Arepa"])

    # 기능: 빵이 12개를 넘으면 12개씩 페이지가 나뉜다 · F-BREAD-002 · T-BREAD-002-FUNC-001~008
    @tag("F-BREAD-002")
    def test_pagination_12_per_page(self):
        parent = fresh(self.site.index["breads"])
        oldest = "/breads/anadama-bread/"                                      # 최초 발행이 가장 이른 빵
        for i in range(1, 8):                                                  # Given: 축소판 5개 + 7개 = 12개
            make_bread(parent, f"extra-{i:02d}", f"Extra {i:02d}", origin="Japan", bread_type="Sweet bun",
                       published_at=_LATER + datetime.timedelta(days=i), image_title="Bhakri")
        # subTest 사이에는 롤백이 없으므로 앞 행의 변형이 누적된다
        at_12 = [  # (tid, 쿼리) — 12개에서는 한 페이지
            ("T-BREAD-002-FUNC-001", ""),          # 경: 12개 → 1페이지에 12개
            ("T-BREAD-002-FUNC-002", "?page=2"),   # 경: 범위 밖 → 마지막(=1) 페이지
        ]
        for tid, query in at_12:
            with self.subTest(tid=tid):
                r = self.get(f"/breads/{query}")                               # When
                self.assertEqual(r.status_code, 200)                           # Then
                hrefs = self._card_hrefs(r)
                self.assertEqual(len(hrefs), 12)
                self.assertIn(oldest, hrefs)
        make_bread(parent, "extra-08", "Extra 08", origin="Japan", bread_type="Sweet bun",
                   published_at=_LATER + datetime.timedelta(days=8), image_title="Bhakri")  # Given: 13개
        at_13 = [  # (tid, 쿼리, 보일 카드 수, 가장 이른 빵이 보이는가)
            ("T-BREAD-002-FUNC-003", "", 12, False),             # 경: 13개 → 1페이지 12개
            ("T-BREAD-002-FUNC-004", "?page=2", 1, True),        # 경: 13개 → 2페이지에 나머지 1개
            ("T-BREAD-002-FUNC-005", "?page=abc", 12, False),    # 비: 정수 아님 → 1페이지
            ("T-BREAD-002-FUNC-006", "?page=0", 1, True),        # 비: 범위 밖(0) → 마지막 페이지
            ("T-BREAD-002-FUNC-007", "?page=-1", 1, True),       # 비: 음수 → 마지막 페이지
            ("T-BREAD-002-FUNC-008", "?page=99999", 1, True),    # 비: 아주 큰 수 → 마지막 페이지
        ]
        for tid, query, count, has_oldest in at_13:
            with self.subTest(tid=tid):
                r = self.get(f"/breads/{query}")                               # When
                self.assertEqual(r.status_code, 200)                           # Then
                hrefs = self._card_hrefs(r)
                self.assertEqual(len(hrefs), count)
                self.assertEqual(oldest in hrefs, has_oldest)

    # 기능: 빵 상세에 이름, 이미지, 소개, Origin, Type(과 Ingredients)이 보인다 · F-BREAD-003 · T-BREAD-003-FUNC-001
    @tag("F-BREAD-003")
    def test_detail(self):
        r = self.get("/breads/bhakri/")                                        # When: 빵 상세
        with self.subTest(tid="T-BREAD-003-FUNC-001"):                        # 정: /breads/bhakri/
            self.assertEqual(r.status_code, 200)
            text = visible_text(r)                                             # Then: 보이는 글자
            for piece in ["Bhakri", "Bhakri is a round flat unleavened bread", "Origin India Pakistan",
                          "Type Unleavened Flatbread"]:
                self.assertIn(piece, text)
            self.assertNotIn("Ingredients", text)                              # 상: 실데이터는 재료 0개
            self.assertTrue(any(src.startswith("/media/") and alt == "Bhakri" for src, alt in images(r)),
                            images(r))                                         # 대표 이미지(/media/ 아래, alt)

    # 기능: 빵 상세에 이름, 이미지, 소개, Origin, Type(과 Ingredients)이 보인다 · F-BREAD-003 · T-BREAD-003-FUNC-002~003
    @tag("F-BREAD-003")
    def test_detail_ingredients_and_missing_meta(self):
        bread = make_bread(fresh(self.site.index["breads"]), "plain-roll", "Plain Roll", published_at=_LATER,
                           ingredients=("Flour", "Water"))                     # Given: 재료 2개, origin · type 없음
        r = self.get(self.url(bread))                                          # When
        self.assertEqual(r.status_code, 200)
        text = visible_text(r)
        with self.subTest(tid="T-BREAD-003-FUNC-002"):                        # 상: 재료가 있으면 이름이 나열된다(미관측)
            self.assertIn("Ingredients", text)
            self.assertIn("Flour", text)
            self.assertIn("Water", text)
        with self.subTest(tid="T-BREAD-003-FUNC-003"):                        # 누: origin · type NULL → 그 블록이 없다
            self.assertIn("Plain Roll", text)
            self.assertNotIn("Origin", text)
            self.assertNotIn("Type", text)
