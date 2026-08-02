import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import httpx

MAX_REDIRECTS = 3
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


class HttpToolError(RuntimeError):
    pass


async def http_get(
    url: str,
    query_parameters: dict[str, str],
    headers: dict[str, str],
    timeout: float,
    max_response_size: int,
) -> str:
    current_url = url
    params: dict[str, str] | None = query_parameters
    limits = httpx.Limits(max_connections=5, max_keepalive_connections=0)
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            follow_redirects=False,
            limits=limits,
        ) as client:
            for redirect_count in range(MAX_REDIRECTS + 1):
                await validate_public_url(current_url)
                async with client.stream(
                    "GET",
                    current_url,
                    params=params,
                    headers=headers,
                ) as response:
                    if response.is_redirect:
                        if redirect_count == MAX_REDIRECTS:
                            raise HttpToolError("HTTP tool exceeded the redirect limit")
                        location = response.headers.get("location")
                        if location is None:
                            raise HttpToolError("HTTP redirect is missing a location")
                        current_url = urljoin(str(response.url), location)
                        params = None
                        continue
                    response.raise_for_status()
                    content = await _read_limited(response, max_response_size)
                    return content.decode(
                        response.encoding or "utf-8", errors="replace"
                    )
    except HttpToolError:
        raise
    except httpx.TimeoutException as error:
        raise HttpToolError("HTTP tool request timed out") from error
    except httpx.HTTPStatusError as error:
        raise HttpToolError(
            f"HTTP tool received status {error.response.status_code}"
        ) from error
    except httpx.HTTPError as error:
        raise HttpToolError("HTTP tool request failed") from error
    raise HttpToolError("HTTP tool request did not return a response")


async def validate_public_url(url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname is None:
        raise HttpToolError("HTTP tool URL must use HTTP or HTTPS")
    hostname = parsed.hostname.rstrip(".").lower()
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".localhost"):
        raise HttpToolError("HTTP tool URL targets a blocked host")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        addresses = await asyncio.get_running_loop().getaddrinfo(
            hostname,
            port,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as error:
        raise HttpToolError("HTTP tool host could not be resolved") from error
    if not addresses:
        raise HttpToolError("HTTP tool host could not be resolved")
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
            raise HttpToolError("HTTP tool URL resolves to a blocked address")


async def _read_limited(response: httpx.Response, maximum_size: int) -> bytes:
    declared_size = response.headers.get("content-length")
    if declared_size is not None:
        try:
            if int(declared_size) > maximum_size:
                raise HttpToolError("HTTP tool response exceeds the size limit")
        except ValueError:
            pass
    content = bytearray()
    async for chunk in response.aiter_bytes():
        content.extend(chunk)
        if len(content) > maximum_size:
            raise HttpToolError("HTTP tool response exceeds the size limit")
    return bytes(content)
