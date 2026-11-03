"""The one boundary where caller-supplied strings become exact ``str`` values."""

from __future__ import annotations

from typing import cast


def exact_text(value: object) -> str | None:
    """Return the stored contents of a ``str`` or ``str`` subclass, else None.

    The type is read from ``type(value)``, so an object that only claims to be a
    string through ``__class__`` is not one. The contents are copied with
    ``str.__str__``, so no method a subclass overrides is ever called afterwards.
    """
    if not issubclass(type(value), str):
        return None
    return str.__str__(cast(str, value))
