"""Every public entry point reads the stored text of a str subclass and nothing else."""

from __future__ import annotations

import dataclasses
import io
import itertools
from collections.abc import Callable
from functools import partial

import pytest
from _poison import LIE, POISON_TYPES, POISONED, ClaimsToBeStr
from _stdin_oracle import TEXT_TOKENS

from urlsyntax import (
    HttpURL,
    InvalidURLError,
    is_valid_http_url,
    normalize,
    parse_http_url,
    resolve,
)
from urlsyntax._cli import main

URLS = [*TEXT_TOKENS, "", LIE, "http://u:p@[::1]:8080/a/./b/../c?q=%41#f", "https://x:443"]
REFERENCES = [
    "",
    "g",
    "../g/./h",
    "?q",
    "#f",
    "//b/c",
    "http://x/",
    "%zz",
    ":x",
    "./:x",
    "mailto:x",
]
BASES = ["http://a/b/c?d#e", "HTTP://A:80", "https://u@[::1]/", "ftp://a/", "http://a/%zz", ""]

Outcome = tuple[str, object]


def _outcome(call: Callable[[], object]) -> Outcome:
    try:
        result = call()
    except InvalidURLError as error:
        return "InvalidURLError", (error.reason, str(error))
    except TypeError as error:
        return "TypeError", str(error)
    if isinstance(result, HttpURL):
        values = [getattr(result, field.name) for field in dataclasses.fields(result)]
        assert all(type(value) in (str, int, type(None)) for value in values)
        return "HttpURL", tuple(values)
    assert type(result) in (str, bool)
    return type(result).__name__, result


def test_the_poison_covers_every_string_method() -> None:
    assert {"__eq__", "__hash__", "__len__", "__iter__", "__getitem__", "__str__"} <= set(POISONED)
    assert {"lower", "startswith", "partition", "rpartition", "find", "isdigit"} <= set(POISONED)
    assert len(POISONED) > 60


@pytest.mark.parametrize("poison", POISON_TYPES, ids=lambda t: t.__name__)
@pytest.mark.parametrize("allow", [True, False])
def test_parsers_see_only_the_stored_text(poison: type[str], allow: bool) -> None:
    for url in URLS:
        for operation in (
            lambda v: parse_http_url(v, allow_userinfo=allow),
            lambda v: is_valid_http_url(v, allow_userinfo=allow),
            normalize,
        ):
            expected = _outcome(partial(operation, url))
            assert _outcome(partial(operation, poison(url))) == expected, url


@pytest.mark.parametrize("poison", POISON_TYPES, ids=lambda t: t.__name__)
def test_resolve_sees_only_the_stored_text_of_both_arguments(poison: type[str]) -> None:
    for base, reference in itertools.product(BASES + URLS[:8], REFERENCES):
        expected = _outcome(partial(resolve, base, reference))
        for pair in (
            (poison(base), reference),
            (base, poison(reference)),
            (poison(base), poison(reference)),
        ):
            assert _outcome(partial(resolve, *pair)) == expected, (base, reference)


def _cli(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(argv, io.BytesIO(b"http://stdin/\n"), out, err)
    return code, out.getvalue(), err.getvalue()


@pytest.mark.parametrize("poison", POISON_TYPES, ids=lambda t: t.__name__)
def test_the_command_line_sees_only_the_stored_text(poison: type[str]) -> None:
    for flags in ([], ["--check"], ["--no-userinfo"], ["--check", "--no-userinfo"]):
        for start in range(0, len(URLS), 5):
            chunk = URLS[start : start + 5]
            argv = [*flags, "--", *chunk]
            expected = _cli(argv)
            assert _cli([poison(item) for item in argv]) == expected, argv


@pytest.mark.parametrize(
    "call",
    [
        parse_http_url,
        normalize,
        lambda v: resolve(v, ""),
        lambda v: resolve("http://a/", v),
    ],
)
def test_objects_that_only_claim_to_be_str_are_refused_without_their_name(
    call: Callable[[object], object],
) -> None:
    with pytest.raises(TypeError) as caught:
        call(ClaimsToBeStr())
    assert "ClaimsToBeStr" not in str(caught.value)
    assert str(caught.value) in ("value must be str", "base and reference must be str")


def test_validator_and_command_line_refuse_objects_that_claim_to_be_str() -> None:
    fake = ClaimsToBeStr()
    assert isinstance(fake, str)
    assert is_valid_http_url(fake) is False
    with pytest.raises(TypeError, match=r"^argv items must be str$"):
        main([fake], io.BytesIO(b""), io.StringIO(), io.StringIO())
