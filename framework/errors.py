"""Exceptions raised by the framework.

Everything derives from :class:`FrameworkError`, so a caller can tell "the framework or the
environment is broken" apart from "the application under test misbehaves" (an ``AssertionError``).
"""

from __future__ import annotations


class FrameworkError(Exception):
    """Base class of every error raised on purpose by the framework."""


class ConfigError(FrameworkError, ValueError):
    """The environment holds a missing or invalid setting."""


class SetupError(FrameworkError):
    """A precondition of a test could not be created.

    Raised from fixtures, so pytest reports an *error* and not a *failure*: the test never ran,
    which says nothing about the behaviour it is meant to check.
    """


class SystemUnderTestUnavailableError(FrameworkError):
    """The application under test does not answer, so running the browser tests is pointless."""
