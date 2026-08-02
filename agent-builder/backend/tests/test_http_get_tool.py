import asyncio
import socket
from typing import Any

import pytest
from pytest import MonkeyPatch

from app.tools.http_get import HttpToolError, validate_public_url


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/data",
        "http://metadata.google.internal/computeMetadata/v1",
        "ftp://example.com/file",
    ],
)
def test_rejects_blocked_hostnames_and_schemes(url: str) -> None:
    with pytest.raises(HttpToolError):
        asyncio.run(validate_public_url(url))


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.0.0.1", "169.254.169.254", "192.168.1.1", "::1"],
)
def test_rejects_non_public_resolved_addresses(
    address: str,
    monkeypatch: MonkeyPatch,
) -> None:
    async def fake_getaddrinfo(*args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        family = socket.AF_INET6 if ":" in address else socket.AF_INET
        return [(family, socket.SOCK_STREAM, 6, "", (address, 443))]

    loop = asyncio.new_event_loop()
    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)
    asyncio.set_event_loop(loop)
    try:
        with pytest.raises(HttpToolError, match="blocked address"):
            loop.run_until_complete(validate_public_url("https://example.com"))
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def test_accepts_public_resolved_address(monkeypatch: MonkeyPatch) -> None:
    async def fake_getaddrinfo(*args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]

    loop = asyncio.new_event_loop()
    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(validate_public_url("https://example.com/data"))
    finally:
        loop.close()
        asyncio.set_event_loop(None)
