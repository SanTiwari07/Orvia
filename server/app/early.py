"""An answer the AI begins while the caller is still finishing. It waits here, unheard, and is thrown away if the caller goes on."""
import asyncio
import re
from collections.abc import AsyncIterator, Sequence
from contextlib import aclosing

from .model import Caller, Item, Piece


def _same(a: Item, b: Item) -> bool:
    """The same words count as the same, because the full stop or question mark is often heard last."""
    words = lambda i: re.findall(r"[\w']+", i.text.lower())  # noqa: E731
    return words(a) == words(b) if isinstance(a, Caller) and isinstance(b, Caller) else a == b


class Early:
    def __init__(self, reply: AsyncIterator[Piece], items: Sequence[Item]) -> None:
        self._items, self._got = list(items), asyncio.Queue()
        self._work = asyncio.create_task(self._collect(reply))

    async def _collect(self, reply: AsyncIterator[Piece]) -> None:
        try:
            async with aclosing(reply):
                async for piece in reply:
                    self._got.put_nowait(piece)
            self._got.put_nowait(None)
        except Exception as e:  # raised again where the answer is used, if it ever is
            self._got.put_nowait(e)

    def answers(self, items: Sequence[Item]) -> bool:
        return len(items) == len(self._items) and all(map(_same, items, self._items))

    async def pieces(self) -> AsyncIterator[Piece]:
        try:
            while (piece := await self._got.get()) is not None:
                if isinstance(piece, Exception):
                    raise piece
                yield piece
        finally:
            self.drop()

    def drop(self) -> None:
        self._work.cancel()
