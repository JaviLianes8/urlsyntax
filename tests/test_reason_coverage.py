"""Every refusal in the package is reached, and each one agrees with the RFC 3986 grammar.

The raise sites are read from the source, so a new rule without a probe here fails at once.
The probes are hand-written; the grammar check reuses the independent oracle of
test_grammar_oracle.py with its own seed.
"""

from __future__ import annotations

import ast
import random
import traceback
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import get_args

from test_grammar_oracle import ORACLE, STRICTER, _url

import urlsyntax
from urlsyntax import InvalidURLError, Reason, parse_http_url, resolve

PACKAGE = Path(urlsyntax.__file__).resolve().parent


def _raise_sites() -> dict[tuple[str, int], str]:
    sites: dict[tuple[str, int], str] = {}
    for path in sorted(PACKAGE.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Raise):
                continue
            call = node.exc
            if (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "InvalidURLError"
            ):
                argument = call.args[0]
                assert isinstance(argument, ast.Constant), (path.name, node.lineno)
                assert isinstance(argument.value, str), (path.name, node.lineno)
                sites[(path.name, node.lineno)] = argument.value
    return sites


def _parse(url: str, allow_userinfo: bool = True) -> Callable[[], object]:
    return lambda: parse_http_url(url, allow_userinfo=allow_userinfo)


def _resolve(reference: str) -> Callable[[], object]:
    return lambda: resolve("http://a/b", reference)


PROBES: list[tuple[Callable[[], object], str]] = [
    (_parse(""), "empty"),
    (_parse("http://a/ b"), "illegal-character"),
    (_parse("http://a/%zz"), "bad-percent-escape"),
    (_parse("ftp://a/"), "unsupported-scheme"),
    (_parse("http:/a"), "missing-authority"),
    (_parse("http://[@a/"), "bad-userinfo"),
    (_parse("http://u@a/", allow_userinfo=False), "userinfo-not-allowed"),
    (_parse("http://:80/"), "empty-host"),
    (_parse("http://a[b/"), "bad-host"),
    (_parse("http://[::1/"), "bad-host"),
    (_parse("http://[::1]x/"), "bad-host"),
    (_parse("http://[::g]/"), "bad-ipv6"),
    (_parse("http://[v7.a:b]/"), "unsupported-ip-literal"),
    (_parse("http://ex%2Fample/"), "host-escape"),
    (_parse("http://127.1/"), "ambiguous-ipv4"),
    (_parse("http://a:8o/"), "bad-port"),
    (_parse("http://a:65536/"), "port-out-of-range"),
    (_parse("http://a/["), "bad-path"),
    (_parse("http://a/?["), "bad-query"),
    (_parse("http://a/#]"), "bad-fragment"),
    (_resolve("["), "bad-path"),
    (_resolve(":b"), "bad-path"),
    (_resolve("?["), "bad-query"),
    (_resolve("#["), "bad-fragment"),
]


def _site(probe: Callable[[], object]) -> tuple[tuple[str, int], str]:
    try:
        probe()
    except InvalidURLError as error:
        frame = traceback.extract_tb(error.__traceback__)[-1]
        return (Path(frame.filename).name, frame.lineno or 0), error.reason
    raise AssertionError("the probe was accepted")


def test_every_reason_is_raised_somewhere_and_nothing_else_is() -> None:
    assert set(_raise_sites().values()) == set(get_args(Reason))


def test_every_raise_site_is_reached_by_its_probe() -> None:
    sites = _raise_sites()
    reached = {}
    for probe, reason in PROBES:
        site, got = _site(probe)
        assert got == reason, (site, got, reason)
        assert sites.get(site) == reason, (site, reason)
        reached[site] = got
    assert reached == sites


def test_each_reason_refuses_only_what_the_grammar_refuses_or_a_documented_rule() -> None:
    rng = random.Random(3986)
    refused_by_grammar: Counter[str] = Counter()
    refused_by_rule: Counter[str] = Counter()
    for _ in range(30_000):
        url = _url(rng)
        try:
            parse_http_url(url)
        except InvalidURLError as error:
            if ORACLE.fullmatch(url):
                refused_by_rule[error.reason] += 1
            else:
                refused_by_grammar[error.reason] += 1
    assert set(refused_by_rule) == STRICTER
    # Every other reason is met here, and only on text RFC 3986 itself refuses.
    grammar_only = set(get_args(Reason)) - STRICTER - {"userinfo-not-allowed", "empty"}
    assert grammar_only <= set(refused_by_grammar), grammar_only - set(refused_by_grammar)
    assert all(refused_by_grammar[reason] >= 20 for reason in grammar_only), refused_by_grammar
