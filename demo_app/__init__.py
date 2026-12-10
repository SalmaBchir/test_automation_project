"""Small stand-in for the retired system under test.

It reproduces the registration, onboarding, login, password-reset and subscription flows
(same URLs, form fields, CSS classes and French messages) so the UI suite can run anywhere, and
adds a small JSON API (``/api/v1``) with an OpenAPI contract for the API tests.
It is a test double: in-memory data, no persistence, not meant for production use.
"""

from demo_app.app import create_app
from demo_app.domain import ALL_DEFECTS, API_DEFECTS, CROSS_CHANNEL_DEFECTS, DEFECTS

__all__ = ["ALL_DEFECTS", "API_DEFECTS", "CROSS_CHANNEL_DEFECTS", "DEFECTS", "create_app"]
