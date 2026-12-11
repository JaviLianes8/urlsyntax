"""An independent reference for the command line, written from the GUIDE rules.

It shares no code with ``urlsyntax._stdin`` or ``urlsyntax._cli``: lines are cut byte
by byte here, and only the public ``parse_http_url`` gives each line its verdict.
The random generators are seeded and hand-written; no external data is used.
"""

from __future__ import annotations

import random

from urlsyntax import InvalidURLError, parse_http_url

Run = tuple[int, str, str]

# Hand-written line material: valid, invalid, case, escapes, delimiters, whitespace,
# Unicode separators that are not terminators, and byte sequences UTF-8 refuses.
TEXT_TOKENS = [
    "http://a/",
    "HTTP://Example.COM:80/a/../b",
    "http://UsEr:PaSs@Example.COM/Path?Key=Value#Frag",
    "http://a/a%2Fb",
    "http://a/a%3fb?x=%2f#%3F",
    "http://a/%7e%41%2d",
    "http://a/?",
    "http://a/#",
    "http://a/?#",
    "https://[::0:1]:443/",
    "http://@a/",
    "http://u@a/",
    "https://b:0/x/./y/../z",
    "ftp://bad/",
    "http://127.1/",
    "http://a b/",
    "http://%zz/",
    "http://a:99999/",
    "mailto:x",
    "%",
    " ",
    "\t",
    " \t",
    " http://a/",
    "http://a/ ",
    "\thttp://a/\t",
    "http://a/\x0b",
    "http://a/\x0c",
    "http://a/\x00",
    "http://a/\x85",
    "http://a/\u2028",
    "http://\u00e9/",
    "\ufeffhttp://a/",
]
BAD_BYTES = [b"\xff", b"\xc3", b"\xed\xa0\x80", b"\xc0\xaf", b"\xf4\x90\x80\x80", b"\x80"]
SEPARATORS = [b"\n", b"\r\n", b"\r", b"\r\r\n", b"\n\n", b"\n\r"]
ALPHABET = b"ab:/?#@%2fF. \t\r\n\xff\xc3\xa9-[]"


def random_line(rng: random.Random) -> bytes:
    """One line body: mostly hand-written tokens, sometimes with invalid bytes."""
    token = rng.choice(TEXT_TOKENS).encode("utf-8")
    roll = rng.random()
    if roll < 0.08:
        return rng.choice(BAD_BYTES)
    if roll < 0.14:
        cut = rng.randrange(len(token) + 1)
        return token[:cut] + rng.choice(BAD_BYTES) + token[cut:]
    if roll < 0.18:
        return b""
    return token


def random_stream(rng: random.Random) -> bytes:
    """A seeded stream with duplicates, mixed terminators and an optional final one."""
    lines: list[bytes] = []
    for _ in range(rng.randrange(13)):
        repeat = lines and rng.random() < 0.2
        lines.append(rng.choice(lines) if repeat else random_line(rng))
    out = b""
    for index, line in enumerate(lines):
        last = index == len(lines) - 1
        out += line + (b"" if last and rng.random() < 0.4 else rng.choice(SEPARATORS))
    return out


def random_bytes(rng: random.Random) -> bytes:
    """Unstructured bytes drawn from an alphabet rich in delimiters and bad bytes."""
    return bytes(rng.choice(ALPHABET) for _ in range(rng.randrange(40)))


def split_lines(data: bytes) -> list[bytes]:
    """Rule 1: each CR or LF byte ends a line; empty lines are dropped."""
    lines: list[bytes] = []
    current = bytearray()
    for byte in data:
        if byte in (0x0A, 0x0D):
            lines.append(bytes(current))
            current = bytearray()
        else:
            current.append(byte)
    lines.append(bytes(current))
    return [line for line in lines if line != b""]


def expected_urls(urls: list[str], *, check: bool, no_userinfo: bool) -> Run:
    """Rules 3 and 5 for URL arguments."""
    out, err, status = "", "", 0
    for url in urls:
        try:
            parsed = parse_http_url(url, allow_userinfo=not no_userinfo)
        except InvalidURLError as error:
            err += f"invalid ({error.reason})\n"
            status = 1
        else:
            out += "" if check else str(parsed) + "\n"
    return status, out, err


def expected_stdin(data: bytes, *, check: bool, no_userinfo: bool) -> Run:
    """Rules 1 to 5 for standard input."""
    texts: list[str] = []
    for line in split_lines(data):
        try:
            texts.append(line.decode("utf-8", "strict"))
        except UnicodeDecodeError:
            _, out, err = expected_urls(texts, check=check, no_userinfo=no_userinfo)
            return 1, out, err + "invalid (stdin-decoding-error)\n"
    return expected_urls(texts, check=check, no_userinfo=no_userinfo)
