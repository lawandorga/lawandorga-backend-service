import logging
from imaplib import IMAP4_SSL
from typing import Protocol, Sequence

from django.conf import settings
from pydantic import BaseModel

logger = logging.getLogger("django")


class UidEmail(Protocol):
    uid: str


class RawEmail(BaseModel):
    uid: str
    data: bytes


class MailInbox:
    def __init__(self) -> None:
        self.mailbox = IMAP4_SSL(
            host=settings.MI_EMAIL_HOST, port=settings.MI_EMAIL_PORT
        )
        self.seen: set[str] = set()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            self.mailbox.close()
            self.mailbox.logout()
        except Exception:
            pass
        if "[UNAVAILABLE]" in str(exc_val):
            logger.warning("mailbox unavailable but ignoring the error")
            return True

    def login(self):
        self.mailbox.login(settings.MI_EMAIL_USER, settings.MI_EMAIL_PASSWORD)
        self.mailbox.select("INBOX")

    def _fetch_email(self, uid: str) -> RawEmail | None:
        status, data = self.mailbox.uid("FETCH", uid, "(RFC822)")
        if status == "OK":
            for item in data:
                if isinstance(item, tuple) and isinstance(item[1], bytes):
                    return RawEmail(uid=uid, data=item[1])
        logger.warning("No message returned for mail UID %s", uid)
        return None

    def get_raw_emails(self) -> list[RawEmail]:
        _, [uids] = self.mailbox.uid("SEARCH", "", "ALL")
        emails = []
        for uid in uids.decode("ascii").split():
            if email := self._fetch_email(uid):
                emails.append(email)
        return emails

    def get_raw_email(self) -> RawEmail | None:
        _, [uids] = self.mailbox.uid("SEARCH", "", "ALL")
        if not uids:
            return None
        for uid in uids.decode("ascii").split():
            if uid in self.seen:
                continue
            self.seen.add(uid)
            if email := self._fetch_email(uid):
                return email
        return None

    def delete_emails(self, emails: Sequence[UidEmail]):
        for email in emails:
            try:
                self.mailbox.uid("STORE", email.uid, "+FLAGS", "\\Deleted")
            except IMAP4_SSL.error as e:
                logger.warning(f"error deleting email {email.uid}: {e}")
        self.mailbox.expunge()

    def mark_emails_as_error(self, emails: Sequence[UidEmail]):
        for email in emails:
            self.mailbox.uid("COPY", email.uid, "Errors")
            self.mailbox.uid("STORE", email.uid, "+FLAGS", "\\Deleted")

    def mark_emails_as_not_assignable(self, emails: Sequence[UidEmail]):
        for email in emails:
            self.mailbox.uid("COPY", email.uid, "Unassigned")
            self.mailbox.uid("STORE", email.uid, "+FLAGS", "\\Deleted")
