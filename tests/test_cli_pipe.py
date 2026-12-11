"""A closed stdout pipe ends the command line quietly with status 1."""

from __future__ import annotations

import contextlib
import errno
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from urlsyntax._cli import main

SRC = Path(__file__).resolve().parents[1] / "src"


def test_a_closed_stdout_pipe_exits_one_without_any_message() -> None:
    path = "/" + "p" * 300
    block = "".join(f"http://h{index}.example{path}\n" for index in range(2_000))
    child = subprocess.Popen(
        [sys.executable, "-m", "urlsyntax"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONPATH": str(SRC)},
    )
    assert child.stdin is not None and child.stdout is not None and child.stderr is not None
    child.stdout.close()
    # The child may stop reading as soon as its output is gone.
    with contextlib.suppress(OSError):
        child.stdin.write(block.encode())
        child.stdin.close()
    error = child.stderr.read()
    assert child.wait(timeout=60) == 1
    assert error == b""


@pytest.mark.parametrize(("platform", "status"), [("win32", 1), ("linux", None)])
def test_einval_on_output_is_a_closed_pipe_only_on_windows(
    platform: str, status: int | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Closed(io.StringIO):
        def write(self, text: str) -> int:
            raise OSError(errno.EINVAL, "closed")

    monkeypatch.setattr(sys, "platform", platform)
    if status is None:
        with pytest.raises(OSError):
            main(["http://a/"], stdout=Closed(), stderr=io.StringIO())
    else:
        assert main(["http://a/"], stdout=Closed(), stderr=io.StringIO()) == status


def test_a_closed_stdout_is_replaced_so_the_final_flush_cannot_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Closed(io.StringIO):
        def write(self, text: str) -> int:
            raise BrokenPipeError

    closed = Closed()
    monkeypatch.setattr(sys, "stdout", closed)
    assert main(["http://a/"], stderr=io.StringIO()) == 1
    assert sys.stdout is not closed
    sys.stdout.write("x")
    other = Closed()
    assert main(["http://a/"], stdout=other, stderr=io.StringIO()) == 1
    assert sys.stdout is not other


def test_buffered_output_is_flushed_before_returning() -> None:
    class Late(io.StringIO):
        def flush(self) -> None:
            raise BrokenPipeError

    assert main(["http://a/"], stdout=Late(), stderr=io.StringIO()) == 1
