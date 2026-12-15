# 기능 중심 체크리스트 — bakerydemo 레거시 (Wagtail 2.16.3)

> 상태: **확정 v1 (2026-12-15)**. 가이드 3장 결과물이다. D-01~06은 추천안대로 결정했다(17절). Playwright MCP로 UI 항목을 확인했다.
> 근거: 세 관점(기능 / 연계·데이터·판 민감도 / 보안·비정상 입력) 서브에이전트가 병렬로 분석했고, 메인이 종합했다. 관측 방법은 세 가지다: 레거시 서버(8040)에 보낸 GET, 읽기 전용 `manage.py shell`, 코드(file:line). POST는 하지 않았다.
> 이 단계에서는 테스트 코드, 테스트 데이터, 소스 코드를 만들거나 바꾸지 않았다(가이드 3장 9번).

## 0. 한눈에 보기

- **기능 60개**, DOMAIN 11개. 그중 `request.md`에 있는 것이 19개(★), 없는 것이 41개다. 없는 기능도 「화면이 원본과 같다」는 완료 조건에 들어가므로 함께 지킨다.
- **기대값의 출처**는 레거시 사이트의 실측값이다. 다만 **의심 13건**(9절)은 기대값으로 굳히기 전에 사람이 정한다. 특히 다음 셋이 중요하다.
  - Q-01: 화·목요일 영업 상태가 늘 closed로 나온다.
  - Q-02: 태그 화면의 머리 부분이 비어 있고 순서가 다르다.
  - Q-03: 공백이나 `"`로 검색하면 500 오류가 난다.
- **GET도 원본 DB를 바꾼다.**
  - `?q=`를 붙인 검색은 `Query` 행을 쓴다.
  - 이미지가 있는 화면을 처음 열면 rendition 행과 파일이 생긴다. 분석 중 rendition이 40개에서 62개로 늘었다.
  - 그래서 테스트는 테스트 DB나 DB 사본에서만 돌린다. 레거시 서버에서 `?q=` 검색은 하지 않는다.
- **Site 레코드는 `127.0.0.1:8000`이다.** 그래서 API의 `detail_url`·`html_url`과 sitemap `<loc>`는 실행 포트(8040)가 아니라 :8000을 가리킨다. 비교할 때 이 값을 어떻게 다룰지는 D-04에서 정한다.

### 표기
- `★` = `request.md`에 있는 기능
- `TYPE` = `FUNC`(기능 보존) · `INT`(연계) · `UI`(Playwright 브라우저) · `REG`(버그 재현)
- `[판]` = 판을 올리면 바뀌기 쉬운 부분이다. 판에 중립적인 확인 방법을 함께 적는다.
- `[의심]` = 9절의 Q 번호 참고
- `「추측」` = 직접 관측하지 못한 것
- 커버리지 칸의 약어: 정=정상, 경=경계(직전/직후 포함), 비=비정상, 누=누락, 권=권한, 상=데이터 상태

### 기능 한 줄의 형식
```
### F-{DOMAIN}-{NNN} ★ 기능명 (TYPE)
- 목적 / 사전 조건 / 행동(입력) / 기대 결과(레거시 실측) / 데이터 / 커버리지 / 근거 / 비고
```

---

## 1. NAV — 헤더 · 메뉴 · 공통 틀

### F-NAV-001 ★ 모든 화면 위쪽에 로고와 메뉴 6개가 정해진 순서로 나온다 (FUNC · INT)
- 목적: 홈과 위 메뉴로 모든 화면에 간다.
- 사전 조건: Site 루트(Home) 아래에 live이고 `show_in_menus=True`인 자식 페이지가 있다.
- 행동: 아무 화면이나 `GET`(예: `/`, `/blog/wild-yeast/`)
- 기대: 로고 `The Wagtail Bakery` → `/`. 메뉴(글자 → href)는 Breads `/breads/`, Locations `/locations/`, Blog `/blog/`, Gallery `/gallery/`, Contact Us `/contact-us/`, About `/about/`이고 이 순서(트리 순서)다.
- 데이터: HomePage, 1단 페이지 6개(트리 순서), `show_in_menus`
- 커버리지:
  - 정: 6개가 순서대로 나온다.
  - 상: `show_in_menus=False`인 자식은 메뉴에서 빠진다.
  - 상: 비공개(unpublished) 자식도 빠진다.
  - 경: 메뉴 대상이 0개이면 빈 메뉴가 나오고 오류는 없다.
  - 상: 손자가 `in_menu`이면 드롭다운이 나온다. 지금 데이터에는 0건이라 관측하지 못했다(「추측」).
- 근거: `templates/includes/header.html:7,23-29` · `templates/tags/top_menu.html:4-14` · `base/templatetags/navigation_tags.py:40-55`
- 비고: [판] li의 class(`presentation breads`), `role`, `nav-pills`는 확인하지 않는다. **링크 글자와 href의 순서 목록**만 확인한다.

### F-NAV-002 지금 보는 화면의 상위 메뉴가 강조(active)된다 (FUNC)
- 행동과 기대:
  - `/blog/wild-yeast/` → Blog 항목 active
  - `/breads/bhakri/` → Breads active
  - `/` → active 없음
  - `/search/`와 태그 화면 → active 없음
- 근거: `navigation_tags.py:48-49`(url_path의 앞부분 비교)
- 커버리지: 정(상세 화면 → 부모 메뉴) · 경(`/`) · 상(self가 없는 화면)
- 비고: [판] class 이름은 Bootstrap을 바꾸면 달라질 수 있다. 「활성 항목이 하나이고 그 글자가 무엇인지」만 확인한다. 셀렉터는 4장 기준에서 정한다.

### F-NAV-003 ★ 좁은 화면에서는 ☰ 단추를 눌러야 메뉴가 열린다 (UI)
- 사전 조건: 브라우저 폭 ≤ 767px
- 행동: 처음 화면 → ☰ 클릭 → 다시 ☰ 클릭
- 기대: 처음에는 메뉴 링크가 보이지 않는다 → 클릭하면 6개가 보인다 → 다시 클릭하면 숨는다. 열린 메뉴의 링크를 클릭하면 그 화면으로 간다. 폭 ≥ 768px에서는 ☰와 상관없이 메뉴가 보인다.
- 근거: `header.html:8`(`data-toggle="collapse" data-target="#main-navigation"`) · `base.html:42-43`(jQuery 1.12.4, bootstrap.min.js 3.3.7) · bootstrap.css `@media (min-width:768px)`
- 커버리지: 정(열기/닫기) · 경(767px / 768px) · 비(JS를 불러오지 못하면 열리지 않음)
- 관측(Playwright MCP, 2026-12-15, `/breads/bhakri/`):
  - 400px: 처음에는 메뉴 링크 0개가 보이고 ☰ 단추가 보인다. 클릭하면 Breads, Locations, Blog, Gallery, Contact Us, About 6개가 보인다. 다시 클릭하면 숨는다.
  - 767px: 메뉴가 숨겨져 있고 ☰ 단추가 보인다.
  - 768px: 메뉴가 보이고 ☰ 단추는 숨는다.
- 비고: [판] jQuery와 bootstrap.js를 교체하는 핵심 대상이다. 「보이는지」만 확인하고 class나 `aria-expanded`는 확인하지 않는다.

### F-NAV-004 헤더 검색창에 검색어를 넣고 Enter를 누르면 검색 결과 화면으로 간다 (FUNC · INT)
- 기대: 폼 `action="/search" method="get"`, 입력 이름은 `q`다. `/search?q=x`는 301로 `/search/?q=x`로 가고, 쿼리는 유지된다.
- 근거: `includes/header.html:15-20`
- 커버리지: 정 · 경(슬래시 없는 action → 301)
- 비고: [의심 Q-08] 돋보기 아이콘이 `<a href="#">`라서 클릭해도 검색되지 않는다(UI). 「추측」 `templates/search/search_box.html`(`name="query"`)은 어디서도 include되지 않는 죽은 템플릿이다.

### F-NAV-005 상세 화면에 상위 경로 빵 부스러기가 보인다 (FUNC)
- 기대:
  - `/breads/bhakri/` → Home » Breads(`/breads/`) » Bhakri(링크 없음)
  - `/blog/` → Home » Blog
  - 홈, `/search/`, 태그 화면 → 빵 부스러기 없음
- 근거: `navigation_tags.py:79-91` · `tags/breadcrumbs.html:8-21`
- 커버리지: 경(깊이 2 = 홈 → 없음, 깊이 3 → 2단, 깊이 4 → 3단) · 상(self가 없는 화면)

### F-NAV-006 모든 화면 아래쪽에 푸터(외부 링크 3개와 저작권 문구)가 보인다 (FUNC · INT)
- 기대:
  - 링크: GitHub `https://github.com/wagtail/wagtail`, Twitter `https://twitter.com/wagtailcms`, `https://wagtail.org/`
  - 문구: 「Copyright **The Wagtail Bakery**, 2019. All rights reserved.」, 「"If you read a lot you're well read / If you eat a lot you're well bread."」
- 데이터: FooterText 스니펫(첫 행)
- 커버리지: 정 · 누(FooterText가 0행이면 빈 영역이 나오고 오류는 없다) · 상(2행 이상이면 첫 행만 쓴다. 정렬이 정해지지 않았다 → Q-12)
- 근거: `includes/footer.html:6-32` · `navigation_tags.py:94-102`
- 비고: [판] 아이콘은 FontAwesome 글꼴(`wagtailfontawesome`)로 그린다. 패키지를 교체하는 대상이다. 아이콘이 보이는지는 UI로 확인한다(선택).

### F-NAV-007 브라우저 탭 제목이 「Wagtail demo bakery {seo_title 또는 title}」이다 (FUNC)
- 기대(공백 정규화):
  - 홈 → `Wagtail demo bakery Home`
  - Blog → `Wagtail demo bakery Wagtail Bakeries Blog`
  - Bhakri → `Wagtail demo bakery Bhakri`
  - 검색, 태그, 404 → `Wagtail demo bakery`
- 근거: `includes/head.html:11-22`
- 비고: [의심 Q-04] `404.html`과 `search_results.html`의 `{% block title %}`이 적용되지 않는다.

### F-NAV-008 주소 끝에 `/`가 없으면 `/`가 붙은 주소로 옮겨지고, 대소문자는 구분한다 (FUNC)
- 기대: `/search`, `/api/v2/pages`, `/blog/tags/baking` → 301로 끝에 `/`가 붙은 주소. `/Blog/`, `/home/` → 404
- 커버리지: 경 · 비

### F-NAV-009 `/favicon.ico`가 빵 아이콘으로 간다 (FUNC)
- 기대: 302 → `/static/img/bread-favicon.ico`(200, image/x-icon)
- 근거: `bakerydemo/urls.py:36-42` (**DEBUG일 때만** 있다)
- 비고: DEBUG=False에서는 「추측」 404다. 테스트 환경이 DEBUG=False이므로 이 기능을 테스트에 넣을지는 D-06에서 정한다.

---

## 2. HOME — 홈 화면

### F-HOME-001 홈 히어로에 제목, 소개 문구, 「Learn more about Wagtail」 링크가 보인다 (FUNC)
- 기대: `<h1>Welcome to the Wagtail Bakery!</h1>`, 「A sample site designed to demonstrate the capabilities of the Wagtail Content Management System.」, 링크 → `/about/`
- 커버리지: 정 · 누(hero_cta_link가 없으면 링크 없이 글자만 나온다)
- 근거: `templates/base/home_page.html:7-25`
- 비고: [판] 배경 이미지의 rendition 파일 이름(해시, `fill-1920x600`)은 확인하지 않는다.

### F-HOME-002 홈 프로모 영역에 이미지, 「Our most excellent bread」, 홍보 문구가 보인다 (FUNC)
- 기대: img `alt="Misc Breads"`, `<h3>Our most excellent bread</h3>`, 「There's a lot that we can say about our bread …」
- 커버리지: 정 · 누(셋 다 없으면 영역이 숨는다)
- 근거: `home_page.html:28-37`

### F-HOME-003 ★ 홈의 추천 섹션(Breads, Locations, Blog)이 각 화면과 자식 페이지로 링크된다 (FUNC · INT)
- 기대:
  - 섹션1 Breads: 트리 순서 첫 **4개**(Anadama, Anpan, Appam, Arepa). 링크 예: `/breads/anadama-bread/`
  - 섹션2 Locations: 첫 **3개**(Hof `/locations/new-york/`, Reykjavik, Vik). 소개는 15단어로 자르고 `…`를 붙인다.
  - 섹션3 Blog: **6개**를 트리 순서로(Tracking Wild Yeast, Bread and Circuses, The Great Icelandic Baking Show, The Joy of (Baking) Soda, The Greatest Thing Since Sliced Bread, Desserts with Benefits)
- 데이터: HomePage.featured_section_1/2/3 = Breads(3), Locations(63), Blog(61)
- 커버리지:
  - 정
  - 경: 자식이 5개 이상이면 4개/3개에서 자른다.
  - 상: 비공개 자식은 빠진다(INT).
  - 누: featured_section이 비면 그 섹션이 없다.
- 근거: `home_page.html:39-61, 77-100, 102-122` · 각 Index 모델의 `children()`
- 비고: [의심 Q-10] 섹션1 help_text는 「three」인데 실제로는 4개다. 슬러그와 제목이 다르다(Hof=`new-york`, Vik=`london`, Selfoss=`wellington`). URL 기대값은 slug 기준이다.

### F-HOME-004 홈 본문 문단이 보인다 (FUNC)
- 기대: 「**Bread** is a staple food …」, 내부 링크 `https://en.wikipedia.org/wiki/Staple_food`
- 근거: `home_page.html:65-75`

---

## 3. BLOG — 블로그

### F-BLOG-001 ★ 블로그 목록은 발행일 최신순으로 나온다 (FUNC)
- 행동: `GET /blog/`
- 기대(6개, 순서대로): The Great Icelandic Baking Show(March 21, 2019) → Desserts with Benefits(Feb. 24) → Bread and Circuses(Feb. 14) → The Joy of (Baking) Soda(Feb. 8) → The Greatest Thing Since Sliced Bread(Feb. 2) → Tracking Wild Yeast(Jan. 12, 2019)
- 데이터: BlogPage 6개, `date_published`
- 커버리지:
  - 정
  - 경: 같은 날짜 → 순서가 정해지지 않는다. 테스트 데이터는 날짜를 모두 다르게 둔다(Q-12).
  - 누: `date_published`가 NULL이면 SQLite에서 맨 뒤에 오고, 날짜와 「by」가 빠진다.
  - 상: 비공개 글은 빠진다.
  - 누: 글이 0개이면 「Oh, snap. Looks like we were too busy baking to write any blog posts. Sorry.」
  - 비: `/blog/?page=2` → 200, 같은 목록(페이지 나눔 없음)
- 근거: `blog/models.py:170-175` · `templates/blog/blog_index_page.html:25-47`

### F-BLOG-002 블로그 카드에 제목, 소개(15단어), 날짜, 「by 작성자들」이 보인다 (FUNC · INT)
- 기대 예: `Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson`. 작성자 순서는 관계의 sort_order(Sliced Bread는 `Roberta Johnson, Lightnin' Hopkins`)
- 데이터: People 스니펫, BlogPeopleRelationship(8행)
- 커버리지: 정 · 누(작성자 0명 → 「by 」만 남는다) · 상(People 이름을 바꾸면 목록과 상세 모두 바뀐다 = INT)
- 근거: `blog_index_page.html:34-44` · `blog/models.py:95-107`
- 비고: [판] 날짜 형식 `N j, Y`(「Feb. 8, 2019」)는 `USE_L10N` 제거의 영향을 받을 수 있다. 레거시 실측 문자열을 기대값으로 쓴다.

### F-BLOG-003 블로그 목록 위에 쓰이고 있는 태그가 알파벳순 링크로 보인다 (FUNC)
- 기대: baking, dessert, fermentation, fire, grain, sandwich, soda, yeast(8개). href는 `/blog/tags/baking`처럼 **끝에 `/`가 없어** 301을 거친다.
- 커버리지: 정 · 상(쓰이지 않는 태그 5개(pineapple, bike, economics, europe, pie)는 나오지 않는다) · 상(비공개 글의 태그는 나오지 않는다) · 누(태그 0개 → 목록 없음)
- 근거: `blog/models.py:109-123, 213-219` · `blog_index_page.html:16-22`

### F-BLOG-004 ★ 태그를 누르면 그 태그의 글만 남는다 (FUNC · INT)
- 행동: `GET /blog/tags/yeast/`
- 기대: 「Viewing all blog posts by yeast」, 글 3개(Tracking Wild Yeast, Bread and Circuses, The Joy of (Baking) Soda). 다른 태그의 글은 없다.
- 커버리지:
  - 정: yeast 3개, dessert 1개
  - 상: 쓰이지 않는 태그 `/blog/tags/pineapple/` → 200, 「Oh, snap…」
  - 상: 비공개 글은 빠진다.
- 근거: `blog/models.py:181-198, 206-210`
- 비고: [의심 Q-02] 이 화면의 글 순서는 **트리 순서**(날짜순이 아님)다. 「글 집합」은 확정이고, 「순서」는 사람이 정한다.

### F-BLOG-005 태그 주소가 잘못되면 블로그 목록으로 돌아가거나 404다 (FUNC)
- 기대:
  - 없는 태그 `/blog/tags/nonexist/` → 302 `/blog/` → 다음 화면에 「There are no blog posts tagged with "nonexist"」(따옴표는 `&quot;`로 이스케이프)
  - `/blog/tags/` → 302 `/blog/`(메시지 없음)
  - 대소문자 `/blog/tags/Yeast/` → 302(slug는 정확히 일치해야 한다)
  - 형식 오류 `/blog/tags/a.b/`, `/blog/tags/%3Cscript%3E/`, `/blog/tags/yeast/extra/` → 404
  - 한글 태그(URL 인코딩) → 302, 메시지에 한글이 그대로 나온다.
- 커버리지: 비 · 누 · 경
- 근거: `blog/models.py:181-198` · `includes/messages.html:5`
- 비고: [판] 리다이렉트 Location은 절대 경로와 상대 경로를 모두 허용한다. 메시지 저장소(쿠키/세션)는 확인하지 않고, 화면 문구만 본다.

### F-BLOG-006 태그 화면의 머리 부분(현재 동작 기록) (REG 후보)
- 관측(`/blog/tags/yeast/`): 제목 `<h1>`과 소개가 비어 있다. 태그 목록과 빵 부스러기가 없다. 메뉴 active가 없다. 탭 제목은 `Wagtail demo bakery`다.
- 근거: `blog/models.py:193-198`(`render()`에 page를 넘기지 않음)
- 비고: [의심 Q-02] 지금 동작을 보존할지 고칠지 사람이 정할 때까지 **테스트로 만들지 않는다.**

### F-BLOG-007 블로그 글 화면에 제목, 부제, 소개, 작성자(아바타와 이름), 날짜, 본문, 태그 버튼이 보인다 (FUNC · INT)
- 기대(`/blog/joy-baking-soda/`): `<h1>The Joy of (Baking) Soda</h1>`, 부제 「The ingredients of traditional soda bread are flour, bread soda, salt, and buttermilk.」, 작성자 2명(아바타 img alt = 이름), `Feb. 8, 2019`, 이미지 캡션 「Fresh baked - Creative Commons」, 「Tagged with:」 다음 grain/soda/yeast 링크(`/blog/tags/grain` …)
- 커버리지: 정 · 누(태그 0개 → 「Tagged with」 없음 / 부제 없음 → 부제 줄 없음 / 대표 이미지 없음 → 히어로 대신 일반 틀)
- 근거: `templates/blog/blog_page.html:6-43` · `base/include/header-hero.html:3-29`

---

## 4. BREAD — 빵

### F-BREAD-001 ★ 빵 목록에 빵마다 이름, 원산지, 종류가 최초 발행 최신순으로 보인다 (FUNC)
- 행동: `GET /breads/`
- 기대(11개, 순서대로, 「이름(Origin / Type)」):

  | 이름 | Origin | Type |
  |---|---|---|
  | Bolani | Afghanistan | Flatbread |
  | Black bread | Scandinavia | Rye bread |
  | Bhakri | `India⏎Pakistan` | Unleavened Flatbread |
  | Bazin | Libya | Unleavened bread |
  | Bammy | Jamaica | Flatbread |
  | Baguette | France | Yeast bread |
  | Bagel | Polish/Ashkenazi Jewish | Yeast bread |
  | Arepa | South America (Northern) | Cornbread |
  | Appam | `India (Kerala)⏎Sri Lanka` | Varies widely |
  | Anpan | Japan | Sweet bun |
  | Anadama | United States (New England) | Yeast bread |

- 데이터: BreadPage(`first_published_at` 순), Country, BreadType
- 커버리지: 정 · 누(origin이나 type이 NULL이면 그 줄이 없다) · 경(원산지에 줄바꿈이 있다 → 공백을 정규화해서 비교) · 상(비공개 빵은 빠진다)
- 근거: `breads/models.py:182-184` · `templates/breads/breads_index_page.html:16-37`

### F-BREAD-002 빵이 12개를 넘으면 12개씩 페이지가 나뉜다 (FUNC)
- 기대: 지금은 11개라 1페이지다. `?page=2`와 `?page=abc` → 200. 정수가 아니면 1페이지, 범위 밖이면 마지막 페이지를 보여 준다.
- 커버리지: 경(12개 → 1페이지 / **13개 → 2페이지**) · 비(`page=abc`, `0`, `-1`, 아주 큰 수). 테스트 데이터를 13개 만들어야 확인할 수 있다.
- 근거: `breads/models.py:195-204` · `includes/pagination.html:5-31`
- 비고: [의심 Q-06] 페이지 링크가 `?page=&amp;page=2` 형태로 만들어진다. 1페이지여도 페이지 영역이 보인다.

### F-BREAD-003 ★ 빵 상세에 이름, 이미지, 소개, Origin, Type(과 Ingredients)이 보인다 (FUNC)
- 기대(`/breads/bhakri/`): `<h1>Bhakri</h1>`, 소개 「Bhakri is a round flat unleavened bread …」, `Origin` 「India Pakistan」, `Type` 「Unleavened Flatbread」
- 커버리지:
  - 정
  - 누: origin이나 type이 NULL이면 그 블록이 없다.
  - 상: **재료**는 실데이터의 빵 11개가 모두 0개라 「Ingredients」가 어디에도 나오지 않는다. 테스트 데이터로 재료 2개를 넣고 이름이 나열되는지 확인한다(미관측).
- 근거: `templates/breads/bread_page.html:10-58`
- 비고: HTML에는 같은 이미지가 두 번 들어 있지만(`hidden-md-up`/`hidden-md-down`), **화면에는 한 장만 보인다**(Playwright로 400, 768, 1280px에서 확인). 그래서 의심에서 뺐다. [판] 이 클래스들은 Bootstrap을 교체하면 바뀔 수 있다. 「보이는 대표 이미지가 1장」을 UI로 확인한다.

---

## 5. LOCATION — 매장

### F-LOCATION-001 매장 목록이 이름순이고, 주소와 「Map」 외부 링크가 보인다 (FUNC)
- 기대(6개): Akranes, Hof, Höfn, Reykjavik, Selfoss, Vik. Map 링크 `https://google.com/maps/?q=<lat_long>`(target=_blank)
- 근거: `locations/models.py:114-119` · `templates/locations/locations_index_page.html:16-30`
- 비고: [판] Höfn의 위치는 DB 정렬 규칙(collation)에 따라 달라질 수 있다(Q-12). lat_long의 공백은 그대로 나온다(`q=64.144018, -21.950953`).

### F-LOCATION-002 ★ 매장 상세에 요일별 영업시간이 보인다 (FUNC)
- 기대(`/locations/reykjavik/`, sort_order 순): `MON: 9 a.m. - 6 p.m.`, `TUES: 9 a.m. - 8 p.m.`, `WED: 6 a.m. - 6 p.m.`, `THUR: 9 a.m. - 10 p.m.`, `FRI: 9 a.m. - 6 p.m.`, `SAT: 9 a.m. - 1 p.m.`, `SUN: Closed`
- 요일은 코드값(MON, TUES, THUR …)으로 나온다. 시간은 Django `P` 형식이다(12:00 → 「noon」은 「추측」).
- 데이터: LocationOperatingHours(매장 6개 × 7일 = 42행)
- 커버리지:
  - 정
  - 상: closed=True → 「Closed」
  - 경: closed=False인데 시간이 비었으면 「 - 」만 나온다.
  - 경: 12:00 → noon, 00:00 → midnight
  - 누: 영업시간 행이 0개면 「Opening hours」 블록이 없다.
- 근거: `templates/locations/location_page.html:41-61` · `locations/models.py:53-67` · `locations/choices.py:1-9`
- 비고: [판] `<time datetime="… UTC">` 속성은 확인하지 않는다. 보이는 글자만 확인한다.

### F-LOCATION-003 ★ 매장 상세에 지금 영업 상태 문구가 보인다 (FUNC · REG 후보)
- 기대: 지금이 영업 시간이면 「This location is currently open」, 아니면 「Sorry, this location is currently closed」
- 로직: `datetime.now()`(naive, 서버 로컬 시각)의 요일 코드(`%a`.upper())와 같은 요일 행 중 `opening ≤ now ≤ closing`(양 끝 포함)인 행이 있으면 open이다.
- 시간 제어: 테스트에서 `bakerydemo.locations.models.datetime`을 고정한다(shell에서 mock으로 검증함). 방법은 4장 기준에서 정한다. freezegun은 설치가 필요하므로 묻는다.
- 커버리지(mock 실측, Reykjavik):
  - 정: Mon 09:00:00 → open / Wed 06:00:00 → open
  - 경: Mon 08:59:59 → closed / Mon 18:00:00 → open(닫는 시각 포함) / Mon 18:00:01 → closed
  - 상: Sun 10:00(closed 요일) → closed / Vik Sun 10:00 → open / Vik Fri 10:00(closed) → closed
  - **[의심 Q-01]**: Tue 10:00 → closed, Thu 10:00 → closed. DB 코드는 `TUES`/`THUR`인데 `%a`는 `TUE`/`THU`라서 맞지 않는다.
- 근거: `locations/models.py:185-197` · `location_page.html:21-27` · `locations/choices.py:4,6`

### F-LOCATION-004 매장 상세에 주소(줄바꿈 유지), 소개, 본문이 보인다 (FUNC)
- 기대: `Address` 「Laugavegur 36, ⏎101 Reykjavík, ⏎Iceland」
- 근거: `location_page.html:37-39, 68-71, 81-83`

### F-LOCATION-005 매장 상세에 lat/long 위치의 Google 지도가 나온다 (UI · 범위 결정 필요)
- HTML: `<div id="map">`, `initMap()`에 `lat`, `lng`, marker title, Google Maps JS(공개 데모 키)
- 비고: 외부 API에 의존한다. **판 비교에서 뺄지는 D-06에서 정한다.** 제외하면 HTML에 지도 영역과 좌표가 있는지만 확인한다. 「추측」 lat_long에 쉼표가 없으면 500 오류가 난다.
- 근거: `location_page.html:74-109`

---

## 6. SEARCH — 검색

> 레거시 서버에 `?q=` 검색을 보내지 않았다(DB에 쓰기 때문이다). 결과는 같은 ORM 검색을 shell에서 읽기 전용으로 얻었다. 백엔드는 SQLiteSearchBackend다.

### F-SEARCH-001 ★ 검색하면 맞는 블로그 글, 빵, 매장이 라벨과 링크로 나온다 (FUNC · INT)
- 기대: `<h1>Search results</h1>`, 「You searched for "q"」. 항목은 `Blog post: <a>제목</a>`, `Bread <a>`(**콜론 없음**), `Location: <a>`
- 대표 실측(ORM):

  | q | 결과(일부·개수) |
  |---|---|
  | yeast | Tracking Wild Yeast (1) |
  | Reykjavik · Laugavegur | Reykjavik 매장 (1) |
  | Iceland | 매장 6개 + Icelandic 글 (7) |
  | Hofn · Höfn | Höfn (1, 악센트 무시) |
  | zzzz | 「No results found」 |

- 커버리지:
  - 정: 세 타입 각각 1개 이상
  - 상: 비공개 페이지는 빠진다.
  - 상: About, Gallery, Contact, People은 나오지 않는다.
  - 누: 원산지, 종류, 작성자 이름은 검색되지 않는다(색인 필드가 아님).
- 근거: `search/views.py:13-59` · `templates/search/search_results.html:14-37`
- 비고: [판] 결과 순서는 관련도가 아니라 트리 순서다. 매칭 규칙(부분어, 어간 처리, `AND`/`-` 해석)은 백엔드마다 다르다. **「고유어 → 그 페이지가 결과에 포함된다」만 확인**하고, 결과 전체 집합이나 순서는 확인하지 않는다. [의심 Q-05] content type이 섞이는 오탐이 있다("Rye" → Bagel, "Akranes" → Bazin).

### F-SEARCH-002 검색어 없이 검색하면 안내 문구가 나온다 (FUNC)
- 기대: `/search/`와 `/search/?q=` → 200, 「You didn't search for anything!」. DB에 쓰지 않는다.
- 근거: `views.py:16, 43-44` · `search_results.html:35-36`
- 커버리지: 누 · 경

### F-SEARCH-003 검색어에 HTML을 넣어도 화면에서 실행되지 않는다 (FUNC · SEC)
- 기대: `q=<script>alert(1)</script>`이면 결과가 없을 때 「No results found」만 나오고 검색어는 출력되지 않는다. 결과가 있으면 검색어가 이스케이프되어(`&lt;script&gt;`) 나온다.
- 커버리지: 비
- 비고: [판] 이스케이프 엔티티의 형식은 확인하지 않는다. 「`<script>` 원문이 없다」만 확인한다. [의심 Q-03] 공백만 있는 검색어와 `"`를 넣으면 **500 오류**가 난다(관측). 기대값으로 굳히지 않는다.

### F-SEARCH-004 검색 결과는 10개씩 나뉘고, 잘못된 page 값은 200으로 처리된다 (FUNC)
- 기대: `page=abc` → 1페이지, `0`/`-1`/아주 큰 수 → 마지막 페이지, 모두 200
- 근거: `views.py:47-54`
- 비고: [의심 Q-07] 결과 화면에 페이지 링크가 없다. 11번째 결과는 `?page=2`를 직접 입력해야 보인다. 경계 확인(10개 → 1페이지 / 11개 → 2페이지)에는 테스트 데이터가 필요하다.

---

## 7. CONTACT — 문의

> 레거시 서버에 POST하지 않았다. 제출 동작은 코드(`wagtail/contrib/forms/models.py:295-311, 339-347` @2.16)로 분석했다. 테스트는 테스트 DB에서만 POST한다.

### F-CONTACT-001 ★ 문의 화면에 안내 문단과 필수 필드 5개의 폼이 보인다 (FUNC)
- 기대(`GET /contact-us/` → 200): `<h1>Contact Us</h1>`, 안내 「We'd love to hear from you! …」. 폼 `method="POST"`, CSRF hidden이 있다. 필드(라벨 / name / 형태):
  - Subject / `subject` / 한 줄
  - Your Name / `your_name` / 한 줄
  - Your Email / `your_email` / email, 기본값 `you@example.com`
  - Purpose / `purpose` / 선택(Comment, Question, Feedback, 빈 선택지 없음)
  - Body / `body` / 여러 줄(help 「What's on your mind?」)
  - 전부 필수(`*`)
- 데이터: FormPage(to `us@example.com`, subject 「Contact message from Wagtail Demo site」), FormField 5행
- 근거: `templates/base/form_page.html:27-51` · `base/models.py:330-367`
- 비고: [판] `required`/`maxlength` 같은 HTML 속성과 aria 속성은 Django 판마다 다르다. **라벨과 name, 선택지만** 확인한다.

### F-CONTACT-002 ★ 문의를 보내면 감사 화면이 뜨고, 문의가 저장되고, 메일이 나간다 (FUNC · INT)
- 행동: 5개 필드를 유효한 값으로 채워 POST
- 기대: 감사 문구 「Thanks!」, 「We've received your message and will get back to you shortly.」. FormSubmission 행이 +1, 메일 1통(받는 사람 `us@example.com`)
- 커버리지: 정 · 경(subject 255자 → 성공)
- 비고: [판] 지금은 리다이렉트 없이 200으로 직접 렌더한다. 판이 바뀌면 리다이렉트로 바뀔 수 있다(「추측」). **최종 화면의 감사 문구, 행 수, 메일 수만** 확인한다. 메일 본문 형식은 확인하지 않는다.

### F-CONTACT-003 잘못된 문의는 저장되지 않고 폼이 다시 나온다 (FUNC)
- 기대: 다음 경우 모두 FormSubmission +0, 감사 문구 없음, 폼 다시 표시
  - 필수 필드 누락
  - `your_email=not-an-email`
  - purpose가 목록 밖 값
  - subject 256자
- 커버리지: 누 · 비 · 경(255 / 256)
- 비고: [의심 Q-09] subject 말고는 **오류 문구가 화면에 표시되지 않는다**(`form_page.html:29-48`). 오류 문구(Django 번역문)는 확인하지 않는다.

### F-CONTACT-004 CSRF 토큰 없이 보낸 문의는 거절된다 (FUNC · SEC)
- 기대: `Client(enforce_csrf_checks=True)`로 토큰 없이 POST하면 403이고 FormSubmission +0이다.
- 근거: `settings/base.py:82`(CsrfViewMiddleware). 「추측」(Django 표준 동작, 관측하지 않음)

---

## 8. PAGE — 일반 · 갤러리 · 공통 블록 · 오류 화면

### F-PAGE-001 갤러리 화면에 「Bakeries」 컬렉션 이미지 11장이 제목 캡션과 함께 보인다 (FUNC · INT)
- 기대: `<h1>Gallery</h1>`, 「Some of our best-baked images, from around the world.」. 캡션 11개: Breads 1~6, Yeast, Bedouins, Ølandshvedebrød, Soda Bread, Sandwich Bread
- 커버리지: 정 · 누(컬렉션이 비면 0장) · 상(다른 컬렉션 이미지는 나오지 않는다)
- 근거: `base/models.py:286-327` · `base/templatetags/gallery_tags.py:10-17`
- 비고: [의심 Q-12] 정렬이 정해지지 않았다. **집합으로 비교**한다.

### F-PAGE-002 About 화면에 이미지, 제목, 본문이 보인다 (FUNC)
- 기대: img alt 「Sprint Crew」, `<h1>About</h1>`, 「Welcome to the Wagtail Demo Site!」
- 근거: `templates/base/standard_page.html:4-14`

### F-PAGE-003 본문 블록(문단, 제목 h2~h4, 이미지와 캡션, 인용문)이 그려진다 (FUNC · INT)
- 사용 현황: paragraph 24, image 9, heading 3(h3), block_quote 1(`/blog/sliced-bread/`). embed는 0개라 외부 네트워크에 의존하지 않는다.
- 기대: 블록마다 대표 문장과 캡션 글자가 보인다. 인용문의 출처도 보인다.
- 근거: `base/blocks.py:8-67` · `templates/blocks/*.html`
- 비고: [판] StreamField는 5.0에서 `use_json_field` 마이그레이션이 필요하다. 블록의 HTML 구조는 확인하지 않는다. [의심 Q-11] 캡션이 비어도 ` - `가 나온다.

### F-PAGE-004 없는 주소는 「Page not found」 화면과 404 상태를 낸다 (FUNC)
- 기대(DEBUG=False, 테스트 기본): `/nope/` → 404, 「Page not found」, 「Sorry, this page could not be found.」
- 관측: 레거시 서버는 DEBUG=True라 Django 디버그 404가 나온다. `/test404/`(DEBUG 전용)에서 `404.html` 내용을 확인했다.
- 비고: `test404/`와 `test500/` 라우트는 DEBUG 전용이라 테스트 대상에서 뺀다. 500 화면(「Internal server error」)은 「추측」이다.

### F-PAGE-005 `/sitemap.xml`에 공개 페이지 30개의 주소가 나온다 (FUNC · INT)
- 기대: 200, `application/xml`, `<loc>` 30개(live 페이지 전체, 루트 제외)
- 비고: [판] `<lastmod>` 같은 부가 태그는 확인하지 않고 **`<loc>`의 경로 집합**만 확인한다. 호스트 `127.0.0.1:8000`은 D-04에서 정한다.

### F-PAGE-006 업로드 이미지와 원본 파일이 `/media/` 경로로 열린다 (FUNC)
- 기대: `/media/original_images/roberta_johnson.jpeg`, 화면의 img src → 200 image/*
- 비고: DEBUG에서만 서빙한다(`urls.py:32-33`). [판] rendition 파일 이름의 해시는 확인하지 않는다. 「img src가 `/media/` 아래에 있고 열린다」만 확인한다.

---

## 9. API — `/api/v2/` (`bakerydemo/api.py:8-16`, 모델에 `api_fields` 없음 → Page 기본 필드만)

### F-API-001 ★ `/api/v2/pages/` 목록의 항목 이름과 값이 그대로다 (FUNC)
- 기대:
  - `meta.total_count = 30`, 기본 limit 20, 기본 순서는 트리(path) 순서
  - 항목 키: `id`, `title`, `meta{type, detail_url, html_url, slug, first_published_at, locale}`
  - 예: `{"id":60,"meta":{"type":"base.HomePage","detail_url":"http://127.0.0.1:8000/api/v2/pages/60/","html_url":"http://127.0.0.1:8000/","slug":"home","first_published_at":"2019-02-10T16:24:31.388000Z","locale":"en"},"title":"Welcome to the Wagtail Bakery!"}`
- 수집: limit 상한이 20이므로 `offset=0`과 `offset=20`으로 두 번 나눠 받는다. 비교는 id로 정렬한 뒤 한다.
- 비고: [판] 「판이 오르면 meta 키가 **늘어나는 것**」을 허용할지, URL을 경로로 비교할지 원문으로 비교할지는 D-04, D-05에서 정한다.

### F-API-002 ★ `/api/v2/pages/{id}/` 상세의 항목 이름과 값이 그대로다 (FUNC)
- 기대(62): 최상위 `id`, `meta`, `title`. meta는 `type`, `detail_url`, `html_url`, `slug`, `show_in_menus`(false), `seo_title`(""), `search_description`(""), `first_published_at`, `alias_of`(null), `parent{id 61, meta{type, detail_url, html_url}, title "Blog"}`, `locale`. 홈(60)의 parent는 null이다.

### F-API-003 API 조회 파라미터가 같은 결과를 낸다 (FUNC)
- 기대(대표):
  - `?type=blog.BlogPage` → 6
  - `?child_of=61` → 6
  - `?descendant_of=3` → 11
  - `?slug=bagel` → 1
  - `?show_in_menus=true` → 6
  - `?search=yeast&type=blog.BlogPage` → 1(62)
  - `?fields=*` → 목록에도 show_in_menus, seo_title, search_description, alias_of가 추가된다
  - `?fields=_,title` → title만
  - `?order=title` → About이 먼저
  - `?locale=en` → 30
  - `/pages/find/?html_path=/blog/wild-yeast/` → 302 → 62
- 커버리지: 정 · 경(`limit=0` → 0개, `offset=99999` → 빈 목록, total 30)

### F-API-004 잘못된 API 요청은 400/404와 JSON `message`로 거절된다 (FUNC · SEC)
- 기대:
  - `limit=21` → 400 「limit cannot be higher than 20」
  - `limit=-1`/`abc` → 400
  - `offset=-1`/`abc` → 400
  - `type=foo.Bar` → 400
  - `fields=nope` → 400
  - `unknown=1` → 400
  - `order=nope` → 400
  - `/pages/99999/` → 404 `{"message":"No Page matches the given query."}`
  - `/pages/1/`(루트) → 404
  - `?locale=de` → 404
- 커버리지: 비 · 경(limit 20 / 21)
- 비고: [판] 메시지 원문은 판마다 다를 수 있다. **상태 코드와 `message` 키가 있는지**만 확인한다(원문 고정 여부는 D-05). [의심 Q-13] `/pages/abc/`는 JSON이 아니라 HTML 404를 낸다.

### F-API-005 `/api/v2/images/`의 항목 이름과 값이 그대로다 (FUNC)
- 기대: total 37, 기본 id 오름차순. 항목은 `{id, title, meta{type:"wagtailimages.Image", detail_url, tags, download_url:"/media/original_images/…"}}`이다. 상세에는 width와 height가 더 있다(예: 8 → 300×282). `?search=bread` → 4건.

### F-API-006 `/api/v2/documents/`는 빈 목록이다 (FUNC)
- 기대: `{"meta":{"total_count":0},"items":[]}`

### F-API-007 API는 문의 폼의 메일 설정을 노출하지 않는다 (FUNC · SEC)
- 기대: `/api/v2/pages/69/`와 `?fields=*`에 `to_address`, `from_address`, `subject`가 없다.

---

## 10. SEC — 공개 상태 · 접근 · 보안 응답 (DOMAIN 추가 제안)

### F-SEC-001 공개되지 않은(unpublished) 페이지는 어디에도 나오지 않는다 (INT)
- 사전 조건: 테스트 데이터로 만든 비공개 페이지(현재 DB에는 0개라 관측하지 못함)
- 기대: 그 주소는 404다. 메뉴, 홈 섹션, 목록, 검색, `/api/v2/pages/`, sitemap에 없다.
- 커버리지: 상(공개 → 비공개 전환)

### F-SEC-002 비공개 설정(비밀번호/로그인 제한)된 페이지는 공개로 접근할 수 없다 (FUNC)
- 사전 조건: PageViewRestriction(현재 0건)
- 기대: 비로그인 접근 → 로그인 또는 비밀번호 화면(내용 비노출). 「추측」(관측하지 못함)

### F-SEC-003 저장만 하고 게시하지 않은 수정(draft)은 공개 화면에 나오지 않는다 (FUNC)
- 기대: draft의 제목과 본문은 공개 화면과 API에 나오지 않는다. 공개판만 나온다.
- 비고: 현재 DB의 62와 74는 `has_unpublished_changes=True`인데 리비전이 0개이고 draft가 같다. 그래서 테스트 데이터로 만들어야 한다.

### F-SEC-004 관리 화면 주소에 비로그인으로 가면 로그인 화면으로 옮겨진다 (FUNC)
- 기대: `/admin/` → 302, Location에 `login` 포함. `/django-admin/` → 302, `login` 포함
- 비고: 관리 화면 자체는 범위 밖이다. 이 리다이렉트만 지킨다.

### F-SEC-005 응답에 기본 보안 헤더가 붙는다 (FUNC)
- 기대: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`
- 비고: [판] `Referrer-Policy`, `COOP` 기본값과 `Server` 헤더는 판마다 다르다. 존재와 값을 고정할 대상은 위 두 개만이다(D-05).

---

## 11. DATA — 데이터 보존

### F-DATA-001 ★ DB의 페이지와 이미지 수가 그대로다 (FUNC)
- 기대: 페이지 **31**(루트 포함, 전부 live), 이미지 **37**, 문서 0
- 타입별 페이지 수:

  | 타입 | 수 |
  |---|---|
  | Root | 1 |
  | HomePage | 1 |
  | BreadsIndex / BreadPage | 1 / 11 |
  | LocationsIndex / LocationPage | 1 / 6 |
  | BlogIndex / BlogPage | 1 / 6 |
  | Gallery / Form / Standard | 각 1 |

### F-DATA-002 ★ 페이지 트리(id, 타입, slug, url_path, 제목, live, show_in_menus) 31행이 그대로다 (FUNC)
- 기대: 레거시에서 뽑은 31행 목록. 수집 방법은 12절에 있다.

### F-DATA-003 ★ 스니펫과 관계의 수와 값이 그대로다 (FUNC)
- 기대:
  - People 4(Roberta Johnson, Olivia Ava, Lightnin' Hopkins, Muddy Waters)
  - FooterText 1, Country 25, BreadType 18, BreadIngredient 5
  - Tag 13, BlogPageTag 12, BlogPeopleRelationship 8
  - LocationOperatingHours 42
  - FormField 5, Collection 4(Root 6, Bakeries 11, BreadPage Images 13, Other 7), Locale 1(en), Site 1

### F-DATA-004 ★ 이미지 37행(id, 제목, 원본 파일 이름, 폭, 높이, 컬렉션)이 그대로다 (FUNC)

### F-DATA-005 판을 올린 뒤에도 검색 색인이 다시 만들어져 검색이 된다 (INT)
- 기대: 판을 올리고 색인을 다시 만든 뒤(`update_index`, 「추측」) F-SEARCH-001의 대표 검색어가 같은 페이지를 찾는다.
- 비고: [판] 검색 관련 모델(`Query`)은 Wagtail 5.0에서 `contrib.search_promotions`로 옮겨졌다.

- **기대값으로 쓰지 않는 값(변동값)**: Rendition 수, 검색 Query와 일별 hits, FormSubmission 수(원본 DB의 1건은 fixture 값), IndexEntry 수, 세션

---

## 12. 데이터 구축 흐름 (테스트 기준 설계 4장의 입력)

### 12.1 두 가지 데이터 방식 (추천: 혼합 — D-03)
| 방식 | 쓰는 기능 | 흐름 |
|---|---|---|
| **A. Factory**(테스트 DB) | FUNC · INT · UI · SEC (화면 동작) | 초기 상태(마이그레이션이 만든 Root, Locale, Collection, Site) → 사전 데이터(이미지 → 스니펫 → Home → 1단 페이지 → 2단 페이지 → Home 섹션 연결) → 입력(GET 경로, POST 값, 시각 고정) → 기대 결과(레거시 실측값) |
| **C. DB 사본 스냅샷** | DATA · API(값 그대로) | `bakerydemodb` 사본 → 레거시(`.venv`)에서 수집 → 목표 판에서 사본을 migrate하고 같은 방법으로 수집 → 두 결과를 비교 |

- Factory의 값은 레거시 실측값(이 문서의 기대값)을 그대로 옮긴다. 기대값의 출처는 레거시다.
- 규모는 축소판으로 한다. 빵은 3개(페이지 나눔 확인 시에만 13개), 블로그 6개 전부, 매장 2~3개다.
- `bakerydemo/base/fixtures/bakerydemo.json`(252개 객체)은 쓰지 않는 쪽을 추천한다.
  - 8.1에서 로드가 실패할 가능성이 있다(`wagtailsearch.query`, `grouppagepermission`, 「추측」).
  - `load_initial_data`는 Site/Page를 지우고 MEDIA에 파일을 복사한다.

### 12.2 의존 관계
```
Root(마이그레이션) ─┬─ Locale(en) · Collection(Root)
                   └─ Site ──→ HomePage ─┬─ BreadsIndex ── BreadPage ── Country · BreadType · BreadIngredient
                                         ├─ LocationsIndex ── LocationPage ── OperatingHours(7)
                                         ├─ BlogIndex ── BlogPage ── People(+Image) · Tag
                                         ├─ GalleryPage ── Collection(Bakeries) ── Image
                                         ├─ FormPage ── FormField(5)
                                         └─ StandardPage(About)
Home.featured_section_1/2/3 · hero_cta_link · promo_image → 위 페이지와 이미지를 가리킨다(마지막에 연결)
FooterText(독립)
```

### 12.3 공통 도우미 후보 (재사용)
- 데이터
  - `make_site_tree()`: 위 트리 전체
  - 도메인별 `make_bread(...)`, `make_location(hours=...)`, `make_blog_post(tags, authors, date)`
  - 상태 변형: `unpublish(page)`, `hide_from_menu(page)`, `restrict(page)`, `save_draft(page, title)`
- 환경
  - 임시 MEDIA_ROOT
  - 시각 고정(`is_open`용)
  - 메일 outbox
  - CSRF 강제 클라이언트
- 검증
  - HTML에서 (링크 글자, href) 목록 추출
  - 공백 정규화
  - API JSON의 URL을 경로로 정규화
  - 「원문 `<script>`가 없음」 확인
- 판 중립: 앱 모델과 Wagtail import는 공통 도우미 한 곳에 가둔다(3.0에서 `wagtail.core` → `wagtail`로 바뀜).

---

## 13. 연계(INT) 요약 — 하나를 바꾸면 여러 화면이 바뀐다
| 데이터 변경 | 영향받는 기능 |
|---|---|
| 페이지 비공개 전환 | F-NAV-001 · F-HOME-003 · F-BLOG-001/003/004 · F-BREAD-001 · F-SEARCH-001 · F-API-001 · F-PAGE-005 · F-SEC-001 |
| `show_in_menus` 변경 | F-NAV-001 · F-API-003 |
| People 이름 변경 | F-BLOG-002 · F-BLOG-007 |
| 태그 추가/삭제 | F-BLOG-003 · F-BLOG-004 · F-BLOG-007 |
| FooterText 변경 | F-NAV-006(모든 화면) |
| 영업시간 변경 | F-LOCATION-002 · F-LOCATION-003 |
| 이미지 컬렉션 변경 | F-PAGE-001 · F-API-005 |
| 문의 제출 | F-CONTACT-002 · F-DATA(FormSubmission은 변동값) |

---

## 14. 의심 목록 — 기대값으로 굳히기 전에 사람이 판단
| ID | 내용 | 근거 | 관련 기능 |
|---|---|---|---|
| Q-01 | **화·목요일에는 영업 상태가 늘 closed**(`TUES`/`THUR` ≠ `TUE`/`THU`). 서버 로컬 시각(KST)을 쓰면서 화면에는 「UTC」라고 표기 | `locations/models.py:185-197` · `choices.py:4,6` | F-LOCATION-003 |
| Q-02 | 태그 화면의 제목, 소개, 태그 목록, 빵 부스러기, 탭 제목, active가 비어 있음. 글 순서가 날짜순이 아님 | `blog/models.py:193-210` | F-BLOG-004/006 |
| Q-03 | 공백만 있는 검색어, `"`, NUL을 넣으면 **500 오류**(DEBUG 화면에 SQL 노출) | `search/views.py:26-27` | F-SEARCH-003 |
| Q-04 | 404와 검색 화면의 `{% block title %}`이 적용되지 않음 | `includes/head.html` | F-NAV-007 |
| Q-05 | 검색 오탐(이미지 id와 페이지 id 충돌: "Rye" → Bagel) | DB 검색 백엔드 | F-SEARCH-001 |
| Q-06 | 빵 페이지 링크 `?page=&amp;page=N`. 1페이지여도 페이지 영역이 보임 | `includes/pagination.html` | F-BREAD-002 |
| Q-07 | 검색 결과에 페이지 링크가 없음 | `search_results.html` | F-SEARCH-004 |
| Q-08 | 헤더 돋보기 아이콘이 `href="#"`라서(브라우저로 확인) 클릭해도 검색이 제출되지 않음(「추측」: 클릭 결과는 확인하지 않음) | `header.html:15-20` | F-NAV-004 |
| Q-09 | 문의 폼에서 subject 말고는 오류 문구가 화면에 표시되지 않음 | `form_page.html:29-48` | F-CONTACT-003 |
| Q-10 | 홈 섹션1의 help_text는 「three」인데 실제로는 4개를 보여 줌 | `base/models.py:214` · `home_page.html:43` | F-HOME-003 |
| Q-11 | 이미지 캡션이 비어도 ` - `가 출력됨. (빵 상세 이미지 중복은 화면 확인 결과 한 장만 보여 해소) | `image_block.html:5` | F-PAGE-003 |
| Q-12 | 정렬이 정해지지 않은 쿼리: 갤러리, FooterText.first(), 같은 날짜의 블로그 글. Höfn의 정렬 위치 | 여러 곳 | F-PAGE-001 · F-NAV-006 · F-BLOG-001 · F-LOCATION-001 |
| Q-13 | `/api/v2/pages/abc/`는 JSON이 아니라 HTML 404를 냄. API와 sitemap의 URL이 Site 포트 8000을 가리킴 | — | F-API-004 · F-API-001 · F-PAGE-005 |

**보안 참고(기능이 아닌 기존 약점, 이번 범위에서 고치지 않음)**
- `|safe` 출력 3곳(`search_results.html:29`, `home_page.html:34`, `form_page.html:45`)은 편집자 권한이 있으면 저장형 XSS가 가능한 경로다.
- `debug_toolbar`는 DEBUG와 무관하게 URL과 미들웨어에 등록돼 있다(`urls.py:5,24` · `base.py:78`).
- SECRET_KEY와 지도 키가 하드코딩돼 있고(`base.py:23,176`), production의 ALLOWED_HOSTS 기본값이 `*`이다.
- HSTS와 CSP가 없다.
- 비어 있지 않은 검색 GET이 DB에 쓴다.

---

## 15. 확인하지 못한 것
- 브라우저 동작: ☰ 메뉴(F-NAV-003)와 빵 이미지(Q-11)는 Playwright MCP로 확인했다. 돋보기 클릭 결과와 지도 로드는 확인하지 않았다.
- 실제 POST 응답: 문의 감사 화면과 오류 화면, CSRF 403. 테스트 DB에서 처음 확인한다.
- 레거시 서버에 `?q=` 검색 HTML을 요청하지 않았다(ORM과 템플릿으로 추론).
- DEBUG=False에서의 404/500 화면, 비공개 페이지, private, draft 동작. 테스트 데이터로 처음 확인한다.
- 날짜와 시간 표시 문자열 일부(「noon」, 「midnight」), 「open」 문구의 실제 화면(지금 시각에는 모두 closed)
- 목표 판(8.1)에서의 동작은 모두 「추측」이다(`.venv-new` 없음).

## 16. 최종 검토 (가이드 3장 10번)
- **ID 규칙**: `F-{DOMAIN}-{NNN}` 형식이고, 60개 모두 중복 없이 001부터 연속이다(grep으로 확인했다). DOMAIN `SEC`는 이번에 새로 제안했다(D-01).
- **누락**: `request.md`의 8개 항목이 모두 ★ 기능에 대응한다.
  - 메뉴 → NAV-001/003
  - 블로그 → BLOG-001/004
  - 빵 → BREAD-001/003
  - 매장 → LOCATION-002/003
  - 검색 → SEARCH-001
  - 문의 → CONTACT-001/002
  - API → API-001/002
  - 데이터 → DATA-001~004
- **중복**: 이스케이프는 SEARCH-003, 접근 거절은 CONTACT-004와 API-004로 관점이 다르게 나뉘어 있다. 겹치지 않는다.
- **데이터 구축 가능성**: 모든 FUNC/INT는 Factory로 만들 수 있다. 시각 고정(LOCATION-003)과 13개 데이터(BREAD-002)는 도우미가 필요하다. DATA와 API 값 비교는 DB 사본 방식이 필요하다(D-03).
- **커버리지가 약한 곳**: UI 중 ☰ 메뉴는 확인했다. 지도는 D-06에 따라 HTML만 확인한다. SEARCH의 결과 「집합」은 백엔드 의존이라 포함 관계로만 확인한다.

## 17. 결정 (D-xx) — 2026-12-15 사람이 추천안대로 결정
| ID | 질문 | 결정 |
|---|---|---|
| D-01 | DOMAIN에 `SEC`(공개 상태, 접근, 보안 응답)를 추가할까? | 추가 |
| D-02 | 의심 Q-01~03(영업 상태 버그, 태그 화면, 검색 500)을 어떻게 다룰까? | 기대값에 넣지 않고 「의심」으로 남긴다. 판을 올리면서 저절로 바뀌어도 실패로 보지 않는다. 고칠지는 이관 뒤 별도 과제로 정한다 |
| D-03 | 테스트 데이터 방식 | 혼합: 화면은 Factory, DATA와 API 값은 DB 사본 스냅샷 |
| D-04 | API와 sitemap의 절대 URL(`:8000`)을 어떻게 비교할까? | DB 사본 스냅샷에서는 원문 그대로 비교한다(Site 행이 같으면 같아야 한다). Factory 테스트에서는 경로만 비교한다 |
| D-05 | 판이 올라가면서 API meta 키가 **늘어나는 것**, 오류 메시지 원문, 보안 헤더 값을 어떻게 볼까? | 레거시 키는 모두 있고 값이 같아야 한다. 새 키는 허용하고 보고한다. 오류 메시지는 상태 코드와 `message` 키만 확인한다 |
| D-06 | DEBUG 전용 기능(favicon 리다이렉트, `/media/` 서빙)과 Google 지도(외부 API)를 테스트에 넣을까? | favicon과 media는 개발 서버 기준 기능이라 제외한다. 지도는 「HTML에 지도 영역과 좌표가 있다」만 확인한다 |
