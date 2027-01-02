from email.message import Message
from unittest.mock import patch

from core.mail_imports.mail_inbox import MailInbox

from core.mail_imports.use_cases.mail_import import (
    ErrorEmail,
    ValidatedEmail,
    assign_email_to_folder_uuid,
    get_date_from_message,
    validate_email,
)


def test_assign_emails_to_folder_uuid_works():
    assigned1 = assign_email_to_folder_uuid(
        ValidatedEmail(
            uid="test",
            sender="test",
            to="test",
            cc="test",
            bcc="test",
            date="test",
            subject="test",
            content="test",
            addresses=[],
        )
    )
    assert isinstance(assigned1, ValidatedEmail)
    assigned2 = assign_email_to_folder_uuid(ErrorEmail(uid="test", error="test"))
    assert isinstance(assigned2, ErrorEmail)


def test_get_date_from_message_parses_rfc2822_date():
    message = Message()
    message["Date"] = "Sun, 23 Aug 2026 12:39:32 +0200"

    date = get_date_from_message(message)

    assert date == "2026-08-23 12:39:32+02:00"


def test_get_date_from_message_parses_encoded_quoted_date():
    message = Message()
    message["Date"] = "=?UTF-8?Q?=E2=80=9CSun,_23_Aug_2026_12:39:32_+0200=E2=80=9D?="

    date = get_date_from_message(message)

    assert date == "2026-08-23 12:39:32+02:00"


def test_import_ignores_flags_before_message():
    body = b"Subject: Test\r\n\r\nHello"
    with patch("core.mail_imports.mail_inbox.IMAP4_SSL") as imap:
        imap.return_value.uid.side_effect = [
            ("OK", [b"42"]),
            ("OK", [b"1 (UID 42 FLAGS ())", (b"1 (UID 42 RFC822 {22}", body), b")"]),
        ]
        raw = MailInbox().get_raw_email()

    assert raw is not None
    email = validate_email(raw)
    assert isinstance(email, ValidatedEmail)
    assert email.uid == "42"
    assert email.content == "Hello"


def test_incomplete_fetch_skips_to_next_message():
    with patch("core.mail_imports.mail_inbox.IMAP4_SSL") as imap:
        imap.return_value.uid.side_effect = [
            ("OK", [b"42 43"]),
            ("OK", [b"1 (UID 42 FLAGS ())"]),
            ("OK", [(b"2 (UID 43 RFC822 {13}", b"Subject: Test"), b")"]),
        ]
        raw = MailInbox().get_raw_email()

    assert raw is not None
    assert raw.uid == "43"
