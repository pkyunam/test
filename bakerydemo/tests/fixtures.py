"""환경 준비 · 초기화 · 정리(Fixture) — TEST_STANDARD 3절.

- SiteTestCase: 클래스당 한 번 build_site()로 표준 트리를 만든다. 테스트마다 트랜잭션이 롤백된다.
- 이미지 파일은 임시 MEDIA_ROOT에 쓰고 클래스가 끝나면 지운다(원본 bakerydemo/media에 쓰지 않는다).
- freeze_now(): 영업 상태 판정용 시각 고정. ⚠ 앱 모듈의 `datetime` 이름을 바꿔 끼운다(CLAUDE.md 4절 판 올리기 제약).
"""
import contextlib
import datetime
import shutil
import tempfile
from unittest import mock

from django.test import Client, TestCase, override_settings

from types import SimpleNamespace

from .compat import Site
from .factories import build_site

# 시각 고정의 기준 주: 2026-12-14(월) ~ 2026-12-20(일). 요일 코드 → 날짜.
_WEEK = {
    "MON": datetime.date(2026, 12, 14), "TUE": datetime.date(2026, 12, 15), "WED": datetime.date(2026, 12, 16),
    "THU": datetime.date(2026, 12, 17), "FRI": datetime.date(2026, 12, 18), "SAT": datetime.date(2026, 12, 19),
    "SUN": datetime.date(2026, 12, 20),
}
_TIME_TARGET = "bakerydemo.locations.models.datetime"


@contextlib.contextmanager
def freeze_now(day, at):
    """day: "MON"…"SUN"(달력 요일), at: "HH:MM:SS". 이 블록 안에서 앱의 datetime.now()가 그 시각을 돌려준다."""
    fixed = datetime.datetime.combine(_WEEK[day], datetime.time.fromisoformat(at))

    class _Frozen(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed if tz is None else fixed.replace(tzinfo=tz)

    with mock.patch(_TIME_TARGET, _Frozen):
        yield fixed


def csrf_client():
    """CSRF 검사를 켠 클라이언트(F-CONTACT-004)."""
    return Client(enforce_csrf_checks=True)


class TempMediaMixin:
    """클래스 단위 임시 MEDIA_ROOT."""

    @classmethod
    def setUpClass(cls):
        cls._media_dir = tempfile.mkdtemp(prefix="bakery-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_dir, ignore_errors=True)


def _to_ids(value):
    """build_site() 결과를 pk만 남긴 값으로 — 모델 객체를 클래스 속성에 두지 않는다.

    Django는 setUpTestData 속성을 테스트마다 deepcopy한다. StreamField 값(StructValue)은 deepcopy가 안 돼
    Django 4.0은 경고만 내고 객체를 공유하고(메모리 상태가 다음 테스트로 샌다), 4.1부터는 예외가 난다.
    """
    if isinstance(value, dict):
        return {k: _to_ids(v) for k, v in value.items()}
    if isinstance(value, SimpleNamespace):
        return SimpleNamespace(**{k: _to_ids(v) for k, v in vars(value).items()})
    return (type(value), value.pk)


def _from_ids(value):
    if isinstance(value, dict):
        return {k: _from_ids(v) for k, v in value.items()}
    if isinstance(value, SimpleNamespace):
        return SimpleNamespace(**{k: _from_ids(v) for k, v in vars(value).items()})
    model, pk = value
    obj = model.objects.get(pk=pk)
    return obj.specific if hasattr(obj, "specific") and not isinstance(obj, Site) else obj


class SiteTestCase(TempMediaMixin, TestCase):
    """표준 트리 위에서 도는 기능 테스트의 기반 클래스. 테스트는 self.site로 페이지를 꺼낸다.

    트리는 클래스당 한 번 만들고(setUpTestData), self.site의 페이지 객체는 테스트마다 DB에서 새로 읽는다.
    """

    @classmethod
    def setUpTestData(cls):
        cls._site_ids = _to_ids(build_site())

    def setUp(self):
        super().setUp()
        self.site = _from_ids(self._site_ids)

    def get(self, path, **kwargs):
        return self.client.get(path, **kwargs)

    def url(self, page):
        """페이지의 공개 경로(상대 경로) — 판에 상관없이 경로만 쓴다."""
        return page.specific.url
