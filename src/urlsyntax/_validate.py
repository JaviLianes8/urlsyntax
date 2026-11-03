"""Syntax-only validation of http and https URLs."""

from __future__ import annotations

from ._errors import InvalidURLError
from ._parse import parse_http_url
from ._text import exact_text


def is_valid_http_url(value: object, *, allow_userinfo: bool = True) -> bool:
    """Return whether ``value`` is a valid http or https URL string.

    Applies exactly the rules of ``parse_http_url``: no name resolution, no network.
    Anything that is not a ``str`` gives False.

    >>> is_valid_http_url("https://example.com/")
    True
    >>> is_valid_http_url(None)
    False
    """
    refuse_userinfo = not allow_userinfo
    text = exact_text(value)
    if text is None:
        return False
    try:
        parse_http_url(text, allow_userinfo=not refuse_userinfo)
    except InvalidURLError:
        return False
    return True
