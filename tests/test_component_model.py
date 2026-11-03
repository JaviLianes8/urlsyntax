"""Differential contracts over every combination of present, empty and absent components.

The expected values come from a small model written here from the documented rules
(HttpURL docstring, normalize docstring, GUIDE); it shares no code with the parser.
"""

from __future__ import annotations

import io
import itertools
from typing import NamedTuple

import pytest

from urlsyntax import InvalidURLError, is_valid_http_url, normalize, parse_http_url, resolve
from urlsyntax._cli import main

SCHEMES = ["http", "HTTPS"]
USERINFOS = [None, "", "u", "U:P%41"]
HOSTS = [("Ex.COM", "ex.com", "name"), ("[::1]", "::1", "ipv6"), ("10.0.0.1", "10.0.0.1", "ipv4")]
PORTS = [None, "", "0", "80", "443", "080", "00443", "8080", "65535"]
PATHS = ["", "/", "/A/./b/../c", "/%7e%2f"]
QUERIES = [None, "", "Q=%2f"]
FRAGMENTS = [None, "", "F%3f"]
DEFAULT = {"http": 80, "https": 443}


class Case(NamedTuple):
    text: str
    fields: tuple[object, ...]
    normal: str


def _model(
    scheme: str,
    userinfo: str | None,
    host: tuple[str, str, str],
    port: str | None,
    path: str,
    query: str | None,
    fragment: str | None,
) -> Case:
    text = scheme + "://" + ("" if userinfo is None else userinfo + "@") + host[0]
    text += ("" if port is None else ":" + port) + path
    text += ("" if query is None else "?" + query) + ("" if fragment is None else "#" + fragment)
    lower = scheme.lower()
    number = None if not port else int(port)
    number = None if number == DEFAULT[lower] else number
    upper = {"%7e": "~", "%2f": "%2F", "%41": "A", "%3f": "%3F"}

    def fix(part: str | None) -> str | None:
        if part is None:
            return None
        for escape, normal in upper.items():
            part = part.replace(escape, normal)
        return part

    norm_path = {"": "/", "/": "/", "/A/./b/../c": "/A/c", "/%7e%2f": "/~%2F"}[path]
    fields = (lower, fix(userinfo), host[1], host[2], number, norm_path, fix(query), fix(fragment))
    shown = f"[{host[1]}]" if host[2] == "ipv6" else host[1]
    normal = lower + "://" + ("" if userinfo is None else f"{fix(userinfo)}@") + shown
    normal += ("" if number is None else f":{number}") + norm_path
    normal += "" if query is None else f"?{fix(query)}"
    normal += "" if fragment is None else f"#{fix(fragment)}"
    return Case(text, fields, normal)


CASES = [
    _model(*combo)
    for combo in itertools.product(SCHEMES, USERINFOS, HOSTS, PORTS, PATHS, QUERIES, FRAGMENTS)
]


def _cli(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(argv, io.BytesIO(b""), out, err)
    return code, out.getvalue(), err.getvalue()


def test_every_component_combination_parses_to_the_model() -> None:
    assert len(CASES) > 5000
    for case in CASES:
        url = parse_http_url(case.text)
        assert tuple(vars(url).values()) == case.fields, case.text
        assert str(url) == normalize(case.text) == case.normal, case.text
        assert is_valid_http_url(case.text)
        # Resolving the empty reference recomposes the input without its fragment.
        assert resolve(case.text, "") == case.text.partition("#")[0], case.text


def test_userinfo_presence_alone_decides_the_refusal() -> None:
    for case in CASES:
        has_userinfo = case.fields[1] is not None
        assert is_valid_http_url(case.text, allow_userinfo=False) is not has_userinfo
        if has_userinfo:
            with pytest.raises(InvalidURLError) as caught:
                parse_http_url(case.text, allow_userinfo=False)
            assert caught.value.reason == "userinfo-not-allowed"
        else:
            assert str(parse_http_url(case.text, allow_userinfo=False)) == case.normal


def test_the_command_line_prints_the_model_for_every_combination() -> None:
    for start in range(0, len(CASES), 400):
        batch = CASES[start : start + 400]
        texts = [case.text for case in batch]
        expected_out = "".join(case.normal + "\n" for case in batch)
        assert _cli(["--", *texts]) == (0, expected_out, "")
        assert _cli(["--check", "--", *texts]) == (0, "", "")
        refused = [case for case in batch if case.fields[1] is not None]
        kept = "".join(case.normal + "\n" for case in batch if case.fields[1] is None)
        assert _cli(["--no-userinfo", "--", *texts]) == (
            1 if refused else 0,
            kept,
            "invalid (userinfo-not-allowed)\n" * len(refused),
        )
