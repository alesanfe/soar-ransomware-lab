"""Asyncio-backed ``ProcessSpawner`` adapter (JOBS-001).

Thin wrapper over ``asyncio.create_subprocess_exec`` so the application
layer never touches the event-loop subprocess API directly — the engine
asks the port for a live process it can pump, kill and inspect.
"""

from __future__ import annotations

import asyncio

__all__ = ["AsyncioProcessSpawner"]


class AsyncioProcessSpawner:
    """``ProcessSpawner`` port implementation over asyncio subprocesses."""

    async def spawn(self, cmd: list[str], cwd: str):
        """Start ``cmd`` in ``cwd`` with stdout/stderr merged to a pipe."""
        return await asyncio.create_subprocess_exec(
            *cmd,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
