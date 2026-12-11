"""Differential contracts: the command line against the independent GUIDE oracle."""

from __future__ import annotations

import io
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import BinaryIO

import pytest
from _stdin_oracle import (
    TEXT_TOKENS,
    Run,
    expected_stdin,
    expected_urls,
    random_bytes,
    random_stream,
)

from urlsyntax._cli import main
from urlsyntax._stdin import stdin_lines

SRC = Path(__file__).resolve().parents[1] / "src"
FLAGS: list[tuple[bool, bool]] = [(c, n) for c in (False, True) for n in (False, True)]


def _argv(check: bool, no_userinfo: bool) -> list[str]:
    return ["--check"] * check + ["--no-userinfo"] * no_userinfo


def _main(argv: list[str], stdin: BinaryIO) -> Run:
    out, err = io.StringIO(), io.StringIO()
    code = main(argv, stdin, out, err)
    return code, out.getvalue(), err.getvalue()


@pytest.mark.parametrize("seed", range(8))
def test_seeded_streams_match_the_documented_model(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(250):
        data = random_stream(rng) if rng.random() < 0.8 else random_bytes(rng)
        for check, no_userinfo in FLAGS:
            got = _main(_argv(check, no_userinfo), io.BytesIO(data))
            assert got == expected_stdin(data, check=check, no_userinfo=no_userinfo), data


@pytest.mark.parametrize("seed", range(4))
def test_seeded_arguments_match_the_documented_model(seed: int) -> None:
    rng = random.Random(1000 + seed)
    tokens = [t for t in TEXT_TOKENS if not t.startswith("-")] + [""]

    class Untouchable(io.BytesIO):
        def readline(self, size: int | None = -1) -> bytes:
            raise AssertionError("stdin must not be read when URLs are given")

    for _ in range(200):
        urls = [rng.choice(tokens) for _ in range(rng.randrange(1, 8))]
        for check, no_userinfo in FLAGS:
            got = _main([*_argv(check, no_userinfo), *urls], Untouchable(b"http://x/\n"))
            assert got == expected_urls(urls, check=check, no_userinfo=no_userinfo), urls


class _Trickle(io.RawIOBase):
    """Hands out one byte per read and checks, before each read, what was handled."""

    def __init__(
        self, data: bytes, flags: tuple[bool, bool], out: io.StringIO, err: io.StringIO
    ) -> None:
        self.data, self.flags, self.out, self.err, self.pos, self.reads = (
            data,
            flags,
            out,
            err,
            0,
            0,
        )
        self.ended = False

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: memoryview) -> int:  # type: ignore[override]
        # Once end of input was reported, the unterminated last line is handled too.
        done = self.data if self.ended else self.data[: self.data.rfind(b"\n", 0, self.pos) + 1]
        check, no_userinfo = self.flags
        expected = expected_stdin(done, check=check, no_userinfo=no_userinfo)[1:]
        assert (self.out.getvalue(), self.err.getvalue()) == expected, (self.pos, self.data)
        self.reads += 1
        if self.pos >= len(self.data):
            self.ended = True
            return 0
        buffer[0] = self.data[self.pos]
        self.pos += 1
        return 1


@pytest.mark.parametrize("seed", range(4))
def test_each_line_is_handled_before_reading_past_its_lf(seed: int) -> None:
    rng = random.Random(2000 + seed)
    for _ in range(60):
        data = random_stream(rng)
        for flags in FLAGS:
            out, err = io.StringIO(), io.StringIO()
            raw = _Trickle(data, flags, out, err)
            code = main(_argv(*flags), io.BufferedReader(raw), out, err)
            expected = expected_stdin(data, check=flags[0], no_userinfo=flags[1])
            assert (code, out.getvalue(), err.getvalue()) == expected, data
            assert raw.reads > 0


def test_lines_are_yielded_exactly_as_written() -> None:
    data = b" A%2f\t\rb\r\n\r\n\nb\n\xc3\xa9?#\rlast"
    assert list(stdin_lines(io.BytesIO(data))) == [" A%2f\t", "b", "b", "\u00e9?#", "last"]


def test_decoding_failure_comes_after_every_earlier_line() -> None:
    lines = stdin_lines(io.BytesIO(b"x\ry\n\xff\nz\n"))
    assert [next(lines), next(lines)] == ["x", "y"]
    with pytest.raises(UnicodeDecodeError):
        next(lines)


@pytest.mark.parametrize("encoding", ["utf-8", "latin-1", "cp1252"])
def test_the_process_reads_bytes_whatever_the_locale(encoding: str) -> None:
    rng = random.Random(3000)
    data = b"".join(random_stream(rng) + b"\n" for _ in range(40))
    data += b"http://a/\n" * 3000 + b"http://\xff/\nhttp://after/\n"
    for check, no_userinfo in FLAGS:
        result = subprocess.run(
            [sys.executable, "-m", "urlsyntax", *_argv(check, no_userinfo)],
            input=data,
            capture_output=True,
            timeout=60,
            env={**os.environ, "PYTHONPATH": str(SRC), "PYTHONIOENCODING": encoding},
        )
        out = result.stdout.decode("ascii").replace(os.linesep, "\n")
        err = result.stderr.decode("ascii").replace(os.linesep, "\n")
        expected = expected_stdin(data, check=check, no_userinfo=no_userinfo)
        assert (result.returncode, out, err) == expected
