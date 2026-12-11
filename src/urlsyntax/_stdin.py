"""The standard input line model of the command line, defined once and only here."""

from __future__ import annotations

from collections.abc import Iterator
from typing import BinaryIO


def stdin_lines(stream: BinaryIO) -> Iterator[str]:
    """Yield every non-empty line of ``stream`` exactly as written.

    The stream is read as bytes. Each CR or LF byte ends a line, so LF, CR LF and a
    lone CR all work as terminators, and a final line needs none. Empty lines,
    including the gap inside CR LF, are skipped. Every other line is decoded as
    strict UTF-8 and yielded unchanged: no trimming, case folding, unescaping or
    deduplication. Input is consumed one LF-terminated chunk at a time, so each line
    is yielded before anything after its LF is read. ``UnicodeDecodeError`` is raised
    at the first line that is not valid UTF-8, after every earlier line was yielded.
    """
    while chunk := stream.readline():
        for raw in chunk.replace(b"\r", b"\n").split(b"\n"):
            if raw:
                yield raw.decode("utf-8", "strict")
