r"""DB 사본 스냅샷 수집기 — notes/TEST_STANDARD.md 8절 · 기능 F-DATA-001~004, F-API-001~007, F-PAGE-005.

같은 파일을 레거시(.venv)와 목표(.venv-new)에서 실행해 결과를 compare.py로 비교한다.

  레거시 사본 만들기(원본은 읽기 전용으로 열어 복사만 한다):
    .\.venv\Scripts\python.exe harness\snapshot.py --copy-from bakerydemodb --db harness\db\legacy.sqlite3 --out harness\expected --label legacy
  목표 판 수집(사본의 사본을 migrate한 뒤):
    .\.venv-new\Scripts\python.exe harness\snapshot.py --db harness\db\target.sqlite3 --out harness\results --label target

출력: <out>/<label>_data.json(테이블 행), <out>/<label>_api.json(API · sitemap 응답).
테이블은 sqlite3로 직접 읽는다(판마다 같은 테이블 이름만). 변동값(rendition, 검색 Query, 세션, FormSubmission,
색인)은 수집하지 않는다(체크리스트 F-DATA-005 끝 줄).
"""
import argparse
import json
import os
import re
import sqlite3
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── DATA: 테이블 행 ─────────────────────────────────────────
COUNT_TABLES = [
    "wagtailcore_page", "wagtailimages_image", "wagtaildocs_document", "base_people", "base_footertext",
    "breads_country", "breads_breadtype", "breads_breadingredient", "taggit_tag", "blog_blogpagetag",
    "blog_blogpeoplerelationship", "locations_locationoperatinghours", "base_formfield", "wagtailcore_collection",
    "wagtailcore_locale", "wagtailcore_site",
]
ROW_QUERIES = {
    # F-DATA-002: 페이지 트리
    "pages": """select p.id, ct.app_label || '.' || ct.model as type, p.slug, p.url_path, p.title,
                       p.live, p.show_in_menus, p.depth
                from wagtailcore_page p join django_content_type ct on ct.id = p.content_type_id
                order by p.path""",
    "pages_by_type": """select ct.app_label || '.' || ct.model as type, count(*) as n
                        from wagtailcore_page p join django_content_type ct on ct.id = p.content_type_id
                        group by type order by type""",
    # F-DATA-004: 이미지
    "images": """select i.id, i.title, i.file, i.width, i.height, c.name as collection
                 from wagtailimages_image i join wagtailcore_collection c on c.id = i.collection_id order by i.id""",
    # F-DATA-003: 스니펫과 관계
    "collections": """select c.name, c.depth, (select count(*) from wagtailimages_image i where i.collection_id = c.id)
                      as images from wagtailcore_collection c order by c.path""",
    "people": """select p.id, p.first_name, p.last_name, p.job_title, i.title as image
                 from base_people p left join wagtailimages_image i on i.id = p.image_id order by p.id""",
    "footer": "select id, body from base_footertext order by id",
    "countries": "select id, title from breads_country order by id",
    "bread_types": "select id, title from breads_breadtype order by id",
    "ingredients": "select id, name from breads_breadingredient order by id",
    "tags": "select id, name, slug from taggit_tag order by id",
    "blog_tags": """select bt.content_object_id as page_id, t.name as tag
                    from blog_blogpagetag bt join taggit_tag t on t.id = bt.tag_id order by page_id, tag""",
    "blog_people": """select r.page_id, r.sort_order, p.first_name || ' ' || p.last_name as person
                      from blog_blogpeoplerelationship r join base_people p on p.id = r.people_id
                      order by r.page_id, r.sort_order""",
    "blog_pages": "select page_ptr_id as id, subtitle, date_published from blog_blogpage order by page_ptr_id",
    "bread_pages": """select b.page_ptr_id as id, c.title as origin, t.title as bread_type
                      from breads_breadpage b left join breads_country c on c.id = b.origin_id
                      left join breads_breadtype t on t.id = b.bread_type_id order by b.page_ptr_id""",
    "location_pages": "select page_ptr_id as id, address, lat_long from locations_locationpage order by page_ptr_id",
    "hours": """select location_id, sort_order, day, opening_time, closing_time, closed
                from locations_locationoperatinghours order by location_id, sort_order""",
    "form_fields": """select page_id, sort_order, label, field_type, required, choices, default_value, help_text
                      from base_formfield order by page_id, sort_order""",
    "form_pages": "select page_ptr_id as id, to_address, from_address, subject from base_formpage",
    "locales": "select id, language_code from wagtailcore_locale order by id",
    "sites": "select hostname, port, site_name, root_page_id, is_default_site from wagtailcore_site order by id",
}


def collect_data(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    out = {"counts": {t: con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in COUNT_TABLES}}
    for name, sql in ROW_QUERIES.items():
        out[name] = [dict(r) for r in con.execute(sql)]
    con.close()
    return out


# ── API · sitemap ─────────────────────────────────────────
API_PARAM_CASES = [  # F-API-003: (이름, 쿼리) — 결과의 total_count와 id 목록을 남긴다
    ("type_blogpage", "type=blog.BlogPage"),
    ("child_of_blog", "child_of={blog}"),
    ("descendant_of_breads", "descendant_of={breads}"),
    ("slug_bagel", "slug=bagel"),
    ("show_in_menus", "show_in_menus=true"),
    ("search_yeast_blog", "search=yeast&type=blog.BlogPage"),
    ("fields_star", "fields=*"),
    ("fields_title_only", "fields=_,title"),
    ("order_title", "order=title"),
    ("locale_en", "locale=en"),
    ("limit_0", "limit=0"),
    ("offset_99999", "offset=99999"),
]
API_ERROR_CASES = [  # F-API-004: (이름, 경로) — 상태 코드와 message 키 여부만 남긴다(D-05)
    ("limit_21", "/api/v2/pages/?limit=21"), ("limit_neg", "/api/v2/pages/?limit=-1"),
    ("limit_abc", "/api/v2/pages/?limit=abc"), ("offset_neg", "/api/v2/pages/?offset=-1"),
    ("offset_abc", "/api/v2/pages/?offset=abc"), ("type_unknown", "/api/v2/pages/?type=foo.Bar"),
    ("fields_unknown", "/api/v2/pages/?fields=nope"), ("param_unknown", "/api/v2/pages/?unknown=1"),
    ("order_unknown", "/api/v2/pages/?order=nope"), ("page_99999", "/api/v2/pages/99999/"),
    ("page_root", "/api/v2/pages/1/"), ("locale_de", "/api/v2/pages/?locale=de"),
]


def _client_get(client, path):
    r = client.get(path)
    body = r.content.decode("utf-8")
    data = json.loads(body) if r.get("Content-Type", "").startswith("application/json") else None
    return r, data


def _all_items(client, base):
    """limit 상한 20 → offset을 넘겨 가며 모두 받는다. 각 쪽의 응답 원문을 그대로 남긴다."""
    pages, items, offset = [], [], 0
    while True:
        r, data = _client_get(client, f"{base}?limit=20&offset={offset}")
        pages.append({"offset": offset, "status": r.status_code, "body": data})
        if r.status_code != 200 or not data["items"]:
            break
        items.extend(data["items"])
        offset += 20
        if offset >= data["meta"]["total_count"]:
            break
    return pages, items


def collect_api():
    from django.test import Client

    client = Client()
    out = {}
    out["pages_list"], page_items = _all_items(client, "/api/v2/pages/")
    out["pages_detail"] = {}
    for item in sorted(page_items, key=lambda x: x["id"]):
        r, data = _client_get(client, f"/api/v2/pages/{item['id']}/")
        out["pages_detail"][str(item["id"])] = {"status": r.status_code, "body": data}

    ids = {it["meta"]["slug"]: it["id"] for it in page_items}
    params = {}
    for name, query in API_PARAM_CASES:
        query = query.format(blog=ids.get("blog"), breads=ids.get("breads"))
        r, data = _client_get(client, f"/api/v2/pages/?{query}")
        params[name] = {"query": query, "status": r.status_code,
                        "total_count": (data or {}).get("meta", {}).get("total_count"),
                        "ids": [it.get("id") for it in (data or {}).get("items", [])],
                        "titles": [it.get("title") for it in (data or {}).get("items", [])],
                        "item_keys": sorted({k for it in (data or {}).get("items", []) for k in it}),
                        "meta_keys": sorted({k for it in (data or {}).get("items", []) for k in it.get("meta", {})})}
    r = client.get("/api/v2/pages/find/?html_path=/blog/wild-yeast/")
    params["find_html_path"] = {"status": r.status_code, "location": r.get("Location", "")}
    out["pages_params"] = params

    errors = {}
    for name, path in API_ERROR_CASES:
        r, data = _client_get(client, path)
        errors[name] = {"path": path, "status": r.status_code, "has_message": isinstance(data, dict) and "message" in data}
    out["pages_errors"] = errors

    out["images_list"], image_items = _all_items(client, "/api/v2/images/")
    out["images_detail"] = {}
    for item in sorted(image_items, key=lambda x: x["id"]):
        r, data = _client_get(client, f"/api/v2/images/{item['id']}/")
        out["images_detail"][str(item["id"])] = {"status": r.status_code, "body": data}
    r, data = _client_get(client, "/api/v2/images/?search=bread")
    out["images_search_bread"] = {"status": r.status_code, "total_count": (data or {}).get("meta", {}).get("total_count"),
                                  "ids": sorted(it["id"] for it in (data or {}).get("items", []))}
    r, data = _client_get(client, "/api/v2/documents/")
    out["documents"] = {"status": r.status_code, "body": data}

    r = client.get("/sitemap.xml")  # F-PAGE-005: <loc> 목록(원문 URL, D-04)
    out["sitemap"] = {"status": r.status_code, "content_type": r.get("Content-Type", "").split(";")[0],
                      "locs": sorted(re.findall(r"<loc>([^<]+)</loc>", r.content.decode("utf-8")))}
    return out


def make_copy(src, dst):
    """원본을 읽기 전용으로 열어 sqlite backup으로 복사한다. 사본이 이미 있으면 덮어쓰지 않는다."""
    if os.path.exists(dst):
        raise SystemExit(f"사본이 이미 있다: {dst} — 덮어쓰지 않는다. 지우려면 사람이 정한다.")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    s = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    d = sqlite3.connect(dst)
    s.backup(d)
    d.close()
    s.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", required=True, help="DB 사본 경로(원본 bakerydemodb 불가)")
    ap.add_argument("--out", required=True, help="결과 폴더(harness/expected 또는 harness/results)")
    ap.add_argument("--label", required=True, help="출력 파일 머리(legacy 또는 target)")
    ap.add_argument("--copy-from", help="이 원본에서 --db 사본을 먼저 만든다(읽기 전용으로 연다)")
    a = ap.parse_args()

    db = os.path.abspath(a.db)
    if os.path.normcase(db) == os.path.normcase(os.path.join(REPO, "bakerydemodb")):
        raise SystemExit("원본 bakerydemodb로는 수집하지 않는다. --copy-from으로 사본을 만들라.")
    if a.copy_from:
        make_copy(os.path.abspath(a.copy_from), db)

    sys.path.insert(0, REPO)
    os.environ["DJANGO_SETTINGS_MODULE"] = "harness.settings_copy"
    os.environ["BAKERY_DB"] = db
    import django

    django.setup()

    os.makedirs(a.out, exist_ok=True)
    results = {"data": collect_data(db), "api": collect_api()}
    for kind, payload in results.items():
        path = os.path.join(a.out, f"{a.label}_{kind}.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print(f"wrote {path}")
    d = results["data"]["counts"]
    print(f"pages={d['wagtailcore_page']} images={d['wagtailimages_image']} "
          f"api_pages={results['api']['pages_list'][0]['body']['meta']['total_count']} "
          f"sitemap_locs={len(results['api']['sitemap']['locs'])}")


if __name__ == "__main__":
    main()
