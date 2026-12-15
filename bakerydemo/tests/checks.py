"""결과 검증 도우미 — TEST_STANDARD 6 · 7절. 테스트의 Then은 이 함수들로만 본다.

판 중립: class · data-* · aria-* · 공백 · 렌디션 파일 이름을 보지 않는다. 보이는 글자, (글자, href), 상태 코드,
JSON 키와 값만 본다. 마크업을 직접 비교하는 코드는 이 파일 밖에 두지 않는다.
"""
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

_SKIP = {"script", "style", "head", "title", "noscript", "template"}
_VOID = {"br", "img", "input", "meta", "link", "hr", "source", "area", "base", "col", "embed", "wbr", "param"}


class _Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.links, self.imgs, self.title = [], [], [], ""
        self.forms, self.fields, self.labels, self.options = [], [], [], []
        self._skip = 0
        self._a = None
        self._title = False
        self._label = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in _SKIP and tag not in _VOID:
            self._skip += 1
            self._title = tag == "title"
        if tag == "a":
            self._a = [a.get("href"), []]
        elif tag == "img":
            self.imgs.append((a.get("src") or "", a.get("alt") or ""))
        elif tag == "form":
            self.forms.append({k: (v or "") for k, v in a.items()})
        elif tag in ("input", "textarea", "select"):
            self.fields.append((tag, a.get("type") or "", a.get("name") or "", a.get("value") or ""))
        elif tag == "option":
            self.options.append(a.get("value") or "")
        elif tag == "label":
            self._label = []
        if tag in ("br", "p", "div", "li", "h1", "h2", "h3", "h4", "h5", "td", "tr", "address", "time"):
            self.text.append(" ")

    def handle_endtag(self, tag):
        if tag in _SKIP and self._skip:
            self._skip -= 1
            self._title = False
        if tag == "a" and self._a is not None:
            href, parts = self._a
            self.links.append((norm(" ".join(parts)), href))
            self._a = None
        if tag == "label" and self._label is not None:
            self.labels.append(norm(" ".join(self._label)))
            self._label = None
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "td", "tr"):
            self.text.append(" ")

    def handle_data(self, data):
        if self._title:
            self.title += data
            return
        if self._skip:
            return
        self.text.append(data)
        if self._a is not None:
            self._a[1].append(data)
        if self._label is not None:
            self._label.append(data)


def norm(s):
    """공백(줄바꿈 포함)을 한 칸으로."""
    return re.sub(r"\s+", " ", s or "").strip()


def _html(resp_or_html):
    if isinstance(resp_or_html, str):
        return resp_or_html
    return resp_or_html.content.decode(resp_or_html.charset or "utf-8")


def parse(resp_or_html):
    c = _Collector()
    c.feed(_html(resp_or_html))
    c.close()
    return c


def visible_text(resp_or_html):
    """화면에 보이는 글자(태그 제거, 공백 정규화)."""
    return norm(" ".join(parse(resp_or_html).text))


def page_title(resp_or_html):
    return norm(parse(resp_or_html).title)


def links(resp_or_html):
    """(보이는 글자, href) 목록 — 문서 순서."""
    return parse(resp_or_html).links


def link_texts(resp_or_html):
    return [t for t, _ in links(resp_or_html)]


def has_link(resp_or_html, text, href):
    return (text, href) in links(resp_or_html)


def is_subsequence(needles, haystack):
    """needles가 haystack 안에 같은 순서로 나오는가(사이에 다른 것이 끼어도 된다)."""
    it = iter(haystack)
    return all(any(n == h for h in it) for n in needles)


def order_of(texts, resp_or_html):
    """주어진 글자들이 화면에 처음 나오는 위치 순서대로 정렬한 목록(없는 것은 빠진다)."""
    body = visible_text(resp_or_html)
    found = [(body.find(t), t) for t in texts if body.find(t) >= 0]
    return [t for _, t in sorted(found)]


def images(resp_or_html):
    """(src, alt) 목록."""
    return parse(resp_or_html).imgs


def form_field_names(resp_or_html):
    return [name for _tag, typ, name, _v in parse(resp_or_html).fields
            if name and typ not in ("hidden", "submit")]


def has_csrf_token(resp_or_html):
    return any(name == "csrfmiddlewaretoken" for _t, _ty, name, _v in parse(resp_or_html).fields)


def labels(resp_or_html):
    return parse(resp_or_html).labels


def select_options(resp_or_html):
    return [o for o in parse(resp_or_html).options if o]


def no_raw_script(resp_or_html, payload="<script>"):
    """사용자가 넣은 스크립트 원문이 응답 본문에 그대로 없는가(이스케이프 형식은 보지 않는다)."""
    return payload.lower() not in _html(resp_or_html).lower()


def path_of(url):
    """절대 · 상대 URL에서 경로(+쿼리)만."""
    parts = urlsplit(url or "")
    return parts.path + (f"?{parts.query}" if parts.query else "")


def redirect_path(resp):
    return path_of(resp.get("Location", ""))


def api_json(resp):
    return json.loads(resp.content.decode("utf-8"))


# ── 보충(LOCATION · CONTACT): 줄 단위 글자, 순서 확인, 지도 영역 ────────────
_LINE_TAGS = {"br", "p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "tr", "address", "time",
              "ul", "ol", "table", "section", "header", "footer", "nav", "form", "label", "dl", "dt", "dd"}


class _ExtraCollector(HTMLParser):
    """줄바꿈이 보이는 글자 줄, 요소 id, script(src, 본문)를 모은다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks, self.ids, self.scripts = [], [], []
        self._skip = 0
        self._script = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "script":
            self._script = [a.get("src") or "", []]
        if tag in _SKIP and tag not in _VOID:
            self._skip += 1
        if tag in _LINE_TAGS:
            self.chunks.append("\n")

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append((self._script[0], "".join(self._script[1])))
            self._script = None
        if tag in _SKIP and self._skip:
            self._skip -= 1
        if tag in _LINE_TAGS:
            self.chunks.append("\n")

    def handle_data(self, data):
        if self._script is not None:
            self._script[1].append(data)
        if not self._skip:
            self.chunks.append(data)


def _extra(resp_or_html):
    c = _ExtraCollector()
    c.feed(_html(resp_or_html))
    c.close()
    return c


def visible_lines(resp_or_html):
    """화면에 보이는 글자를 줄(br · 블록 경계) 단위로. 각 줄은 공백 정규화, 빈 줄은 뺀다."""
    return [line for line in (norm(x) for x in "".join(_extra(resp_or_html).chunks).split("\n")) if line]


def tight_text(resp_or_html):
    """visible_text에서 구두점(: , ;) 앞의 공백만 없앤 글자 — 마크업 경계로 생긴 공백을 흡수한다."""
    return re.sub(r"\s+([:,;])", r"\1", visible_text(resp_or_html))


def texts_in_order(texts, resp_or_html):
    """texts가 화면 글자(tight_text)에 이 순서대로 나오는가(같은 글자가 여러 번 나와도 차례로 찾는다)."""
    body, pos = tight_text(resp_or_html), 0
    for t in texts:
        found = body.find(t, pos)
        if found < 0:
            return False
        pos = found + len(t)
    return True


def element_ids(resp_or_html):
    """문서에 있는 요소 id 목록(지도 영역처럼 화면 영역의 존재만 볼 때)."""
    return _extra(resp_or_html).ids


def script_srcs(resp_or_html):
    return [src for src, _body in _extra(resp_or_html).scripts if src]


def script_texts(resp_or_html):
    """인라인 script 본문(공백 정규화)."""
    return [norm(body) for src, body in _extra(resp_or_html).scripts if not src and body.strip()]


# ── 보충(SEC · API): sitemap 경로, API 항목 경로 ────────────
def sitemap_paths(resp):
    """sitemap.xml의 <loc> 값을 경로만으로(D-04: Factory 테스트는 호스트 · 포트를 보지 않는다)."""
    return [path_of(norm(u)) for u in re.findall(r"<loc>(.*?)</loc>", _html(resp), re.S)]


def api_item_paths(resp):
    """API 목록 응답 items의 meta.html_url을 경로만으로(문서 순서)."""
    return [path_of(item.get("meta", {}).get("html_url")) for item in api_json(resp).get("items", [])]


# ── 보충(HOME · PAGE): 업로드 이미지 ─────────────────────────
def media_images(resp_or_html):
    """src가 /media/ 아래인 img의 (경로, alt) 목록 — rendition 파일 이름과 크기는 보지 않는다([판])."""
    return [(path_of(src), alt) for src, alt in images(resp_or_html) if path_of(src).startswith("/media/")]


def media_image_alts(resp_or_html):
    return [alt for _src, alt in media_images(resp_or_html)]
