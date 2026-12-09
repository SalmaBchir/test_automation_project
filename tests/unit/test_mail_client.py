import imaplib
import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from utils.config import ImapSettings
from utils.mail_client import HttpMailbox, ImapMailbox, extract_reset_link

LINK = "http://app.test/reset-password/abc123?email=a%40b.com"


def test_extract_reset_link_from_text_and_html() -> None:
    assert extract_reset_link(f"Cliquez ici : {LINK} merci") == LINK
    assert extract_reset_link(f'<a href="{LINK}">reset</a>') == LINK


def test_extract_reset_link_fails_clearly_without_link() -> None:
    with pytest.raises(ValueError, match="No reset link"):
        extract_reset_link("Bonjour, rien à voir ici")


@pytest.fixture
def outbox_server() -> Iterator[str]:
    messages = [
        {"to": "a@b.com", "subject": "Bienvenue", "body": "pas de lien"},
        {"to": "a@b.com", "subject": "Réinitialisation de votre mot de passe", "body": LINK},
    ]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            payload = json.dumps(messages if "to=a%40b.com" in self.path else []).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_http_mailbox_returns_the_link_of_the_matching_subject(outbox_server: str) -> None:
    mailbox = HttpMailbox(outbox_server)
    assert mailbox.wait_for_reset_link("a@b.com", "mot de passe", timeout=3) == LINK


def test_http_mailbox_times_out_when_nothing_matches(outbox_server: str) -> None:
    mailbox = HttpMailbox(outbox_server)
    with pytest.raises(TimeoutError):
        mailbox.wait_for_reset_link("nobody@b.com", "mot de passe", timeout=0.6, interval=0.1)


def test_new_addresses_are_unique() -> None:
    mailbox = HttpMailbox("http://unused")
    assert mailbox.new_address() != mailbox.new_address()


class FakeImap:
    """Minimal stand-in for imaplib.IMAP4_SSL."""

    raw = (
        b"From: noreply@app.test\r\nTo: qa@example.com\r\nSubject: mot de passe\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\n" + f"Lien : {LINK}".encode()
    )

    def __init__(self, server: str) -> None:
        self.server = server

    def __enter__(self) -> "FakeImap":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def login(self, user: str, password: str) -> None:
        assert (user, password) == ("qa@example.com", "pw")

    def select(self, folder: str) -> tuple[str, list[bytes]]:
        return "OK", [b"1"]

    def search(self, charset: None, query: str) -> tuple[str, list[bytes]]:
        assert 'TO "qa+x@example.com"' in query
        return "OK", [b"7"]

    def fetch(self, number: bytes, parts: str) -> tuple[str, list[Any]]:
        return "OK", [(b"7 (RFC822 {n})", self.raw)]


def test_imap_mailbox_reads_the_link_from_the_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeImap)
    settings = ImapSettings("imap.test", "INBOX", "qa", "example.com", "qa@example.com", "pw")
    link = ImapMailbox(settings).wait_for_reset_link("qa+x@example.com", "mot de passe", timeout=2)
    assert link == LINK


def test_imap_addresses_use_plus_addressing() -> None:
    settings = ImapSettings("imap.test", "INBOX", "qa", "example.com", "qa@example.com", "pw")
    address = ImapMailbox(settings).new_address()
    assert address.startswith("qa+test")
    assert address.endswith("@example.com")
