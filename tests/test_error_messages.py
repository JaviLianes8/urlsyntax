"""The exact message of every reason, and how the error behaves as a value.

The table is hand-written: it is the wording users see, so a change must be deliberate.
"""

from __future__ import annotations

import copy
import pickle
from typing import get_args

import pytest

from urlsyntax import InvalidURLError, Reason

MESSAGES: dict[str, str] = {
    "empty": "the URL is empty",
    "illegal-character": "the URL contains a character that is not allowed in a URI",
    "bad-percent-escape": "a '%' is not followed by two hexadecimal digits",
    "unsupported-scheme": "the scheme is not http or https",
    "missing-authority": "the URL has no '//' authority",
    "bad-userinfo": "the userinfo contains a character it may not contain",
    "userinfo-not-allowed": "the URL carries userinfo, which was not allowed",
    "empty-host": "the host is empty",
    "bad-host": "the host contains a character it may not contain",
    "bad-ipv6": "the bracketed host is not a valid IPv6 address",
    "unsupported-ip-literal": "IPvFuture literals cannot be used in http or https URLs",
    "host-escape": "a percent escape in the host does not stand for a letter, digit, '-', '.', "
    "'_' or '~'",
    "ambiguous-ipv4": "the host ends in a number but is not a dotted-decimal IPv4 address",
    "bad-port": "the port is not a decimal number",
    "port-out-of-range": "the port is above 65535",
    "bad-path": "the path contains a character it may not contain",
    "bad-query": "the query contains a character it may not contain",
    "bad-fragment": "the fragment contains a character it may not contain",
}


def test_every_reason_has_its_exact_message() -> None:
    assert list(MESSAGES) == list(get_args(Reason))
    for reason, message in MESSAGES.items():
        error = InvalidURLError(reason)  # type: ignore[arg-type]
        assert str(error) == f"{message} ({reason})"
        assert error.args == (f"{message} ({reason})",)
        assert error.reason == reason


class _Custom(InvalidURLError):
    pass


@pytest.mark.parametrize("kind", [InvalidURLError, _Custom])
def test_errors_keep_type_reason_and_message_through_copies(kind: type[InvalidURLError]) -> None:
    for reason in MESSAGES:
        error = kind(reason)  # type: ignore[arg-type]
        twins = [pickle.loads(pickle.dumps(error, p)) for p in range(pickle.HIGHEST_PROTOCOL + 1)]
        for twin in [*twins, copy.copy(error), copy.deepcopy(error)]:
            assert type(twin) is kind
            assert (twin.reason, str(twin), twin.args) == (error.reason, str(error), error.args)
