"""LOCATION — 매장 목록 · 상세 · 영업시간 · 영업 상태 · 지도 (notes/FEATURE_CHECKLIST.md 5절).

테스트하지 않는 것:
- 화 · 목요일의 영업 상태(의심 Q-01, D-02): 요일 코드 TUES/THUR와 `%a`(TUE/THU)가 맞지 않아 늘 closed다. 기대값으로 굳히지 않는다.
- 지도 로드(외부 Google API): D-06에 따라 HTML에 지도 영역 · 좌표 · 지도 스크립트가 있는지만 본다.
- `<time datetime="… UTC">` 속성: 보이는 글자만 본다(체크리스트 F-LOCATION-002 비고).
"""
from django.test import tag

from . import legacy as L
from .checks import (element_ids, is_subsequence, link_texts, links, script_srcs, script_texts, texts_in_order,
                     visible_lines, visible_text)
from .factories import add_hours_row, make_location, paragraphs, update_page
from .fixtures import SiteTestCase, freeze_now


class LocationTests(SiteTestCase):

    def loc(self, slug):
        return self.site.locations[slug]

    # 기능: 매장 목록이 이름순이고, 주소와 「Map」 외부 링크가 보인다 · F-LOCATION-001 · T-LOCATION-001-FUNC-001~003
    @tag("F-LOCATION-001")
    def test_location_list(self):
        r = self.get("/locations/")                                         # Given: 표준 트리(매장 4곳) / When: 목록 요청
        self.assertEqual(r.status_code, 200)
        found = links(r)
        with self.subTest(tid="T-LOCATION-001-FUNC-001"):                   # 정: 이름순(Höfn 위치 포함, Q-12는 이 데이터 기준 관측)
            names = [t for t in link_texts(r) if t in L.LOCATION_LIST_ORDER]
            self.assertEqual(names, L.LOCATION_LIST_ORDER)                  # Then: 이름 순서
        with self.subTest(tid="T-LOCATION-001-FUNC-002"):                   # 정: 매장 이름이 상세 화면으로 링크
            for slug, title, _addr, _ll, _h in L.LOCATIONS:
                self.assertIn((title, self.url(self.loc(slug))), found)
        with self.subTest(tid="T-LOCATION-001-FUNC-003"):                   # 정: 주소와 Map 외부 링크(lat_long 원문, 공백 포함)
            text = visible_text(r)
            for _slug, _title, address, lat_long, _h in L.LOCATIONS:
                self.assertIn(" ".join(address.split()), text)
                self.assertIn(("Map", L.LOCATION_MAP_LINK_PREFIX + lat_long), found)

    # 기능: 매장 상세에 요일별 영업시간이 보인다 · F-LOCATION-002 · T-LOCATION-002-FUNC-001~002
    @tag("F-LOCATION-002")
    def test_hours_shown_in_day_order(self):
        cases = [  # (tid, 매장 slug, 기대 줄 목록)
            ("T-LOCATION-002-FUNC-001", "reykjavik",                                    # 정: 7일 전부, sort_order 순(관측)
             [f"{day}: {text}" for day, text in L.REYKJAVIK_HOURS_TEXT]),
            ("T-LOCATION-002-FUNC-002", "london", ["FRI: Closed"]),      # 상: closed=True → Closed(Vik 금요일)
        ]
        for tid, slug, expected in cases:
            with self.subTest(tid=tid):
                r = self.get(self.url(self.loc(slug)))                          # When: 매장 상세
                self.assertEqual(r.status_code, 200)
                self.assertIn("Opening hours", visible_text(r))                 # Then: 영업시간 블록과
                self.assertTrue(texts_in_order(expected, r), visible_text(r))   #       요일 줄이 이 순서로

    # 기능: 매장 상세에 요일별 영업시간이 보인다 · F-LOCATION-002 · T-LOCATION-002-FUNC-003~004
    @tag("F-LOCATION-002")
    def test_hours_edge_rows(self):
        parent = self.site.index["locations"]
        noon, midnight = L.HOURS_TIME_TEXT_EDGE["12:00"], L.HOURS_TIME_TEXT_EDGE["00:00"]
        edge = make_location(parent, "edge-hours", "Edge Hours", address="Edge 1", hours={"MON": ("00:00", "12:00")})
        blank = make_location(parent, "blank-hours", "Blank Hours", address="Blank 1", hours=None)
        add_hours_row(blank, "MON", opening=None, closing=None, closed=False)
        cases = [  # (tid, 매장, 기대 줄)
            ("T-LOCATION-002-FUNC-003", edge, f"MON: {midnight} - {noon}"),   # 경: 00:00 → midnight, 12:00 → noon
            ("T-LOCATION-002-FUNC-004", blank, "MON: -"),                      # 경: closed=False인데 시간이 비면 「 - 」만
        ]
        for tid, page, expected in cases:
            with self.subTest(tid=tid):
                r = self.get(self.url(page))                                    # When: 매장 상세
                self.assertEqual(r.status_code, 200)
                self.assertTrue(texts_in_order([expected], r), visible_text(r))  # Then: 그 줄

    # 기능: 매장 상세에 요일별 영업시간이 보인다 · F-LOCATION-002 · T-LOCATION-002-FUNC-005
    @tag("F-LOCATION-002")
    def test_no_hours_no_block(self):
        with self.subTest(tid="T-LOCATION-002-FUNC-005"):                    # 누: 영업시간 행 0개
            page = make_location(self.site.index["locations"], "no-hours", "No Hours", address="None 1",
                                 hours=None)                                    # Given
            r = self.get(self.url(page))                                        # When
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("Opening hours", visible_text(r))                  # Then: 블록이 없다

    # 기능: 매장 상세에 지금 영업 상태 문구가 보인다 · F-LOCATION-003 · T-LOCATION-003-FUNC-001~008
    @tag("F-LOCATION-003")
    def test_open_status_follows_hours(self):
        cases = [  # (tid, 매장 slug, 시각, 기대) — 화 · 목요일 행은 의심 Q-01이라 넣지 않는다
            ("T-LOCATION-003-FUNC-001", "reykjavik", dict(day="MON", at="09:00:00"), "open"),    # 정/경: 여는 시각
            ("T-LOCATION-003-FUNC-002", "reykjavik", dict(day="WED", at="06:00:00"), "open"),    # 정: 다른 요일의 여는 시각
            ("T-LOCATION-003-FUNC-003", "reykjavik", dict(day="MON", at="08:59:59"), "closed"),  # 경: 여는 시각 1초 전
            ("T-LOCATION-003-FUNC-004", "reykjavik", dict(day="MON", at="18:00:00"), "open"),    # 경: 닫는 시각(포함)
            ("T-LOCATION-003-FUNC-005", "reykjavik", dict(day="MON", at="18:00:01"), "closed"),  # 경: 닫는 시각 1초 뒤
            ("T-LOCATION-003-FUNC-006", "reykjavik", dict(day="SUN", at="10:00:00"), "closed"),  # 상: 휴무 요일
            ("T-LOCATION-003-FUNC-007", "london", dict(day="SUN", at="10:00:00"), "open"),       # 상: Vik 일요일 영업
            ("T-LOCATION-003-FUNC-008", "london", dict(day="FRI", at="10:00:00"), "closed"),     # 상: Vik 금요일 휴무
        ]
        other = {"open": "closed", "closed": "open"}
        for tid, slug, given, expected in cases:
            with self.subTest(tid=tid):
                with freeze_now(**given):                                       # Given: 시각 고정
                    r = self.get(self.url(self.loc(slug)))                      # When: 매장 상세
                text = visible_text(r)
                self.assertIn(L.STATUS_TEXT[expected], text)                    # Then: 기대 문구가 보이고
                self.assertNotIn(L.STATUS_TEXT[other[expected]], text)          #       반대 문구는 없다

    # 기능: 매장 상세에 주소(줄바꿈 유지), 소개, 본문이 보인다 · F-LOCATION-004 · T-LOCATION-004-FUNC-001~002
    @tag("F-LOCATION-004")
    def test_address_intro_body(self):
        page = self.loc("reykjavik")
        body_text = "Reykjavik location body paragraph."
        update_page(page, body=paragraphs(f"<p>{body_text}</p>"))               # Given: 본문 블록이 있는 매장
        r = self.get(self.url(page))                                            # When: 매장 상세
        self.assertEqual(r.status_code, 200)
        with self.subTest(tid="T-LOCATION-004-FUNC-001"):                       # 정: 주소가 줄바꿈 그대로
            lines = visible_lines(r)
            self.assertIn("Address", lines)
            self.assertTrue(is_subsequence(L.REYKJAVIK_ADDRESS_LINES, lines), lines)
        with self.subTest(tid="T-LOCATION-004-FUNC-002"):                       # 정: 소개와 본문
            text = visible_text(r)
            self.assertIn(page.introduction, text)
            self.assertIn(body_text, text)

    # 기능: 매장 상세에 lat/long 위치의 Google 지도가 나온다 · F-LOCATION-005 · T-LOCATION-005-FUNC-001
    @tag("F-LOCATION-005")
    def test_map_area_and_coords(self):
        with self.subTest(tid="T-LOCATION-005-FUNC-001"):                       # 정: D-06 — HTML에 지도 영역과 좌표만
            r = self.get(self.url(self.loc("reykjavik")))                       # When: 매장 상세
            self.assertIn("map", element_ids(r))                                # Then: 지도 영역
            lat, lng = L.REYKJAVIK_MAP_COORDS
            scripts = " ".join(script_texts(r))
            self.assertIn(lat, scripts)                                         #       좌표
            self.assertIn(lng, scripts)
            self.assertTrue(any(L.GOOGLE_MAPS_JS_HOST in s for s in script_srcs(r)), script_srcs(r))  # 지도 스크립트
