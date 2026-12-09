"""Small stand-in for the retired system under test.

It reproduces the registration, onboarding, login, password-reset and subscription flows
(same URLs, form fields, CSS classes and French messages) so the UI suite can run anywhere.
It is a test double: in-memory data, no persistence, not meant for production use.
"""

from demo_app.app import DEFECTS, create_app

__all__ = ["DEFECTS", "create_app"]
