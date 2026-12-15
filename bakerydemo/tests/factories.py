"""데이터 생성(Factory) — TEST_STANDARD 4절.

- `make_*(**overrides)`: 기본값은 legacy.py의 레거시 실측값이고, 넘긴 값만 바꾼다.
- 스니펫은 이름으로 get_or_create — 같은 이름을 두 번 만들지 않는다.
- `build_site()`: 체크리스트 12.2 의존 순서대로 표준 트리(축소판)를 만든다.
- 레거시 스키마의 함정(예: 영업시간 closed는 NULL 불가)은 이 파일 안에만 둔다.
"""
import datetime
import io
import json
from types import SimpleNamespace

from django.core.files.images import ImageFile
from PIL import Image as PILImage

from bakerydemo.base.models import FooterText, FormField, FormPage, GalleryPage, HomePage, People, StandardPage
from bakerydemo.blog.models import BlogIndexPage, BlogPage, BlogPeopleRelationship
from bakerydemo.breads.models import BreadIngredient, BreadPage, BreadsIndexPage, BreadType, Country
from bakerydemo.locations.models import LocationOperatingHours, LocationPage, LocationsIndexPage

from . import legacy as L
from .compat import Collection, Image, Page, PageViewRestriction, Site


# ── 기본 부품 ────────────────────────────────────────────
def streamfield(*blocks):
    """StreamField 원시 JSON — 판마다 다른 StreamValue 표현을 피한다. blocks: (type, value) 쌍."""
    return json.dumps([{"type": t, "value": v} for t, v in blocks])


def paragraphs(*htmls):
    return streamfield(*[("paragraph_block", h) for h in htmls])


def _png_file(name):
    buf = io.BytesIO()
    PILImage.new("RGB", (8, 8), (200, 150, 100)).save(buf, "PNG")
    buf.seek(0)
    return ImageFile(buf, name=name)


def make_collection(name):
    root = Collection.get_first_root_node()
    found = root.get_children().filter(name=name).first()
    return found or root.add_child(name=name)


def make_image(title, collection=None):
    """제목이 같으면 다시 만들지 않는다. 파일은 MEDIA_ROOT(테스트에서는 임시 폴더)에 쓴다."""
    found = Image.objects.filter(title=title).first()
    if found:
        return found
    slug = "".join(c if c.isalnum() else "_" for c in title.encode("ascii", "ignore").decode() or "img")
    kwargs = {"title": title, "file": _png_file(f"{slug}.png")}
    if collection is not None:
        kwargs["collection"] = collection
    return Image.objects.create(**kwargs)


def _publish_date(page, when):
    """first_published_at을 고정 값으로 — 저장 훅을 거치지 않게 update로 쓴다."""
    if when is not None:
        type(page).objects.filter(pk=page.pk).update(first_published_at=when, last_published_at=when)
        page.first_published_at = when


# ── 스니펫 ───────────────────────────────────────────────
def make_country(title):
    return Country.objects.get_or_create(title=title)[0]


def make_bread_type(title):
    return BreadType.objects.get_or_create(title=title)[0]


def make_ingredient(name):
    return BreadIngredient.objects.get_or_create(name=name)[0]


def make_person(first_name, last_name, job_title="", image_title=None):
    person = People.objects.filter(first_name=first_name, last_name=last_name).first()
    if person:
        return person
    image = make_image(image_title) if image_title else None
    return People.objects.create(first_name=first_name, last_name=last_name, job_title=job_title, image=image)


def person_by_name(full_name):
    first, _, last = full_name.rpartition(" ")
    return People.objects.get(first_name=first, last_name=last)


def make_footer(body=L.FOOTER_HTML):
    return FooterText.objects.create(body=body)


# ── 페이지 ───────────────────────────────────────────────
def make_bread(parent, slug, title, origin=None, bread_type=None, published_at=None, image_title=None,
               introduction="", ingredients=()):
    page = BreadPage(
        title=title, slug=slug, introduction=introduction,
        origin=make_country(origin) if origin else None,
        bread_type=make_bread_type(bread_type) if bread_type else None,
        image=make_image(image_title) if image_title else None,
    )
    parent.add_child(instance=page)
    if ingredients:
        page.ingredients.set([make_ingredient(n) for n in ingredients])
        page.save()
    _publish_date(page, published_at)
    return page


def make_hours(day, hours):
    """hours: ("09:00", "18:00") 또는 None(휴무). 레거시 스키마는 closed가 NULL을 허용하지 않는다."""
    if hours is None:
        return LocationOperatingHours(day=day, opening_time=None, closing_time=None, closed=True)
    o, c = (datetime.time.fromisoformat(h) for h in hours)
    return LocationOperatingHours(day=day, opening_time=o, closing_time=c, closed=False)


def make_location(parent, slug, title, address="", lat_long="64.1, -21.9", hours=None, introduction=""):
    page = LocationPage(title=title, slug=slug, address=address, lat_long=lat_long, introduction=introduction)
    page.hours_of_operation = [make_hours(d, (hours or {}).get(d)) for d in L.DAYS] if hours is not None else []
    parent.add_child(instance=page)
    return page


def make_blog_post(parent, slug, title, subtitle="", date_published=None, tags=(), authors=(), image_title=None,
                   introduction="", body=None):
    page = BlogPage(
        title=title, slug=slug, subtitle=subtitle, date_published=date_published, introduction=introduction,
        image=make_image(image_title) if image_title else None,
        body=body or paragraphs(f"<p>{title} body.</p>"),
    )
    page.blog_person_relationship = [BlogPeopleRelationship(people=person_by_name(a)) for a in authors]
    parent.add_child(instance=page)
    if tags:
        page.tags.add(*tags)
        page.save()
    return page


def make_form_page(parent, slug="contact-us", title="Contact Us", fields=L.FORM_FIELDS, **overrides):
    values = dict(L.FORM)
    values.update(overrides)
    page = FormPage(
        title=title, slug=slug, show_in_menus=True,
        to_address=values["to_address"], from_address=values["from_address"], subject=values["subject"],
        thank_you_text=values["thank_you_text"], body=paragraphs(values["body_html"]),
    )
    page.form_fields = [FormField(label=label, field_type=ftype, required=True, choices=choices,
                                  default_value=default, help_text=help_text)
                        for label, _name, ftype, choices, default, help_text in fields]
    parent.add_child(instance=page)
    return page


# ── 상태 변형(SEC · INT) ────────────────────────────────────
def unpublish(page):
    page.unpublish()
    return page


def hide_from_menu(page):
    page.show_in_menus = False
    page.save()
    return page


def restrict(page, password="secret"):
    return PageViewRestriction.objects.create(page=page, restriction_type="password", password=password)


def save_draft(page, **changes):
    """공개판은 그대로 두고 draft(리비전)만 바꾼다."""
    page = page.specific
    for k, v in changes.items():
        setattr(page, k, v)
    page.save_revision()
    return page


# ── 표준 트리 ─────────────────────────────────────────────
def build_site():
    """체크리스트 12.2 의존 순서: Root → Site → Home → 1단(메뉴 순서) → 2단 → Home 연결 → Footer.

    반환: SimpleNamespace(home, index{slug: page}, breads{slug}, locations{slug}, posts{slug}, form, gallery, about)
    """
    root = Page.objects.get(depth=1)
    bakeries = make_collection(L.GALLERY_COLLECTION)
    for title in L.GALLERY_IMAGES:
        make_image(title, collection=bakeries)
    for first, last, job, img in L.PEOPLE:
        make_person(first, last, job, img)

    h = L.HOME
    home = root.add_child(instance=HomePage(
        title=h["title"], slug="home-test", seo_title=h["seo_title"], hero_text=h["hero_text"], hero_cta=h["hero_cta"],
        promo_title=h["promo_title"], promo_text=h["promo_text"], body=paragraphs(h["body_html"]),
        image=make_image("Breads 1"), promo_image=make_image("Misc Breads"),
        featured_section_1_title=h["featured_section_1_title"],
        featured_section_2_title=h["featured_section_2_title"],
        featured_section_3_title=h["featured_section_3_title"],
    ))
    site = Site.objects.get(is_default_site=True)
    old_root = site.root_page
    site.root_page = home
    site.save()
    if old_root.pk != home.pk:  # 마이그레이션이 만든 Welcome 페이지
        old_root.delete()

    idx = {}
    for slug, (kind, title, seo_title, intro) in L.INDEX.items():
        if kind == "BreadsIndexPage":
            page = BreadsIndexPage(title=title, slug=slug, introduction=intro)
        elif kind == "LocationsIndexPage":
            page = LocationsIndexPage(title=title, slug=slug, introduction=intro)
        elif kind == "BlogIndexPage":
            page = BlogIndexPage(title=title, slug=slug, introduction=intro)
        elif kind == "GalleryPage":
            page = GalleryPage(title=title, slug=slug, introduction=intro, collection=bakeries,
                               image=make_image("Ølandshvedebrød"))
        elif kind == "FormPage":
            idx[slug] = make_form_page(home, slug=slug, title=title)
            continue
        else:
            page = StandardPage(title=title, slug=slug, introduction=intro, image=make_image(L.ABOUT["image"]),
                                body=paragraphs(f"<h2>{L.ABOUT['heading']}</h2><p>About this demo.</p>"))
        page.seo_title = seo_title
        page.show_in_menus = True
        home.add_child(instance=page)
        idx[slug] = page

    breads = {}
    for slug, title, origin, btype, when, img, intro in L.BREADS:
        breads[slug] = make_bread(idx["breads"], slug, title, origin=origin, bread_type=btype, published_at=when,
                                  image_title=img, introduction=intro)
    locations = {}
    for slug, title, address, lat_long, hours in L.LOCATIONS:
        locations[slug] = make_location(idx["locations"], slug, title, address=address, lat_long=lat_long,
                                        hours=hours, introduction=f"{title} bakery intro text for the location page.")
    posts = {}
    for slug, title, subtitle, date, tags, authors, img in L.BLOG_POSTS:
        body = None
        if slug == "sliced-bread":
            q = L.BLOG_BODY["sliced-bread"]
            body = streamfield(("paragraph_block", "<p>Sandwich breads are produced in many varieties.</p>"),
                               ("block_quote", {"text": q["quote"], "attribute_name": q["quote_by"]}))
        elif slug == "joy-baking-soda":
            c = L.BLOG_BODY["joy-baking-soda"]
            body = streamfield(("paragraph_block", "<p>Baking soda has many names.</p>"),
                               ("image_block", {"image": make_image(c["image"]).pk, "caption": c["caption"],
                                                "attribution": c["attribution"]}))
        posts[slug] = make_blog_post(idx["blog"], slug, title, subtitle=subtitle, date_published=date, tags=tags,
                                     authors=authors, image_title=img, introduction=f"{title} introduction.",
                                     body=body)

    home.featured_section_1 = idx["breads"]
    home.featured_section_2 = idx["locations"]
    home.featured_section_3 = idx["blog"]
    home.hero_cta_link = idx["about"]
    home.save()
    make_footer()
    return SimpleNamespace(home=home, site=site, index=idx, breads=breads, locations=locations, posts=posts,
                           form=idx["contact-us"], gallery=idx["gallery"], about=idx["about"])


# ── 보충(LOCATION · CONTACT) ─────────────────────────────────
def add_hours_row(page, day, opening=None, closing=None, closed=False):
    """영업시간 한 행을 직접 더한다(예: closed=False인데 시간이 빈 행). opening/closing: "HH:MM" 또는 None."""
    o = datetime.time.fromisoformat(opening) if opening else None
    c = datetime.time.fromisoformat(closing) if closing else None
    return LocationOperatingHours.objects.create(location=page, day=day, opening_time=o, closing_time=c,
                                                 closed=closed)


def submission_count(page):
    """문의 폼 제출 행 수(DB 행 수 관측, F-CONTACT-002~004). FormSubmission 경로는 2.16 ~ 8.x에서 같다."""
    from wagtail.contrib.forms.models import FormSubmission
    return FormSubmission.objects.filter(page_id=page.pk).count()


# ── 태그(BLOG) ─────────────────────────────────────────────
def make_tag(name):
    """어느 글에도 붙지 않은 태그(체크리스트 F-BLOG-003/004의 「쓰이지 않는 태그」). 이름으로 get_or_create."""
    from taggit.models import Tag
    return Tag.objects.get_or_create(name=name, defaults={"slug": name})[0]


# ── 공개판 필드 바꾸기(HOME · PAGE) ────────────────────────────
def update_page(page, **fields):
    """공개판의 필드를 바로 바꿔 저장한다(draft가 아니다). 예: update_page(home, featured_section_2=None),
    update_page(location, body=streamfield(...)). save_draft와 달리 화면에 바로 반영된다."""
    page = page.specific
    for k, v in fields.items():
        setattr(page, k, v)
    page.save()
    return page


# ── DB에서 다시 읽기(BLOG · BREAD) ─────────────────────────────
def fresh(page):
    """DB에서 다시 읽은 specific 페이지. 상태를 바꾸기 전에 쓴다.
    ⚠ 레거시(Django 4.0)에서는 build_site()의 BlogPage(StructValue 포함)가 deepcopy되지 않아 setUpTestData 객체가
    테스트 사이에 공유된다 — 그 객체를 바꾸면 다음 테스트로 메모리 상태가 샌다."""
    return Page.objects.get(pk=page.pk).specific
