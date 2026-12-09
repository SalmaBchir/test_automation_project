class BaseMessages:
    """Base class for message catalogs (one subclass per page)."""

    @classmethod
    def get_message_type(cls, message: str) -> str:
        """Return the constant name whose value equals ``message``."""
        for name, value in vars(cls).items():
            if isinstance(value, str) and value == message and not name.startswith("_"):
                return name
        return "UNKNOWN USE CASE"
