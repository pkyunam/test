# 테스트 구축 기준 — Fixture · Factory · Parameterized (가이드 4장)

> 상태: **확정 v1 (2026-12-15)**. U-01~03은 추천안대로 결정했다(12절).
> 입력: `CLAUDE.md` 2절 「테스트 설계 표준」, 5절 「컨벤션」 · `notes/FEATURE_CHECKLIST.md`(기능 60개, 데이터 구축 흐름 12절, 결정 D-01~06)
> 근거: 레거시 `.venv`에서 아래 핵심 기준을 시험 테스트(spike, scratchpad에만 둠, 저장소 미변경)로 검증했다 → `Ran 4 tests in 0.279s OK`
> 검증한 것: Factory 트리 생성, 임시 MEDIA_ROOT 이미지, 시각 고정으로 open 판정, 테스트 DB 검색 색인, DEBUG=False 404.

## 0. 결론

- **도구는 셋으로 나눈다.**
  1. 화면과 데이터 동작(FUNC · INT · SEC): **Django 기본 테스트 러너(unittest) + `Client` + `subTest`**. 추가 패키지는 0개다. 레거시 `.venv`(고치면 안 됨)와 `.venv-new`에서 같은 코드가 돈다.
  2. DATA · API 「값 그대로」: **DB 사본 스냅샷**(`harness/`). 레거시와 목표 판에서 같은 수집기로 뽑아 비교한다.
  3. 브라우저 동작(UI): **Playwright를 별도 가상환경에서** 돌리고, 실행 중인 서버(레거시 8040 / 목표 8041)를 밖에서 검사한다(U-01).
- **Factory는 `make_*` 함수**로 만든다(factory_boy를 쓰지 않는다. 레거시 `.venv`에 설치할 수 없기 때문이다). 기본값은 레거시 실측값이다.
- **Parameterized는 「행 = 테스트 ID 하나」**다. 행에 `tid`, 입력, 기대값을 담고, 테스트 함수 하나가 `subTest`로 돈다.

---

## 1. 기술 스택 결정과 이유

| 항목 | 결정 | 이유 |
|---|---|---|
| 러너 | `manage.py test` (Django `DiscoverRunner`, unittest) | `.venv`에 패키지를 추가할 수 없다. 레거시 4.0과 목표 6.0에 모두 있다 |
| 기반 클래스 | `django.test.TestCase` | 테스트마다 트랜잭션을 롤백하므로 독립적이다. `setUpTestData`로 클래스당 한 번만 만든다 |
| Wagtail 테스트 도우미 | **쓰지 않는다** | 2.16의 `wagtail.tests.utils`가 3.0에서 `wagtail.test.utils`로 바뀌었고 메서드도 다르다(REFERENCES 2절) |
| Parameterized | `self.subTest(tid=…)` | 표준 라이브러리다. 실패한 행이 tid로 보인다 |
| 시각 고정 | `unittest.mock.patch` (도우미 `freeze_now`) | freezegun은 설치가 필요하다. spike에서 동작을 확인했다 |
| 메일 | Django 테스트 러너의 locmem 백엔드 → `mail.outbox` | 러너가 자동으로 바꾼다 |
| 데이터 생성 | 순수 함수 `make_*` | factory_boy는 설치가 필요하다. ORM과 Wagtail `add_child`로 충분하다(spike) |
| 선별 실행 | `@tag("F-…")` + `manage.py test --tag F-…` | Django 기본 기능이고 양쪽 판에 있다(6장 매핑의 실행 단위) |
| DATA/API 스냅샷 | 표준 라이브러리 `sqlite3` + Django `Client`(사본 DB를 가리키는 설정) | 앱 모델을 import하지 않아 판에 가장 중립적이다 |
| UI | pytest + pytest-playwright (별도 `.venv-ui`, U-01) | `.venv`에 설치할 수 없다. 밖에서 서버 URL로 검사하므로 판에 중립적이다 |

---

## 2. 폴더 · 파일 구조 (`CLAUDE.md` 3절 「만들 구조」를 구체화)

```
bakerydemo/tests/                ← Django 러너가 찾는 기능 테스트 패키지
├─ __init__.py
├─ compat.py                     판별 import를 가두는 유일한 곳(Page, Site, Image 모델 등)
├─ factories.py                  make_* 데이터 생성(도메인별 절로 나눔)
├─ fixtures.py                   기반 클래스와 환경 도우미(SiteTestCase, freeze_now, temp media, csrf client)
├─ checks.py                     검증 도우미(링크 목록 추출, 공백 정규화, URL 경로화, script 원문 없음)
├─ legacy.py                     레거시 실측 기대값 상수(체크리스트에서 옮김. 한 곳에만 둔다)
└─ test_<domain>.py              nav · home · blog · bread · location · search · contact · page · api · sec
harness/
├─ __init__.py · settings_copy.py   사본 DB를 가리키는 설정(dev를 상속, DB 경로는 환경변수)
├─ snapshot.py                   DATA · API 수집기 → JSON
├─ compare.py                    레거시 JSON과 목표 JSON 비교(D-04 · D-05 규칙)
├─ expected/legacy_*.json        레거시 스냅샷(기준 태그 뒤 고치지 않음)
└─ db/                           DB 사본 둘 곳(git 무시)
ui_tests/                        Playwright UI 테스트(__init__.py 없음 → Django 러너가 줍지 않는다)
├─ conftest.py                   BASE_URL(8040/8041)과 브라우저 폭
└─ test_ui_<domain>.py
```

---

## 3. Fixture 기준 (환경 준비 · 초기화 · 정리)

1. **기반 클래스 `SiteTestCase(TestCase)`**: `setUpTestData`에서 `build_site()`로 표준 트리를 한 번 만든다. 테스트는 이 트리를 **읽기만** 하고, 상태를 바꾸는 테스트(비공개 전환 등)는 그 테스트 안에서 바꾼다. 바꾼 것은 롤백된다.
2. **초기 상태 정리**(spike에서 확인): 마이그레이션이 만든 기본 Welcome 페이지(depth 2)는 지우고, Site의 `root_page`를 새 Home으로 바꾼다. 이 일은 `build_site()`만 한다.
3. **이미지 파일**: 클래스에 `override_settings(MEDIA_ROOT=임시 폴더)`를 걸고, `tearDownClass`에서 폴더를 지운다. 원본 `bakerydemo/media/`에는 쓰지 않는다.
4. **시각**: `freeze_now(datetime)` 컨텍스트 하나로만 고정한다. 영업 상태 테스트 밖에서는 시각에 의존하지 않는다.
   - ⚠ 이 도우미는 앱 모듈의 `datetime`을 바꿔 끼운다(구현 의존). 판을 올리면서 앱이 시각을 얻는 방식이 바뀌면 도우미가 안 맞을 수 있다 → U-03.
5. **메일 · CSRF**: `mail.outbox`는 TestCase가 비워 준다. CSRF 검사가 필요한 테스트만 `Client(enforce_csrf_checks=True)`를 쓴다(`csrf_client()` 도우미).
6. **독립성 · 재현성**: 테스트 순서에 의존하지 않는다. 네트워크를 쓰지 않는다(지도 키, 외부 링크는 HTML만 본다). 원본 DB(`bakerydemodb`)를 열지 않는다(테스트 러너는 메모리 DB를 쓴다).
7. **검색**: 테스트 DB에서 페이지를 저장하면 색인이 자동으로 반영된다(spike 확인). 검색이 쓰는 `Query` 행도 테스트 DB에만 생긴다.

## 4. Factory 기준 (도메인 데이터 생성)

1. **이름과 모양**: `make_<대상>(**overrides) -> 객체`. 기본값은 `legacy.py`의 레거시 실측값이고, 인자로 받은 값만 바꾼다.
   ```python
   make_bread(parent, title="Bolani", origin="Afghanistan", bread_type="Flatbread", image=None, published_at=None)
   ```
2. **의존 데이터는 알아서 만든다**: 스니펫(Country, BreadType, People, Tag)은 이름으로 `get_or_create` 한다. 그래서 같은 이름을 두 번 만들지 않는다.
3. **표준 트리 `build_site()`**: 체크리스트 12.2의 의존 순서대로 만든다(Root → Site → Home → 1단 6개 → 2단 → Home 섹션 연결 → FooterText). 반환값은 이름으로 꺼내 쓰는 묶음이다(`site.home`, `site.blog`, `site.breads[...]`).
   - 규모(D-03 축소판): 빵 3개, 블로그 6개 전부, 매장 3개(Reykjavik, Vik, Selfoss), 갤러리 이미지 3장. 경계 데이터(빵 13개, 검색 11건)는 그 테스트 안에서 `make_*`로 더한다.
   - 순서가 기대값인 곳(빵 `first_published_at`, 블로그 `date_published`)은 **값을 명시**한다. 지금 시각에 맡기지 않는다.
4. **레거시 스키마의 함정**(spike에서 발견): `LocationOperatingHours.closed`는 NULL을 허용하지 않는다 → `make_hours()`가 항상 채운다. 이런 함정은 factories.py 안에만 둔다.
5. **상태 변형 도우미**: `unpublish(page)`, `hide_from_menu(page)`, `restrict(page)`, `save_draft(page, **changes)`. SEC · INT 테스트는 이 함수만 쓴다.
6. **판 중립**: Factory는 `compat.py`로만 Wagtail 모델을 import한다. StreamField 값은 `paragraphs("…")`처럼 도우미 한 곳에서 만든다(판마다 다른 표현을 가둔다).

## 5. Parameterized 기준

1. **행 = 테스트 ID 하나**. 같은 실행과 검증 흐름이면 행만 늘린다. 행 구조는 고정한다.
   ```python
   CASES = [  # (tid, 입력, 기대) — 정상 · 경계 · 비정상 순
       ("T-LOCATION-003-FUNC-001", dict(day="Mon", at="09:00:00"), "open"),     # 정: 여는 시각
       ("T-LOCATION-003-FUNC-002", dict(day="Mon", at="08:59:59"), "closed"),   # 경: 직전
       ("T-LOCATION-003-FUNC-003", dict(day="Mon", at="18:00:00"), "open"),     # 경: 닫는 시각 포함
       ("T-LOCATION-003-FUNC-004", dict(day="Mon", at="18:00:01"), "closed"),   # 경: 직후
       ("T-LOCATION-003-FUNC-005", dict(day="Sun", at="10:00:00"), "closed"),   # 상: 휴무 요일
   ]
   ```
2. 테스트 함수는 `for tid, given, expected in CASES: with self.subTest(tid=tid): …`로 돈다. 실패하면 출력에 tid가 보인다.
3. 행의 주석에는 **커버리지 종류(정/경/비/누/권/상)와 선정 이유**를 적는다(체크리스트의 커버리지와 같은 말).
4. 기대값이 「의심」(체크리스트 14절)인 행은 넣지 않는다(D-02). 예: 화·목요일 영업 상태 행은 만들지 않는다.
5. 흐름이 다르면(GET과 POST, 성공과 거절) 함수를 나눈다. 행에 if 분기를 넣지 않는다.

## 6. 테스트 한 개의 모양 (이름표 · GWT · 태그)

```python
# 기능: 매장 상세에 지금 영업 상태 문구가 보인다 · F-LOCATION-003 · T-LOCATION-003-FUNC-001~005
@tag("F-LOCATION-003")
def test_open_status_follows_hours(self):
    for tid, given, expected in CASES:
        with self.subTest(tid=tid):
            with freeze_now(**given):                                  # Given: 시각 고정(Reykjavik MON 09-18)
                r = self.client.get(self.site.loc["reykjavik"].url)    # When: 매장 상세 요청
            self.assertIn(STATUS_TEXT[expected], visible_text(r))      # Then: 보이는 문구
```
- 이름표 주석은 `CLAUDE.md` 5절 6번 모양을 따른다. 여러 tid는 `~`나 `,`로 적는다.
- `@tag`에는 기능 ID를 단다. 여러 기능을 검증하면 태그를 모두 단다(다대다는 FEATURE_MAP에 기록, 6장).
- Then은 `checks.py` 도우미로만 본다. 직접 `assertContains(r, '<li class="…">')`처럼 마크업을 보지 않는다.

## 7. 판 중립 규칙 (체크리스트 [판] 표시의 공통 처리)

| 보지 않는다 | 대신 본다 |
|---|---|
| class · data-* · aria-* 속성, HTML 공백, 속성 순서 | 보이는 글자, (글자, href) 목록과 순서 |
| rendition 파일 이름 · 해시 · width/height | img가 `/media/` 아래에 있고 alt가 맞는지 |
| 오류 메시지 원문(Django 폼, API `message` 원문) | 상태 코드, `message` 키가 있는지, 저장된 행 수 |
| 리다이렉트 Location이 절대인지 상대인지 | 경로 부분 |
| API meta에 **새로 생긴** 키 | 레거시 키가 모두 있고 값이 같은지(D-05) |
| 검색 결과 전체 집합과 순서 | 고유어 → 그 페이지가 결과에 포함되는지 |
| Wagtail 테스트 도우미, 앱 내부 함수 호출 | HTTP 요청과 응답만 |

## 8. DATA · API 스냅샷 기준 (D-03 · D-04 · D-05)

1. **사본**: `bakerydemodb`를 `harness/db/legacy.sqlite3`로 복사한다(원본은 열기만 한다). 목표 판 비교용은 이 사본을 다시 복사해서 `.venv-new`로 migrate한 `harness/db/target.sqlite3`다.
2. **수집기 `harness/snapshot.py`**(같은 파일을 두 가상환경에서 실행):
   - `sqlite3`: 체크리스트 F-DATA-001~004의 행 수와 행 목록(테이블 이름이 판 사이에 같은 표만, 변동값 표 제외)
   - Django `Client` + `harness.settings_copy`: `/api/v2/pages/`(offset 0과 20), 페이지 31개의 상세, `/api/v2/images/`, `/api/v2/documents/`, `/sitemap.xml`의 `<loc>` 목록
   - 출력: `harness/expected/legacy_*.json`(커밋), 목표 판 결과는 `harness/results/target_*.json`(git 무시)
3. **비교기 `harness/compare.py`**: URL은 원문 그대로 비교한다(사본은 Site 행이 같으므로 `:8000`까지 같아야 한다, D-04). meta에 새 키가 있으면 「추가」로 보고하고 실패로 보지 않는다. 레거시 키가 빠지거나 값이 다르면 실패다(D-05).
4. 수집과 비교 결과는 `CLAUDE.md` 2절 보고 형식의 근거 표로 옮긴다.

## 9. UI 테스트 기준 (U-01: 별도 `.venv-ui`)

- 대상: F-NAV-003(☰ 메뉴: 400px 열기와 닫기, 767px 숨김, 768px 보임), F-BREAD-003(보이는 대표 이미지 1장). 그 밖의 화면 동작은 서버 측 테스트로 본다.
- 서버: 레거시는 `runserver 8040`, 목표는 `8041`. 둘 다 **DB 사본**(`harness.settings_copy`)으로 띄운다. 원본 DB로 띄우지 않는다(GET도 rendition을 쓴다, `CLAUDE.md` 4절).
- 확인 방법: 「보이는지」(Playwright `to_be_visible`)와 보이는 링크 글자 목록만 본다. 클래스와 `aria-expanded`는 보지 않는다.
- 실행: `.\.venv-ui\Scripts\python.exe -m pytest ui_tests --base-url http://127.0.0.1:8040`

## 10. 하네스 · 리뷰 검증 대상 (가이드 4장 5번)

- 새 테스트를 쓰기 전에 `factories.py`, `fixtures.py`, `checks.py`에 같은 일을 하는 함수가 있는지 먼저 찾는다. 있으면 쓰고, 없을 때만 그 파일에 더한다(테스트 파일 안에 도우미를 만들지 않는다).
- 리뷰(7장)와 `harness/check_ids.py`(6장)가 잡을 것:
  - 이름표 주석이 없거나 형식이 틀림
  - `@tag`와 주석의 기능 ID가 다름
  - tid 중복
  - 체크리스트에 없는 기능 ID
  - `compat.py` 밖에서 wagtail import
  - `checks.py` 밖에서 HTML 마크업 직접 비교
  - 테스트 파일 안에 Factory 성격의 함수
  - 「의심」 행을 기대값으로 사용

## 11. 실행 명령 (Windows PowerShell)

| 하는 일 | 명령 |
|---|---|
| 레거시 전체 | `.\.venv\Scripts\python.exe manage.py test bakerydemo.tests` |
| 기능 하나 | `.\.venv\Scripts\python.exe manage.py test bakerydemo.tests --tag F-BLOG-004` |
| 목표 판 전체 | `.\.venv-new\Scripts\python.exe manage.py test bakerydemo.tests` |
| 스냅샷 수집 | `.\.venv\Scripts\python.exe harness\snapshot.py --db harness\db\legacy.sqlite3 --out harness\expected` |
| 스냅샷 비교 | `py harness\compare.py harness\expected harness\results` |
| UI | 9절 |

## 12. 결정 (U-xx) — 2026-12-15 사람이 추천안대로 결정

| ID | 질문 | 결정 |
|---|---|---|
| U-01 | UI 테스트(Playwright)를 어디서 돌릴까? | **별도 `.venv-ui`**(Py 3.12 + pytest + pytest-playwright + Chromium)에서 실행 중인 서버를 밖에서 검사한다. `.venv`에 설치하는 안은 「레거시 가상환경은 고치지 않는다」 규칙과 충돌한다. 설치(Chromium 약 150MB 「추측」)는 5장에서 실행 전에 다시 묻는다 |
| U-02 | 기준 태그 이름 | `baseline-tests`. 레거시에서 테스트 전체 통과와 스냅샷 수집을 마친 커밋에 단다 |
| U-03 | 시각 고정 도우미는 앱 모듈의 `datetime`을 바꿔 끼운다. 판을 올릴 때 앱이 시각을 얻는 방식을 바꾸면 기준 뒤에 도우미를 고쳐야 할 수 있다 | 판 올리기의 제약으로 「`bakerydemo/locations/models.py`는 모듈 수준 `datetime.now()`로 시각을 얻는 방식을 유지한다」를 `CLAUDE.md`에 넣는다. 지킬 수 없으면 사람에게 묻는다 |
