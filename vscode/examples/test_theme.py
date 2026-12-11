"""Docstring."""
# TODO: todo  # ! alert  # ? question  # * highlight
import re, os.path as osp
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, TypeVar, Callable

T = TypeVar("T")
type Pair[K] = tuple[K, K]
MAX = 10_000


class Color(Enum):
    RED = 1
    red = 1
    RED_1 = 1


class Shape(Protocol):
    def area(self) -> float: ...


@dataclass(frozen=True)
class Box[T](Shape):
    w: float = 1.5
    tags: list[str] | None = None

    def __init__(self, w: float, *args: int, **kw: str) -> None:
        self.w = w

    @property
    def area(self) -> float:
        return self.w**2 @ 2 // 3 % 4

    @staticmethod
    def make(cls, /, k: int = 0x1F) -> "Box":
        return cls(k, 0b1, 0o7, 1e-3, 2j)

    def __repr__(self) -> str:
        return f"Box({self.w!r:>{MAX}}) \n {{}} %s" % "x"


async def run(xs: list[int], f: Callable[[int], int] = lambda x: x) -> None:
    global MAX
    ys = [f(x) for x in xs if x and not x is None]
    if (n := len(ys)) > 0 and True or False:
        print(n, b"bytes", r"\d+", rb"raw", re.match(r"^\w+$", "a\tb"))
    match ys:
        case [1, *rest] if rest:
            pass
        case _:
            ...
    try:
        with open(osp.join("a", "b")) as fh:
            await fh.read()
    except (OSError, ValueError) as e:
        raise RuntimeError("bad") from e
    finally:
        del ys
    for i, c in enumerate(Color):
        while i < 3:
            i += 1; break
        else:
            continue
    yield 3
