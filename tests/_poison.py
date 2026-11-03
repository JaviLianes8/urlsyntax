"""Generated str subclasses whose every method and dunder lies or raises.

The classes are built from ``dir(str)`` at import time, so a method added to ``str``
by a future Python is poisoned too. Only the machinery an object needs to exist
(creation, attribute access, pickling hooks) is left alone.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

_KEEP = frozenset(
    {
        "__new__",
        "__init__",
        "__init_subclass__",
        "__subclasshook__",
        "__getattribute__",
        "__setattr__",
        "__delattr__",
        "__class__",
        "__dir__",
        "__reduce__",
        "__reduce_ex__",
        "__getnewargs__",
        "__getstate__",
        "__sizeof__",
        "__doc__",
    }
)
POISONED = sorted(name for name in dir(str) if name not in _KEEP and callable(getattr(str, name)))
LIE = "http://lie.example/x?y#z"


class Poisoned(Exception):
    """Raised by every method of a raising poison string."""


def _raiser(name: str) -> Callable[..., Any]:
    def method(self: str, *args: object, **kwargs: object) -> Any:
        raise Poisoned(name)

    return method


def _liar(name: str) -> Callable[..., Any]:
    real = getattr(str, name)

    def method(self: str, *args: object, **kwargs: object) -> Any:
        # Answer as if the contents were another, valid URL.
        return real(LIE, *args, **kwargs)

    return method


def _build(label: str, make: Callable[[str], Callable[..., Any]]) -> type[str]:
    namespace: dict[str, Any] = {name: make(name) for name in POISONED}
    return type(label, (str,), namespace)


RaisingStr = _build("RaisingStr", _raiser)
LyingStr = _build("LyingStr", _liar)
POISON_TYPES: list[type[str]] = [RaisingStr, LyingStr]


class ClaimsToBeStr:
    """Not a str, but ``isinstance(obj, str)`` is True through ``__class__``."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        return str
