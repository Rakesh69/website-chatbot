from __future__ import annotations

import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.core.errors import ValidationFailed

_DROP_QUERY = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "fbclid",
}
_SKIP_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico",
    ".pdf", ".zip", ".css", ".js", ".mp4", ".mp3", ".woff", ".woff2",
}


def is_blocked_address(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return bool(
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


def normalize_url(value: str) -> str | None:
    raw = value.strip()
    if not raw:
        return None
    parts = urlsplit(raw)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname.lower().rstrip(".")
    port = parts.port
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    if any(path.lower().endswith(ext) for ext in _SKIP_EXT):
        return None
    query = urlencode(
        [
            (key, val)
            for key, val in parse_qsl(parts.query, keep_blank_values=True)
            if key.lower() not in _DROP_QUERY
        ]
    )
    return urlunsplit((scheme, netloc, path, query, ""))


def check_public_url(value: str, *, allow_private: bool) -> str:
    normalized = normalize_url(value)
    if normalized is None:
        raise ValidationFailed("Enter a public http or https URL.")
    if allow_private:
        return normalized
    host = urlsplit(normalized).hostname or ""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise ValidationFailed("That host doesn't resolve.") from exc
    for info in infos:
        if is_blocked_address(info[4][0]):
            raise ValidationFailed("The crawler only fetches public http(s) URLs.")
    return normalized
