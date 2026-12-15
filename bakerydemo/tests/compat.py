"""판마다 다른 import를 가두는 유일한 곳(TEST_STANDARD 1 · 4절).

Wagtail 3.0에서 `wagtail.core.models` → `wagtail.models`로 바뀌었다. 테스트와 다른 도우미는
Wagtail 모델을 여기서만 가져온다. 앱 모델(bakerydemo.*)도 factories.py와 여기 말고는 import하지 않는다.
"""
try:  # Wagtail >= 3.0
    from wagtail.models import Collection, Page, PageViewRestriction, Site
except ImportError:  # Wagtail 2.x (레거시)
    from wagtail.core.models import Collection, Page, PageViewRestriction, Site

from wagtail.images import get_image_model

Image = get_image_model()

__all__ = ["Collection", "Image", "Page", "PageViewRestriction", "Site"]
