# 참조 공식 문서 · MCP 추천 (가이드 2장)

> 상태: **초안 (2026-12-15)**. 이 문서는 추천일 뿐이고, 적용 여부는 사람이 정한다.
> 근거: 조사일에 각 URL을 직접 열어 확인했다. 열어 보지 못하고 URL 패턴으로만 적은 것은 「추측」으로 표시했다.
> 적용을 지시받으면 MCP를 설치하고, `CLAUDE.md` 6절 「참조 공식 문서 · MCP」 표에 핵심만 옮긴다. 그 뒤로는 그 표만 기준으로 삼는다.

## 먼저 알아야 할 결론 (계획에 영향을 주는 사실 5가지)

1. **Python 하나로 양쪽 환경을 돌릴 수 없다.** Wagtail 2.16은 Py 3.7–3.10, Wagtail 8.1은 3.11–3.15, Django 6.0은 3.12–3.14만 지원한다. 그래서 「양쪽에서 도는 테스트」는 **같은 테스트 코드를 `.venv`(3.10)와 `.venv-new`(3.12)에서 각각 돌리는 것**이다. `CLAUDE.md` 2절의 판 중립 원칙과 맞는다.
2. **공식 문서는 「한 번에 뛰기」를 권하지 않는다.** Wagtail 공식 권고는 "We recommend upgrading one feature release at a time"이다. 그 이유로 "too many schema changes in one go"면 마이그레이션이 실패할 수 있다는 점을 든다. `upgrade-wagtail` 스킬도 판마다 순서대로 올린다.
   → 3.JPG의 방침(한 번에 올리고, 막히면 나눈다)과 **충돌한다.** 아래 「사람이 판단할 것 1」을 보라.
3. **기준일 `exclude_newer 2026-12-05`로는 Wagtail 8.1.1을 받을 수 없다.** 8.1.1은 2026-12-07에 나왔다. 받을 수 있는 것은 **8.1.0**(2026-11-02)이다.
4. **upstream `wagtail/bakerydemo` main이 이미 목표 판이다.** `Django>=6.0,<6.1`, `wagtail>=8.1,<8.2`, `wagtail-font-awesome-svg>=1,<2`, `django-debug-toolbar>=4.2,<5`를 쓰고, modeladmin 대신 `SnippetViewSet`을 쓴다. 같은 앱의 현행판이므로 가장 직접적인 대조 자료다. 단, 이 저장소의 기능 보존 기준은 upstream이 아니라 **우리 레거시가 내는 결과**다.
5. **`/api/v2/`는 Wagtail 8.1에서 「변경 없이 지원」된다.** 8.2부터 경고가 나오고 9.0에서 제거된다. 목표가 8.1이라 이번 작업에는 영향이 없다. 다만 다음 업그레이드의 위험으로 기록해 둔다.

---

## 1. 기능 중심 체크리스트 설계
참고 공식 docs & MCP: **Wagtail API v2 usage**, **upstream bakerydemo**, **Playwright MCP**

- **Wagtail API v2 usage** — https://docs.wagtail.org/en/stable/advanced_topics/api/v2/usage.html
  기본 필드(id, meta.type, detail_url, html_url, slug, first_published_at …)와 `fields`, `type`, `order`, `search` 파라미터가 정의돼 있다. 「API 항목 이름과 값이 그대로」를 체크리스트 항목으로 나눌 때 기준이 된다.
- **wagtail/bakerydemo (upstream)** — https://github.com/wagtail/bakerydemo
  같은 데모의 최신판이다. 기능 목록(메뉴, 블로그, 빵, 매장, 검색, 폼)을 대조해서 우리 체크리스트에 빠진 기능이 없는지 확인한다.
- **Playwright MCP (Microsoft 공식, Apache-2.0)** — https://github.com/microsoft/playwright-mcp
  접근성 트리 스냅샷으로 실행 중인 레거시 사이트(8040)를 실제로 돌아다닌다. 좁은 화면 ☰ 메뉴처럼 코드만 읽어서는 확정하기 어려운 동작을 근거로 남긴다.

## 2. 테스트 구축 기준 설계
참고 공식 docs & MCP: **Django Testing tools**, **Wagtail testing (2.16.3 · stable)**, **unittest subTest**

- **Django Testing tools** — https://docs.djangoproject.com/en/6.0/topics/testing/tools/ (4.0판은 `/en/4.0/`)
  Client, TestCase, setUpTestData, fixtures, assertContains, `@tag`가 양쪽 판에 모두 있다. Fixture와 Factory 설계를 이 공통 부분으로 제한하는 근거다.
- **Wagtail testing** — 2.16.3: https://docs.wagtail.org/en/v2.16.3/advanced_topics/testing.html · stable: https://docs.wagtail.org/en/stable/advanced_topics/testing.html
  2.16에는 `wagtail.tests.utils.WagtailPageTests`만 있다. 3.0에서 `wagtail.test`로 이름이 바뀌었고, `assertPageIsRoutable` 계열은 4.1에서 추가됐다. **Wagtail 테스트 도우미는 양쪽 판에서 같지 않으므로**, 공통 테스트는 Django `TestCase`와 `Client`, HTML/JSON 검증만으로 짠다.
- **unittest subTest** — https://docs.python.org/3/library/unittest.html#distinguishing-test-iterations-using-subtests
  Parameterized 테스트를 추가 패키지 없이 구현하는 표준 방법이다. 양쪽 Python에 다 있다.

## 3. 실제 테스트 구축
참고 공식 docs & MCP: **Playwright for Python**, **Django LiveServerTestCase**, **Playwright MCP**

- **Playwright Python test runners** — https://playwright.dev/python/docs/test-runners
  pytest-playwright fixture와, unittest.TestCase에 page를 주입하는 예시가 있다. ☰ 메뉴(`UI` 테스트)의 구현 기준이다.
- **Django LiveServerTestCase / StaticLiveServerTestCase** — https://docs.djangoproject.com/en/6.0/topics/testing/tools/#liveservertestcase
  브라우저 테스트에서 테스트 DB 위에 실제 서버를 띄우는 공식 방법이다. 정적 파일(jQuery, bootstrap.js)까지 서빙해야 하므로 Static 판이 필요하다. Playwright와 함께 쓸 때 `DJANGO_ALLOW_ASYNC_UNSAFE`가 필요한지는 「추측」이다(공식 문서에 언급 없음).
- **Playwright MCP** — 위와 같다. 테스트를 쓰기 전에 실제 셀렉터와 토글 동작을 확인하는 데 쓴다.

## 4. 기능–코드–테스트 매핑 · 선별 실행
참고 공식 docs & MCP: **Django test tagging**, **django-admin test**

- **Tagging tests** — https://docs.djangoproject.com/en/6.0/topics/testing/tools/#tagging-tests
  `@tag("F-BLOG-002")`와 `--tag`로 **기능 ID 단위 선별 실행**을 Django 기본 기능만으로 할 수 있다(양쪽 판 공통). `harness/select_tests.py`의 출력 형식 후보다.
- **django-admin test** — https://docs.djangoproject.com/en/6.0/ref/django-admin/#test (「추측」: 열어 보지 않음)
  라벨, `--tag`, `-k`, `--parallel` 옵션이 있다. 선별 실행 명령의 형식을 정할 때 쓴다.
- MCP: **필요 없다.** 매핑과 선별 실행은 로컬 `git diff`와 md 파일로 충분하다. GitHub 연동은 이미 설치한 `gh` CLI로 된다.

## 5. 단계별 수정 워크플로우 (실제 판 올리기)
참고 공식 docs & MCP: **Upgrading Wagtail**, **Wagtail 릴리스 노트**, **upgrade-wagtail 스킬**, **Django 릴리스 노트 · deprecation timeline**, **django-upgrade**, **Pillow**, **Bootstrap 5 migration**, **uv exclude-newer**, **Context7 MCP(선택)**

- **Upgrading Wagtail (호환표)** — https://docs.wagtail.org/en/stable/releases/upgrading.html (에이전트용은 `.html.md`)
  판별 Django/Python 호환표와 업그레이드 절차(경고 해결, 릴리스 노트 확인, DB 백업)가 있다. 경로와 순서를 정하는 단일 기준이다.
- **Release schedule** — https://github.com/wagtail/wagtail/wiki/Release-schedule
  LTS 판: 2.15, 4.1, 5.2, 6.3, 7.0, 7.4. 「나눠 올리기」로 전환할 때 쉬어 갈 판을 고르는 근거다.
- **Wagtail 릴리스 노트, 주요 단절점** — `https://docs.wagtail.org/en/stable/releases/<판>.html`
  - **3.0**: `wagtail.core` → `wagtail`, `edit_handlers` → `panels`. **`wagtail updatemodulepaths`로 자동 변환**할 수 있다.
  - **4.0**: `BaseSetting` → `BaseSiteSetting`, django-taggit 3 이상
  - **5.0**: Django 4.0 지원 종료, StreamField에 `use_json_field=True` 필수
  - **6.0**: `wagtail.contrib.modeladmin` 제거 (이 저장소는 `base/wagtail_hooks.py`에서 사용 중)
  - **8.0**: 6.4–7.3에서 deprecated된 기능 제거(`TAG_LIMIT` → `WAGTAIL_TAG_LIMIT` 등)
  - **8.1**: Python 3.10 지원 종료, v2 API 유지
- **upgrade-wagtail 스킬** — 로컬 `..\optional-skills\upgrade-wagtail\SKILL.md` · 소개 https://next.wagtail.org/blog/an-agent-skill-to-upgrade-your-wagtail-site/
  Wagtail 코어 팀이 만든 절차다(경로 확인 → 기준선 → 의존성 감사 → 릴리스 노트 적용 → 수정 → 보고). 다만 「브랜치마다 커밋」과 「동작이 바뀌면 테스트 수정」은 우리 규칙과 충돌하므로 따르지 않는다(`CLAUDE.md` 6절).
- **llms.txt** — https://docs.wagtail.org/en/latest/llms.txt
  Wagtail 개발 문서 색인이다. 에이전트가 문서를 찾아 헤매지 않고 바로 해당 페이지로 가게 한다.
- **Django 릴리스 노트 4.1–6.0** — `https://docs.djangoproject.com/en/6.0/releases/<판>/` (6.0만 열어 봤다. 나머지는 「추측」)
  **Deprecation timeline** — https://docs.djangoproject.com/en/6.0/internals/deprecation/
  - 5.0에서 제거: `USE_L10N`, pytz. `USE_TZ` 기본값이 True로 바뀌었다.
  - 5.1에서 제거: `index_together`, `DEFAULT_FILE_STORAGE`/`STATICFILES_STORAGE` → `STORAGES`
  - 6.0에서 `DEFAULT_AUTO_FIELD` 기본값이 BigAutoField로 바뀌었다. **기존 DB 보존을 위해 명시적으로 고정해야 한다.**
- **django-upgrade** — https://django-upgrade.readthedocs.io/en/latest/
  1.27.0부터 `--target-version 6.0`을 지원한다. 기계적인 import와 설정 변환은 도구에 맡기고, 사람과 리뷰는 의미가 바뀌는 변경에 집중한다.
- **Pillow Python support** — https://pillow.readthedocs.io/en/stable/installation/python-support.html
  Python 3.12는 Pillow 10.1 이상이 필요하다. 보안 이슈(2.JPG)의 절반이 해결되는지 판단하는 근거다.
- **Bootstrap 5 Migration** — https://getbootstrap.com/docs/5.3/migration/
  jQuery 의존이 빠지고 `data-toggle` → `data-bs-toggle`로 바뀌었다. 3 → 5 직행 가이드는 없다. ☰ 메뉴는 **vanilla JS로 교체하는 방안**과 비교해서 정한다.
- **대체 패키지**
  - wagtailfontawesome → **wagtail-font-awesome-svg** https://github.com/wagtail-nest/wagtail-font-awesome-svg (upstream이 `>=1,<2` 사용)
  - modeladmin → **Snippets `SnippetViewSet`** https://docs.wagtail.org/en/stable/topics/snippets/customizing.html (「추측」: 열어 보지 않음). `wagtail-modeladmin` 2.5.0은 Wagtail 8.1 지원을 명시하지 않는다.
- **uv exclude-newer** — https://docs.astral.sh/uv/reference/settings/#exclude-newer · pip compile https://docs.astral.sh/uv/pip/compile/
  `.venv-new` 설치를 2026-12-05 기준으로 재현 가능하게 고정하는 방법이다.
- **Context7 MCP (Upstash, 선택)** — https://github.com/upstash/context7
  버전별 라이브러리 문서를 주입한다. 다만 백엔드가 비공개이고, 위 공식 URL과 llms.txt로 대부분 대체되므로 **우선순위가 낮다**.

## 6. 코드 리뷰 설계
참고 공식 docs & MCP: **각 릴리스 노트의 「Upgrade considerations」**, **Django deprecation timeline**, **django-upgrade**

- **Upgrade considerations (Wagtail 릴리스 노트마다)** — 5장의 URL과 같다.
  리뷰 체크리스트의 원천이다(제거된 API, 동작 변경). 예를 들어 8.1에서는 사이트맵이 모든 로케일을 포함하고, `ajax_template`이 `Vary` 헤더를 붙인다.
- **Django deprecation timeline** — 5장과 같다.
  남은 deprecated 사용을 찾는 기준이다. `python -Wa manage.py test`로 경고 0을 리뷰 게이트로 두는 안이 있다(「추측」: 공식 권고 문구는 확인하지 않음).
- **django-upgrade** — 리뷰 전에 돌려서, 리뷰 대상을 의미 변경으로 좁힌다.
- MCP: **필요 없다.** 리뷰는 로컬 `git diff`와 리뷰 스킬(서브에이전트)로 한다.

---

## MCP 추천 요약
| MCP | 추천 | 쓰는 단계 | 이유 · 조건 |
|---|---|---|---|
| **Playwright MCP** | ✅ 추천 | 1 · 3 (· 5 화면 비교) | ☰ 메뉴 등 JS 동작을 실제 브라우저로 확인한다. Node v26이 설치돼 있다. 설치: `claude mcp add playwright npx @playwright/mcp@latest` |
| Context7 | △ 선택 | 5 | 공식 URL과 llms.txt로 대부분 대체된다 |
| GitHub MCP | ✗ 불필요 | — | `gh` CLI로 충분하다 |
| Wagtail 전용 공식 MCP | 없음 | — | Wagtail 공식이 제공하는 것은 llms.txt와 upgrade-wagtail 스킬이다 |

## 확인 못 한 것
- 현재 쓰는 `wagtailfontawesome`의 유지 상태와 8.x 호환 여부(PyPI 페이지 로딩 실패)
- 2026-12-05 이전 Django 6.0.x의 최신 패치 번호, Wagtail 8.1이 요구하는 Pillow와 django-taggit의 하한 → `.venv-new` 설치 시 uv의 해석 결과로 확인한다
- django-debug-toolbar 4.x의 Django 6.0 공식 지원 여부(upstream이 쓰므로 동작은 「추측」)
- Playwright와 LiveServerTestCase를 함께 쓸 때의 설정
- 「추측」으로 표시한 URL들(열어 보지 않음, 같은 패턴의 다른 페이지는 열림)

## 사람이 판단할 것
1. **업그레이드 방식** — 공식 권고(판마다)와 3.JPG(한 번에)가 충돌한다. 추천안은 **「최종 결과물은 목표 판으로 한 번에 올리되, 마이그레이션만 DB 복사본에서 판을 나눠 리허설한다」**이다. ROADMAP(8장)에서 확정한다.
2. **MCP 적용** — Playwright MCP를 설치하고 `CLAUDE.md`에 매핑할지 정한다. Context7은 넣을지 뺄지 정한다.
3. **CLAUDE.md 매핑 범위** — 위 6개 단계의 핵심 URL을 그대로 옮길지, 줄일지 정한다.
