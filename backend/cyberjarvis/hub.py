"""WebSocket connection hub for proactive broadcasts."""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .server import Connection

_connections: set[Connection] = set()
_lock = asyncio.Lock()


async def register(conn: Connection) -> None:
    async with _lock:
        _connections.add(conn)


async def unregister(conn: Connection) -> None:
    async with _lock:
        _connections.discard(conn)


async def broadcast(event: dict) -> None:
    async with _lock:
        targets = list(_connections)
    for conn in targets:
        try:
            await conn.emit(event)
        except Exception:
            pass
