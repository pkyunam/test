"""DB 사본으로 앱을 돌리는 설정 — 원본 `bakerydemodb`를 열지 않는다(CLAUDE.md 4절).

사용: DJANGO_SETTINGS_MODULE=harness.settings_copy, 사본 경로는 환경 변수 BAKERY_DB(기본 harness/db/legacy.sqlite3).
dev 설정을 그대로 따르고 DB만 바꾼다. 판을 올린 뒤에도 같은 파일을 쓴다(dev 설정이 남아 있는 한).
"""
import os

from bakerydemo.settings.dev import *  # noqa: F401,F403
from bakerydemo.settings.dev import BASE_DIR

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DB = os.environ.get("BAKERY_DB") or os.path.join(_REPO, "harness", "db", "legacy.sqlite3")
_ORIGINAL = os.path.normcase(os.path.abspath(os.path.join(BASE_DIR, "bakerydemodb")))

if os.path.normcase(os.path.abspath(_DB)) == _ORIGINAL:
    raise RuntimeError("harness.settings_copy는 원본 bakerydemodb를 쓰지 않는다. 사본 경로를 BAKERY_DB로 주라.")

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": _DB}}
