"""CONTACT — 문의 폼 · 제출 · 감사 화면 (notes/FEATURE_CHECKLIST.md 7절).

판 중립: 감사 화면은 리다이렉트로 바뀔 수 있어(체크리스트 F-CONTACT-002 비고) follow=True로 최종 화면만 본다.
오류 문구(Django 번역문, 의심 Q-09)와 HTML 속성(required, maxlength, aria)은 보지 않는다.
저장 여부는 FormSubmission 행 수(DB 행 수), 메일은 mail.outbox의 개수와 받는 사람만 본다.
"""
from django.core import mail
from django.test import tag

from . import legacy as L
from .checks import (form_field_names, has_csrf_token, is_subsequence, labels, parse, visible_text)
from .factories import submission_count
from .fixtures import SiteTestCase, csrf_client

FIELD_NAMES = [name for _label, name, *_rest in L.FORM_FIELDS]
FIELD_LABELS = [label for label, *_rest in L.FORM_FIELDS]


def _post(**changes):
    """유효한 제출값에서 일부만 바꾼 POST 데이터. 값이 None이면 그 필드를 뺀다."""
    data = dict(L.FORM_VALID_POST)
    for k, v in changes.items():
        if v is None:
            data.pop(k, None)
        else:
            data[k] = v
    return data


class ContactTests(SiteTestCase):

    def form_url(self):
        return self.url(self.site.form)

    # 기능: 문의 화면에 안내 문단과 필수 필드 5개의 폼이 보인다 · F-CONTACT-001 · T-CONTACT-001-FUNC-001~005
    @tag("F-CONTACT-001")
    def test_form_page_shows_fields(self):
        r = self.get(self.form_url())                                         # Given: 표준 트리 / When: 문의 화면
        self.assertEqual(r.status_code, 200)
        doc = parse(r)
        with self.subTest(tid="T-CONTACT-001-FUNC-001"):                     # 정: 안내 문단
            self.assertIn(visible_text(L.FORM["body_html"]), visible_text(r))
        with self.subTest(tid="T-CONTACT-001-FUNC-002"):                     # 정: POST 폼과 CSRF 토큰
            self.assertTrue(any(f.get("method", "").lower() == "post" for f in doc.forms), doc.forms)
            self.assertTrue(has_csrf_token(r))
        with self.subTest(tid="T-CONTACT-001-FUNC-003"):                     # 정: 필드 name 5개, 이 순서
            self.assertTrue(is_subsequence(FIELD_NAMES, form_field_names(r)), form_field_names(r))
        with self.subTest(tid="T-CONTACT-001-FUNC-004"):                     # 정: 라벨 5개(끝의 「:」는 판 차이로 보고 뺀다), 전부 필수 *
            found = [lbl.rstrip(":").strip() for lbl in labels(r)]
            self.assertTrue(is_subsequence(FIELD_LABELS, found), found)
            self.assertEqual(visible_text(r).count("*"), len(FIELD_LABELS))
        with self.subTest(tid="T-CONTACT-001-FUNC-005"):                     # 정: 이메일 기본값, Purpose 선택지(빈 선택지 없음), Body 도움말
            values = {name: value for _t, _ty, name, value in doc.fields}
            self.assertEqual(values.get("your_email"), "you@example.com")
            self.assertEqual(doc.options, ["Comment", "Question", "Feedback"])
            self.assertIn("What's on your mind?", visible_text(r))

    # 기능: 문의를 보내면 감사 화면이 뜨고, 문의가 저장되고, 메일이 나간다 · F-CONTACT-002 · T-CONTACT-002-FUNC-001~002
    @tag("F-CONTACT-002")
    def test_valid_submission(self):
        cases = [  # (tid, POST 데이터)
            ("T-CONTACT-002-FUNC-001", _post()),                   # 정: 유효한 5개 필드
            ("T-CONTACT-002-FUNC-002", _post(subject="s" * 255)),  # 경: subject 255자(상한) → 성공
        ]
        for tid, data in cases:
            with self.subTest(tid=tid):
                rows, sent = submission_count(self.site.form), len(mail.outbox)   # Given: 앞 행이 누적되므로 차이로 본다
                r = self.client.post(self.form_url(), data, follow=True)            # When: 제출
                self.assertEqual(r.status_code, 200)
                text = visible_text(r)
                for piece in L.FORM_THANKS_TEXTS:                                   # Then: 감사 문구
                    self.assertIn(piece, text)
                self.assertEqual(submission_count(self.site.form), rows + 1)        #       저장 +1
                self.assertEqual(len(mail.outbox), sent + 1)                        #       메일 1통
                self.assertEqual(mail.outbox[-1].to, [L.FORM["to_address"]])        #       받는 사람

    # 기능: 잘못된 문의는 저장되지 않고 폼이 다시 나온다 · F-CONTACT-003 · T-CONTACT-003-FUNC-001~005
    @tag("F-CONTACT-003")
    def test_invalid_submission_is_not_saved(self):
        cases = [  # (tid, POST 데이터)
            ("T-CONTACT-003-FUNC-001", {}),                                  # 누: 전부 빈 제출
            ("T-CONTACT-003-FUNC-002", _post(body=None)),                    # 누: 필수 필드 하나 누락
            ("T-CONTACT-003-FUNC-003", _post(your_email="not-an-email")),   # 비: 이메일 형식 아님
            ("T-CONTACT-003-FUNC-004", _post(purpose="Spam")),               # 비: 선택지 밖 값
            ("T-CONTACT-003-FUNC-005", _post(subject="s" * 256)),            # 경: subject 256자(상한 + 1)
        ]
        for tid, data in cases:
            with self.subTest(tid=tid):
                rows, sent = submission_count(self.site.form), len(mail.outbox)
                r = self.client.post(self.form_url(), data, follow=True)            # When: 잘못된 제출
                self.assertEqual(r.status_code, 200)
                text = visible_text(r)
                for piece in L.FORM_THANKS_TEXTS:                                   # Then: 감사 문구 없음
                    self.assertNotIn(piece, text)
                self.assertTrue(is_subsequence(FIELD_NAMES, form_field_names(r)))  #       폼이 다시 나온다
                self.assertEqual(submission_count(self.site.form), rows)            #       저장 +0
                self.assertEqual(len(mail.outbox), sent)                            #       메일 없음

    # 기능: CSRF 토큰 없이 보낸 문의는 거절된다 · F-CONTACT-004 · T-CONTACT-004-FUNC-001
    @tag("F-CONTACT-004")
    def test_post_without_csrf_is_rejected(self):
        with self.subTest(tid="T-CONTACT-004-FUNC-001"):                     # 권: CSRF 토큰 없음
            client = csrf_client()                                           # Given: CSRF 검사를 켠 클라이언트
            r = client.post(self.form_url(), _post())                        # When: 토큰 없이 유효한 값 제출
            self.assertEqual(r.status_code, 403)                             # Then: 403
            self.assertEqual(submission_count(self.site.form), 0)            #       저장 +0
            self.assertEqual(len(mail.outbox), 0)                            #       메일 없음
