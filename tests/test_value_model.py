"""Family contracts: HttpURL value semantics per field, the flag domain, the base check."""

from __future__ import annotations

import copy
import dataclasses
import math
import pickle
from decimal import Decimal
from fractions import Fraction

import pytest
from _stdin_oracle import TEXT_TOKENS

from urlsyntax import HttpURL, InvalidURLError, is_valid_http_url, parse_http_url, resolve

BASE = HttpURL("http", "u", "a", "name", 8080, "/p", "q", "f")
OTHER: dict[str, object] = {
    "scheme": "https",
    "userinfo": None,
    "host": "b",
    "host_kind": "ipv6",
    "port": None,
    "path": "/r",
    "query": None,
    "fragment": None,
}


def test_the_value_model_lists_every_field() -> None:
    assert [field.name for field in dataclasses.fields(HttpURL)] == list(OTHER)


@pytest.mark.parametrize("name", list(OTHER))
@pytest.mark.parametrize("replacement", ["other", ""], ids=["other", "empty"])
def test_each_field_takes_part_in_equality_and_copies(name: str, replacement: str) -> None:
    for value in (OTHER[name], replacement, 0):
        changed = dataclasses.replace(BASE, **{name: value})  # type: ignore[arg-type]
        assert getattr(changed, name) == value
        assert changed != BASE
        assert (changed == BASE) is False
        assert f"{name}={value!r}" in repr(changed)
        for twin in (
            pickle.loads(pickle.dumps(changed, protocol))
            for protocol in range(pickle.HIGHEST_PROTOCOL + 1)
        ):
            assert twin == changed and hash(twin) == hash(changed) and twin != BASE
        for twin in (copy.copy(changed), copy.deepcopy(changed)):
            assert twin == changed and twin != BASE
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(changed, name, getattr(BASE, name))


class _BoolRaises:
    def __init__(self, error: BaseException) -> None:
        self.error = error

    def __bool__(self) -> bool:
        raise self.error


class _LenOnly:
    def __init__(self, size: int) -> None:
        self.size = size

    def __len__(self) -> int:
        return self.size


class _BadBool:
    def __bool__(self) -> bool:
        return 1  # type: ignore[return-value]


FLAGS: list[object] = [
    True,
    False,
    1,
    0,
    2,
    -1,
    0.0,
    -0.0,
    1.5,
    math.nan,
    math.inf,
    -math.inf,
    "",
    "x",
    "False",
    b"",
    b"x",
    None,
    [],
    [0],
    (),
    {},
    Decimal(0),
    Decimal("-0"),
    Decimal(1),
    Fraction(0),
    Fraction(1, 3),
    _LenOnly(0),
    _LenOnly(3),
    object(),
]
ERRORS: list[BaseException] = [
    ValueError("v"),
    TypeError("t"),
    RuntimeError("r"),
    ZeroDivisionError("z"),
    InvalidURLError("empty"),
    LookupError("l"),
    ArithmeticError("a"),
]
FLAG_URLS = ["http://u@a/", "http://@a/", "http://a/", "ftp://u@a/", "", "http://%zz/", None, 3]


@pytest.mark.parametrize("flag", FLAGS, ids=repr)
def test_allow_userinfo_is_read_by_truth_value(flag: object) -> None:
    allow = bool(flag)
    for url in FLAG_URLS:
        if not isinstance(url, str):
            assert is_valid_http_url(url, allow_userinfo=flag) is False  # type: ignore[arg-type]
            continue
        expected = is_valid_http_url(url, allow_userinfo=allow)
        assert is_valid_http_url(url, allow_userinfo=flag) is expected  # type: ignore[arg-type]
        try:
            want: object = parse_http_url(url, allow_userinfo=allow)
        except InvalidURLError as error:
            want = error.reason
        try:
            got: object = parse_http_url(url, allow_userinfo=flag)  # type: ignore[arg-type]
        except InvalidURLError as error:
            got = error.reason
        assert got == want, url


@pytest.mark.parametrize("error", [*ERRORS, None], ids=repr)
def test_allow_userinfo_is_read_once_before_the_value(error: BaseException | None) -> None:
    flag: object = _BadBool() if error is None else _BoolRaises(error)
    expected = TypeError if error is None else type(error)
    for url in FLAG_URLS:
        with pytest.raises(expected):
            parse_http_url(url, allow_userinfo=flag)  # type: ignore[arg-type]
        with pytest.raises(expected):
            is_valid_http_url(url, allow_userinfo=flag)  # type: ignore[arg-type]


BASE_CANDIDATES = [*TEXT_TOKENS, "", "http://", "http:/a", "//a/", "a"]
REFERENCES = ["", "g", "/g", "?q", "#f", "//b/", "http://ok/", "HTTPS://ok/x", "%zz", "ftp://x/"]


def test_every_invalid_base_is_refused_for_every_kind_of_reference() -> None:
    invalid = [base for base in BASE_CANDIDATES if not is_valid_http_url(base)]
    assert len(invalid) >= 15
    for base in invalid:
        with pytest.raises(InvalidURLError) as parsed:
            parse_http_url(base)
        for reference in REFERENCES:
            with pytest.raises(InvalidURLError) as caught:
                resolve(base, reference)
            # The base is checked first, so its own reason is reported.
            assert caught.value.reason == parsed.value.reason, (base, reference)
