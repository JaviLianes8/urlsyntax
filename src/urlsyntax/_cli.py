"""Command line: print the normal form of each URL, exit 1 if any is invalid."""

from __future__ import annotations

import argparse
import contextlib
import errno
import io
import sys
from collections.abc import Iterable, Sequence
from typing import BinaryIO, NoReturn, TextIO

from ._errors import InvalidURLError
from ._parse import parse_http_url
from ._stdin import stdin_lines
from ._text import exact_text


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        super().error("invalid command-line arguments")


def _parser() -> argparse.ArgumentParser:
    parser = _ArgumentParser(
        prog="urlsyntax",
        description="Validate http and https URLs and print their normal form. "
        "Reads one URL per line from standard input when none are given.",
    )
    parser.add_argument("urls", nargs="*", metavar="URL")
    parser.add_argument("--check", action="store_true", help="validate only, print nothing")
    parser.add_argument("--no-userinfo", action="store_true", help="refuse user@ in URLs")
    return parser


def main(
    argv: Sequence[str] | None = None,
    stdin: BinaryIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """Run the command line and return its exit status (0 ok, 1 invalid, 2 usage).

    A closed output pipe ends the run quietly with status 1.

    ``stdin`` is a binary stream, read only when no URL is given; see ``stdin_lines``.
    """
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    if argv is not None:
        argv = [_argument(item) for item in argv]
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            args = _parser().parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0)
    urls: Iterable[str] = args.urls or stdin_lines(sys.stdin.buffer if stdin is None else stdin)
    status = 0
    try:
        for url in urls:
            try:
                parsed = parse_http_url(url, allow_userinfo=not args.no_userinfo)
            except InvalidURLError as error:
                err.write(f"invalid ({error.reason})\n")
                status = 1
                continue
            if not args.check:
                out.write(f"{parsed}\n")
        out.flush()
    except UnicodeDecodeError:
        err.write("invalid (stdin-decoding-error)\n")
        return 1
    except OSError as error:
        # Windows reports a closed anonymous pipe as EINVAL rather than EPIPE.
        if not isinstance(error, BrokenPipeError) and not (
            sys.platform == "win32" and error.errno == errno.EINVAL
        ):
            raise
        # Keep the interpreter's final flush from retrying a closed stdout pipe.
        if out is sys.stdout:
            sys.stdout = io.StringIO()
        return 1
    return status


def _argument(item: object) -> str:
    text = exact_text(item)
    if text is None:
        raise TypeError("argv items must be str")
    return text
