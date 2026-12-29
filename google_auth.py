"""Google ID token verification for COGNITARA.

Uses the Google-supported verification library (``google-auth``) through
``google.oauth2.id_token.verify_oauth2_token``. The token is NEVER trusted
just because it was decoded: signature, issuer, audience, expiry (exp/iat
within clock skew) are all verified before any claim is used.

Required verified claims: ``sub`` (Google subject, the stable identity key),
``email`` and ``email_verified=True``. ``name`` and ``picture`` are optional
profile claims (only accepted when present).

The Google client ID is read from the ``GOOGLE_CLIENT_ID`` environment
variable. A missing configuration is reported distinctly (config error)
so the endpoint can answer 503 without leaking details.

For testability, ``verify_func`` can be injected: tests pass a fake
verifier that mimics ``verify_oauth2_token`` (raising on bad tokens).
"""

from __future__ import annotations

import os

GOOGLE_ISSUER = "https://accounts.google.com"

# Required claims that must be present; email_verified must be True.
_REQUIRED_CLAIMS = ("sub", "email", "email_verified")


class GoogleAuthError(Exception):
    """Raised when a Google ID token fails verification or claim validation."""


class GoogleAuthConfigError(GoogleAuthError):
    """Raised when the server is not configured with GOOGLE_CLIENT_ID."""


def _client_id() -> str:
    return (os.environ.get("GOOGLE_CLIENT_ID") or "").strip()


def verify_google_id_token(id_token, verify_func=None, audience=None):
    """Verify a Google ID token and return the verified claims.

    ``verify_func`` defaults to ``google.oauth2.id_token.verify_oauth2_token``
    (signature, issuer, audience, expiry). When injected, it is called as
    ``verify_func(id_token, audience=client_id, issuer=GOOGLE_ISSUER)``.
    """
    if not isinstance(id_token, str) or not id_token.strip():
        raise GoogleAuthError("id_token must be a non-empty string.")
    if audience is not None:
        client_id = str(audience).strip()
    else:
        client_id = _client_id()
    if not client_id:
        raise GoogleAuthConfigError("GOOGLE_CLIENT_ID is not configured on the server.")
    try:
        if verify_func is None:
            from google.auth.transport import requests as _google_requests
            from google.oauth2 import id_token as _id_token

            claims = _id_token.verify_oauth2_token(
                id_token,
                _google_requests.Request(),
                audience=client_id,
                clock_skew_in_seconds=10,
            )
            if claims.get("iss") not in (GOOGLE_ISSUER, "accounts.google.com"):
                raise GoogleAuthError("Google ID token has an invalid issuer.")
        else:
            claims = verify_func(id_token, audience=client_id, issuer=GOOGLE_ISSUER)
    except GoogleAuthError:
        raise
    except Exception as exc:
        raise GoogleAuthError("Invalid Google ID token.") from exc
    if not isinstance(claims, dict):
        raise GoogleAuthError("Invalid Google ID token.")
    for key in _REQUIRED_CLAIMS:
        if key not in claims:
            raise GoogleAuthError("Google ID token is missing required claim: %s" % key)
    if not isinstance(claims["sub"], str) or not claims["sub"].strip():
        raise GoogleAuthError("Google ID token has an invalid sub claim.")
    if not isinstance(claims["email"], str) or not claims["email"].strip():
        raise GoogleAuthError("Google ID token has an invalid email claim.")
    if claims.get("email_verified") is not True:
        raise GoogleAuthError("Google account email is not verified.")
    if "name" in claims and not isinstance(claims["name"], (str, type(None))):
        raise GoogleAuthError("Google ID token has an invalid name claim.")
    if "picture" in claims and not isinstance(claims["picture"], (str, type(None))):
        raise GoogleAuthError("Google ID token has an invalid picture claim.")
    return claims
