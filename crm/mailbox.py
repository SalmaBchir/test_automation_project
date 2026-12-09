"""Read password-reset e-mails, either from a real IMAP mailbox or from the demo app's outbox."""

from __future__ import annotations

import email
import email.policy
import imaplib
import json
import logging
import re
import time
import urllib.parse
import urllib.request
import uuid
from typing import Protocol

from crm.data import DataFactory
from framework.config import ImapSettings, Settings
from framework.errors import ConfigError

logger = logging.getLogger(__name__)

_RESET_LINK = re.compile(r'https?://[^\s<>"]+reset[^\s<>"]+')


def extract_reset_link(body: str) -> str:
    """Return the first password-reset URL found in an e-mail body."""
    match = _RESET_LINK.search(body)
    if not match:
        raise ValueError("No reset link found in the e-mail body")
    return match.group(0)


class Mailbox(Protocol):
    """What the tests need from a mailbox, whatever its backend."""

    def new_address(self) -> str:
        """Return a fresh, unique address whose mail ends up in this mailbox."""
        ...

    def wait_for_reset_link(
        self, address: str, subject_keyword: str, timeout: float = 60, interval: float = 2
    ) -> str:
        """Wait for a reset e-mail sent to ``address`` and return the link it contains."""
        ...


class HttpMailbox:
    """Reads the outbox exposed by the bundled demo app (``/_dev/mailbox``)."""

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url

    def new_address(self) -> str:
        """Return a fresh, unique address (the demo outbox accepts any)."""
        return DataFactory.valid_email("reset")

    def _fetch(self, address: str) -> list[dict[str, str]]:
        query = urllib.parse.urlencode({"to": address})
        url = f"{self._base_url}/_dev/mailbox?{query}"
        if not url.startswith(("http://", "https://")):
            raise ConfigError(f"Refusing to open non-HTTP URL {url!r}")
        with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310  # nosec B310
            messages: list[dict[str, str]] = json.load(response)
        return messages

    def wait_for_reset_link(
        self, address: str, subject_keyword: str, timeout: float = 60, interval: float = 0.5
    ) -> str:
        """Poll the demo app's outbox until a reset e-mail arrives and return its link."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for message in reversed(self._fetch(address)):
                if subject_keyword.lower() in message["subject"].lower():
                    return extract_reset_link(message["body"])
            time.sleep(interval)
        raise TimeoutError(f"No reset e-mail for {address} within {timeout} seconds")


class ImapMailbox:
    """Reads a real mailbox over IMAP. Uses plus-addressing to isolate each test."""

    def __init__(self, settings: ImapSettings) -> None:
        self._settings = settings

    def new_address(self) -> str:
        """Return a unique plus-address of the test mailbox."""
        s = self._settings
        return f"{s.address_prefix}+test{uuid.uuid4().hex[:10]}@{s.address_domain}"

    @staticmethod
    def _body_of(raw_message: bytes) -> str:
        message = email.message_from_bytes(raw_message, policy=email.policy.default)
        part = message.get_body(preferencelist=("plain", "html"))
        return str(part.get_content()) if part is not None else ""

    def wait_for_reset_link(
        self, address: str, subject_keyword: str, timeout: float = 60, interval: float = 5
    ) -> str:
        """Poll the IMAP mailbox for an unseen reset e-mail and return its link."""
        s = self._settings
        query = f'(UNSEEN SUBJECT "{subject_keyword}" TO "{address}")'
        deadline = time.monotonic() + timeout
        try:
            with imaplib.IMAP4_SSL(s.server) as mail:
                mail.login(s.user, s.password)
                logger.info("Connected to the IMAP server, waiting for the e-mail to %s", address)
                while time.monotonic() < deadline:
                    status, _ = mail.select(s.folder)
                    if status != "OK":
                        raise ConnectionError(f"Cannot select IMAP folder {s.folder!r}")
                    status, found = mail.search(None, query)
                    if status == "OK" and found[0]:
                        latest = found[0].split()[-1]
                        status, data = mail.fetch(latest, "(RFC822)")
                        if status == "OK" and isinstance(data[0], tuple):
                            body = self._body_of(data[0][1])
                            if body:
                                return extract_reset_link(body)
                    time.sleep(interval)
        except imaplib.IMAP4.error as exc:
            raise ConnectionError(f"IMAP server error: {exc}") from exc
        raise TimeoutError(f"No reset e-mail for {address} within {timeout} seconds")


def build_mailbox(settings: Settings) -> Mailbox:
    """Create the mailbox selected by ``MAILBOX_BACKEND``."""
    if settings.mailbox_backend == "imap":
        return ImapMailbox(settings.require_imap())
    return HttpMailbox(settings.base_url)
