"""레거시(Wagtail 2.16.3) 실측값 — 기대값과 Factory 기본값의 단일 출처.

출처: notes/FEATURE_CHECKLIST.md(2026-12-15 관측)와 원본 DB 읽기 전용 조회.
순서 · 개수 같은 기대값은 계산하지 않고 관측한 그대로 적는다(동어반복 방지).
「의심」(체크리스트 14절)에 걸린 값은 여기에 두지 않는다.
"""
import datetime

# ── 공통 틀 ─────────────────────────────────────────────
LOGO = ("The Wagtail Bakery", "/")
MENU = [  # F-NAV-001: (글자, href) — 트리 순서
    ("Breads", "/breads/"),
    ("Locations", "/locations/"),
    ("Blog", "/blog/"),
    ("Gallery", "/gallery/"),
    ("Contact Us", "/contact-us/"),
    ("About", "/about/"),
]
FOOTER_LINKS = [  # F-NAV-006
    "https://github.com/wagtail/wagtail",
    "https://twitter.com/wagtailcms",
    "https://wagtail.org/",
]
FOOTER_HTML = ("<p>Copyright <b>The Wagtail Bakery</b>, 2019. All rights reserved.<br/>"
               "<i>\"If you read a lot you're well read / If you eat a lot you're well bread.\"</i></p>")
FOOTER_TEXTS = ["Copyright", "The Wagtail Bakery", "2019. All rights reserved.",
                "If you read a lot you're well read / If you eat a lot you're well bread."]
TITLE_PREFIX = "Wagtail demo bakery"  # F-NAV-007

# ── 홈 ─────────────────────────────────────────────────
HOME = dict(
    title="Welcome to the Wagtail Bakery!", slug="home", seo_title="Home",
    hero_text="A sample site designed to demonstrate the capabilities of the Wagtail Content Management System.",
    hero_cta="Learn more about Wagtail",
    promo_title="Our most excellent bread",
    promo_text=("<p>There's a lot that we can say about our bread but frankly we think you need to taste it "
                "to believe it.</p>"),
    body_html='<p><b>Bread</b> is a <a href="https://en.wikipedia.org/wiki/Staple_food">staple food</a> '
              'prepared from a dough of flour and water.</p>',
    featured_section_1_title="Breads", featured_section_2_title="Locations", featured_section_3_title="Blog",
)
HOME_SECTION_LIMITS = {"breads": 4, "locations": 3, "blog": 6}  # home_page.html slice

INDEX = {  # 1단 페이지: slug → (타입 이름, 제목, seo_title, 소개)
    "breads": ("BreadsIndexPage", "Breads", "",
               "We feature outlandishly delicious breads sourced from every continent (except Antarctica)"),
    "locations": ("LocationsIndexPage", "Locations", "",
                  "You can find our fine bakeries in friendly cities all over the world."),
    "blog": ("BlogIndexPage", "Blog", "Wagtail Bakeries Blog", "Welcome to our blog"),
    "gallery": ("GalleryPage", "Gallery", "", "Some of our best-baked images, from around the world."),
    "contact-us": ("FormPage", "Contact Us", "", ""),
    "about": ("StandardPage", "About", "", "Things to know about this demo site"),
}

# ── 사람 · 블로그 ───────────────────────────────────────
PEOPLE = [  # (이름, 성, 직함, 이미지 제목)
    ("Roberta", "Johnson", "Editorial Manager", "Roberta Johnson"),
    ("Olivia", "Ava", "Director", "Olivia Ava"),
    ("Lightnin'", "Hopkins", "Designer", "Lightnin' Hopkins"),
    ("Muddy", "Waters", "Assistant Editor", "Muddy Waters"),  # 어느 글에도 연결되지 않음
]
BLOG_POSTS = [  # 트리 순서. (slug, 제목, 부제, 발행일, 태그, 작성자 순서, 대표 이미지)
    ("wild-yeast", "Tracking Wild Yeast", "The art of cultivating yeast",
     datetime.date(2019, 1, 12), ["fermentation", "yeast"], ["Roberta Johnson"], "Yeast"),
    ("bread-circuses", "Bread and Circuses", "The art of baking",
     datetime.date(2019, 2, 14), ["fire", "yeast"], ["Olivia Ava"], "Bedouins"),
    ("icelandic-baking", "The Great Icelandic Baking Show", "Viking bakeries and Norse donuts",
     datetime.date(2019, 3, 21), ["fermentation", "grain"], ["Lightnin' Hopkins"], "Ølandshvedebrød"),
    ("joy-baking-soda", "The Joy of (Baking) Soda",
     "The ingredients of traditional soda bread are flour, bread soda, salt, and buttermilk.",
     datetime.date(2019, 2, 8), ["grain", "soda", "yeast"], ["Lightnin' Hopkins", "Roberta Johnson"], "Baking Soda"),
    ("sliced-bread", "The Greatest Thing Since Sliced Bread", "Innovation in the brick oven",
     datetime.date(2019, 2, 2), ["baking", "sandwich"], ["Roberta Johnson", "Lightnin' Hopkins"], "Sandwich Bread"),
    ("desserts-benefits", "Desserts with Benefits", "Banana toffee chocolate pie?",
     datetime.date(2019, 2, 24), ["dessert"], ["Olivia Ava"], "Boston Cream Pie"),
]
BLOG_LIST_ORDER = [  # F-BLOG-001: /blog/ 관측 순서(발행일 최신순)
    "The Great Icelandic Baking Show", "Desserts with Benefits", "Bread and Circuses",
    "The Joy of (Baking) Soda", "The Greatest Thing Since Sliced Bread", "Tracking Wild Yeast",
]
BLOG_DATES = {  # F-BLOG-002: 화면에 보이는 날짜 문자열(Django en N j, Y)
    "The Great Icelandic Baking Show": "March 21, 2019",
    "Desserts with Benefits": "Feb. 24, 2019",
    "Bread and Circuses": "Feb. 14, 2019",
    "The Joy of (Baking) Soda": "Feb. 8, 2019",
    "The Greatest Thing Since Sliced Bread": "Feb. 2, 2019",
    "Tracking Wild Yeast": "Jan. 12, 2019",
}
BLOG_TAG_CLOUD = ["baking", "dessert", "fermentation", "fire", "grain", "sandwich", "soda", "yeast"]  # F-BLOG-003
ORPHAN_TAGS = ["pineapple", "bike", "economics", "europe", "pie"]  # 쓰이지 않는 태그
BLOG_EMPTY_TEXT = "Oh, snap. Looks like we were too busy baking to write any blog posts. Sorry."
BLOG_TAG_HEADING = "Viewing all blog posts by"
BLOG_NO_TAG_MESSAGE = 'There are no blog posts tagged with "{tag}"'
BLOG_BODY = {  # 본문 블록 대표값(F-PAGE-003)
    "sliced-bread": dict(
        quote="Vegetables are a must on a diet. I suggest carrot cake, zucchini bread, and pumpkin pie.",
        quote_by="Jim Davis"),
    "joy-baking-soda": dict(caption="Fresh baked", attribution="Creative Commons", image="Breads 6"),
}

# ── 빵 ─────────────────────────────────────────────────
BREADS = [  # 트리 순서. (slug, 이름, 원산지, 종류, first_published_at, 이미지 제목, 소개)
    ("anadama-bread", "Anadama", "United States (New England)", "Yeast bread",
     datetime.datetime(2019, 2, 10, 13, 0, 21, 882000, tzinfo=datetime.timezone.utc), "Anadama_bread",
     "It is not readily agreed exactly when or where the bread originated."),
    ("anpan", "Anpan", "Japan", "Sweet bun",
     datetime.datetime(2019, 2, 10, 13, 0, 21, 931000, tzinfo=datetime.timezone.utc), "Bunanpankatori",
     "Anpan was first made in 1875, during the Meiji period."),
    ("appam-hoppers", "Appam", "India (Kerala)\nSri Lanka", "Varies widely",
     datetime.datetime(2019, 2, 10, 13, 0, 21, 980000, tzinfo=datetime.timezone.utc), "Appam",
     "Appam is a type of pancake made with fermented rice batter and coconut milk."),
    ("arepa", "Arepa", "South America (Northern)", "Cornbread",
     datetime.datetime(2019, 2, 10, 13, 0, 22, 29000, tzinfo=datetime.timezone.utc), "Arepa",
     "Arepa is a type of food made of ground maize dough."),
    ("bhakri", "Bhakri", "India\nPakistan", "Unleavened Flatbread",
     datetime.datetime(2019, 2, 10, 13, 0, 22, 866000, tzinfo=datetime.timezone.utc), "Bhakri",
     "Bhakri is a round flat unleavened bread."),
]
BREADS_PER_PAGE = 12  # F-BREAD-002

# ── 매장 ────────────────────────────────────────────────
DAYS = ["MON", "TUES", "WED", "THUR", "FRI", "SAT", "SUN"]  # DB 코드값 = 화면 표기
LOCATIONS = [  # 트리 순서. (slug, 이름, 주소, lat_long, 영업시간 {요일: (열기, 닫기) | None=휴무})
    ("new-york", "Hof", "Hof 2,\r\nLækjarhús,\r\n785 Öræfi,\r\nIceland", "63.9095213,-16.7093877",
     {"MON": ("08:00", "18:00"), "TUES": ("08:00", "20:00"), "WED": ("08:00", "20:00"),
      "THUR": ("08:00", "17:00"), "FRI": ("08:00", "17:00"), "SAT": None, "SUN": None}),
    ("reykjavik", "Reykjavik", "Laugavegur 36,\r\n101 Reykjavík,\r\nIceland", "64.144018, -21.950953",
     {"MON": ("09:00", "18:00"), "TUES": ("09:00", "20:00"), "WED": ("06:00", "18:00"),
      "THUR": ("09:00", "22:00"), "FRI": ("09:00", "18:00"), "SAT": ("09:00", "13:00"), "SUN": None}),
    ("london", "Vik", "Klettsvegi 1,\r\n870 Vík,\r\nIceland", "63.419061,-19.0064982",
     {"MON": ("06:00", "20:00"), "TUES": ("05:00", "21:00"), "WED": ("08:00", "18:00"),
      "THUR": ("07:00", "19:00"), "FRI": None, "SAT": ("07:00", "19:00"), "SUN": ("09:00", "12:00")}),
    ("hofn", "Höfn", "Hafnarbraut,\r\n780 Höfn í Hornafirði,\r\nIceland", "64.2518583,-15.2037097",
     {"MON": ("09:00", "18:00"), "TUES": ("09:00", "20:00"), "WED": ("06:00", "18:00"),
      "THUR": ("09:00", "22:00"), "FRI": ("09:00", "18:00"), "SAT": ("09:00", "13:00"), "SUN": None}),
]
LOCATION_LIST_ORDER = ["Hof", "Höfn", "Reykjavik", "Vik"]  # F-LOCATION-001: 제목순(이 데이터 기준)
REYKJAVIK_HOURS_TEXT = [  # F-LOCATION-002: 화면 표기(관측)
    ("MON", "9 a.m. - 6 p.m."), ("TUES", "9 a.m. - 8 p.m."), ("WED", "6 a.m. - 6 p.m."),
    ("THUR", "9 a.m. - 10 p.m."), ("FRI", "9 a.m. - 6 p.m."), ("SAT", "9 a.m. - 1 p.m."), ("SUN", "Closed"),
]
STATUS_TEXT = {"open": "This location is currently open", "closed": "Sorry, this location is currently closed"}

# ── 검색 ────────────────────────────────────────────────
SEARCH_LABELS = {"blog": "Blog post:", "bread": "Bread", "location": "Location:"}
SEARCH_EMPTY = "You didn’t search for anything!"
SEARCH_NONE = "No results found"
SEARCH_PER_PAGE = 10

# ── 문의 ────────────────────────────────────────────────
FORM = dict(
    to_address="us@example.com", from_address="you@example.com",
    subject="Contact message from Wagtail Demo site",
    thank_you_text="<p>Thanks!</p><p>We've received your message and will get back to you shortly.</p>",
    body_html="<p>We'd love to hear from you! Drop us a line to let us know what you liked or didn't like.</p>",
)
FORM_FIELDS = [  # (라벨, name, field_type, choices, 기본값, help)
    ("Subject", "subject", "singleline", "", "", ""),
    ("Your Name", "your_name", "singleline", "", "", ""),
    ("Your Email", "your_email", "email", "", "you@example.com", ""),
    ("Purpose", "purpose", "dropdown", "Comment, Question, Feedback", "", ""),
    ("Body", "body", "multiline", "", "", "What's on your mind?"),
]
FORM_THANKS_TEXTS = ["Thanks!", "We've received your message and will get back to you shortly."]
FORM_VALID_POST = {"subject": "Hello", "your_name": "Tester", "your_email": "tester@example.com",
                   "purpose": "Question", "body": "Do you bake rye?"}

# ── 일반 페이지 ──────────────────────────────────────────
GALLERY_COLLECTION = "Bakeries"
GALLERY_IMAGES = ["Breads 1", "Yeast", "Soda Bread"]  # 축소판(실데이터 11장 중 일부)
ABOUT = dict(image="Sprint Crew", heading="Welcome to the Wagtail Demo Site!")
NOT_FOUND_TEXTS = ["Page not found", "Sorry, this page could not be found."]

# ── API · 데이터(원본 DB 기준 — 스냅샷과 DATA 테스트에서 쓴다) ──────────
API_PAGE_LIST_META_KEYS = ["type", "detail_url", "html_url", "slug", "first_published_at", "locale"]
API_PAGE_DETAIL_META_KEYS = ["type", "detail_url", "html_url", "slug", "show_in_menus", "seo_title",
                             "search_description", "first_published_at", "alias_of", "parent", "locale"]
API_LIMIT_MAX = 20

# ── 매장 보충(LOCATION 테스트) ───────────────────────────────
LOCATION_MAP_LINK_PREFIX = "https://google.com/maps/?q="  # F-LOCATION-001: 뒤에 lat_long 원문(공백 포함)
REYKJAVIK_ADDRESS_LINES = ["Laugavegur 36,", "101 Reykjavík,", "Iceland"]  # F-LOCATION-004: 줄바꿈 유지
REYKJAVIK_MAP_COORDS = ("64.144018", "-21.950953")  # F-LOCATION-005: 지도 스크립트의 lat, lng
HOURS_TIME_TEXT_EDGE = {"12:00": "noon", "00:00": "midnight"}  # F-LOCATION-002 경계: 레거시 템플릿 렌더 실측(shell)
GOOGLE_MAPS_JS_HOST = "maps.googleapis.com"  # F-LOCATION-005: 지도 스크립트 출처

# ── 홈 보충(HOME 테스트) ─────────────────────────────────────
HOME_HERO_LINK = ("Learn more about Wagtail", "/about/")  # F-HOME-001
HOME_PROMO_ALT = "Misc Breads"  # F-HOME-002: 프로모 img alt
HOME_PROMO_TEXT = "There's a lot that we can say about our bread"  # F-HOME-002: 홍보 문구 앞부분
HOME_BODY_TEXT = "Bread is a staple food"  # F-HOME-004: 본문 문단 앞부분
HOME_BODY_LINK = ("staple food", "https://en.wikipedia.org/wiki/Staple_food")  # F-HOME-004
HOME_SECTION_BREADS = [  # F-HOME-003 섹션1: 트리 순서 첫 4개 (글자, href)
    ("Anadama", "/breads/anadama-bread/"), ("Anpan", "/breads/anpan/"),
    ("Appam", "/breads/appam-hoppers/"), ("Arepa", "/breads/arepa/"),
]
HOME_SECTION_LOCATIONS = [  # F-HOME-003 섹션2: 트리 순서 첫 3개(slug ≠ 제목, Q-10 비고)
    ("Hof", "/locations/new-york/"), ("Reykjavik", "/locations/reykjavik/"), ("Vik", "/locations/london/"),
]
HOME_SECTION_BLOG = [  # F-HOME-003 섹션3: 트리 순서 6개
    ("Tracking Wild Yeast", "/blog/wild-yeast/"), ("Bread and Circuses", "/blog/bread-circuses/"),
    ("The Great Icelandic Baking Show", "/blog/icelandic-baking/"),
    ("The Joy of (Baking) Soda", "/blog/joy-baking-soda/"),
    ("The Greatest Thing Since Sliced Bread", "/blog/sliced-bread/"),
    ("Desserts with Benefits", "/blog/desserts-benefits/"),
]
HOF_INTRO = ("Pie gingerbread cake caramels chocolate cake tiramisu wafer. Gummi bears chupa chups chocolate. "
             "Topping chupa chups bonbon cake pie caramels. Pie gingerbread cake caramels chocolate cake tiramisu "
             "wafer.")  # 원본 DB Hof.introduction(읽기 전용 shell)
HOF_INTRO_HOME = ("Pie gingerbread cake caramels chocolate cake tiramisu wafer. Gummi bears chupa chups chocolate. "
                  "Topping chupa …")  # F-HOME-003: 레거시 truncatewords:15 실측(shell)

# ── 일반 페이지 보충(PAGE 테스트) ─────────────────────────────
LOCATION_H3_HEADINGS = {  # F-PAGE-003: 원본 DB의 heading_block(전부 h3, 읽기 전용 shell)
    "new-york": "Never say no to more", "london": "Now with sugar", "wellington": "An awesome heading",
}
