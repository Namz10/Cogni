"""Web Push: a message only one browser can read, handed to that browser's own push service. RFC 8030, 8188, 8291 and 8292, and nothing more."""

from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import time
from functools import lru_cache
from typing import Any
from urllib.parse import urlsplit

import httpx
from cryptography.exceptions import InvalidKey
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from app.config import get_settings
from app.errors import AppError

log = logging.getLogger("cogni.push")

# The address comes from the browser, so it is untrusted: without this list, anyone could make our server call any address.
HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", "web.push.apple.com")
HOST_ENDINGS = (".push.services.mozilla.com", ".notify.windows.com", ".push.apple.com")
KEEP_SECONDS = 4 * 3600  # a phone that is off for longer than this doesn't need the message any more
_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _point(key: ec.EllipticCurvePublicKey) -> bytes:
    return key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def _derive(salt: bytes, secret: bytes, info: bytes, length: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(secret)


@lru_cache(maxsize=2)
def _signer(secret: str) -> ec.EllipticCurvePrivateKey:
    """Our identity with the push services. It comes from APP_SECRET, so there is no second key to look after."""
    if len(secret) < 32:
        raise RuntimeError("APP_SECRET must be at least 32 characters")
    return ec.derive_private_key(int.from_bytes(_derive(b"cogni", secret.encode(), b"web push identity", 48), "big") % (_ORDER - 1) + 1, ec.SECP256R1())


def public_key() -> str:
    return b64(_point(_signer(get_settings().app_secret).public_key()))


def check(endpoint: str, p256dh: str, auth: str) -> None:
    try:
        url = urlsplit(endpoint)
        host = url.hostname or ""
        ok = url.scheme == "https" and url.port in (None, 443) and url.username is None and (host in HOSTS or host.endswith(HOST_ENDINGS))
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), unb64(p256dh))
        ok = ok and len(unb64(auth)) == 16
    except (ValueError, binascii.Error, InvalidKey):
        ok = False
    if not ok:
        raise AppError(422, "bad_device", "This browser can't be called back.")


def encrypt(text: bytes, p256dh: str, auth: str, *, salt: bytes | None = None, once: ec.EllipticCurvePrivateKey | None = None) -> bytes:
    """RFC 8291, as one record. `salt` and `once` are only given by the test that checks the standard's own example."""
    theirs = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), unb64(p256dh))
    once, salt = once or ec.generate_private_key(ec.SECP256R1()), salt or os.urandom(16)
    ours = _point(once.public_key())
    secret = _derive(unb64(auth), once.exchange(ec.ECDH(), theirs), b"WebPush: info\0" + _point(theirs) + ours, 32)
    key, nonce = _derive(salt, secret, b"Content-Encoding: aes128gcm\0", 16), _derive(salt, secret, b"Content-Encoding: nonce\0", 12)
    return salt + (4096).to_bytes(4, "big") + bytes([len(ours)]) + ours + AESGCM(key).encrypt(nonce, text + b"\x02", None)


def _signed(endpoint: str) -> str:
    """RFC 8292. The contact is the site, never a person's address."""
    signer = _signer(get_settings().app_secret)
    url = urlsplit(endpoint)
    site = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or "cogni.example"
    claims = {"aud": f"{url.scheme}://{url.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": f"https://{site}"}
    body = ".".join(b64(json.dumps(part, separators=(",", ":")).encode()) for part in ({"typ": "JWT", "alg": "ES256"}, claims))
    r, s = decode_dss_signature(signer.sign(body.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={body}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={public_key()}"


def new_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=10, follow_redirects=False)


async def send(device: dict[str, Any], message: dict[str, str]) -> bool | None:
    """True when the push service took it, None when this device is gone for good, False when it only failed this time."""
    endpoint = device["endpoint"]
    body = encrypt(json.dumps(message, ensure_ascii=False).encode(), device["p256dh"], device["auth"])
    headers = {"Authorization": _signed(endpoint), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": str(KEEP_SECONDS), "Urgency": "normal", "Topic": "cogni"}
    try:
        async with new_client() as client:
            r = await client.post(endpoint, content=body, headers=headers)
    except httpx.HTTPError as e:
        log.warning("push failed: %s", type(e).__name__)
        return False
    if r.status_code in (404, 410):
        return None
    if r.status_code >= 300:
        log.warning("push refused: status %s", r.status_code)
    return r.status_code < 300
