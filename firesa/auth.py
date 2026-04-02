"""Google OAuth2 service account authentication."""

import json
import sys
import time

import jwt as pyjwt
import requests

from firesa.output import error

SCOPES = (
    "https://www.googleapis.com/auth/firebase "
    "https://www.googleapis.com/auth/identitytoolkit "
    "https://www.googleapis.com/auth/cloud-platform"
)

TOKEN_URL = "https://oauth2.googleapis.com/token"


def get_access_token(client_email: str, private_key: str, proxies: dict = None) -> str:
    """Obtain a Google OAuth2 access token via the service-to-service JWT flow.

    Args:
        client_email: Service account email (client_email field).
        private_key: PEM-encoded RSA private key.
        proxies: Optional requests proxy dict.

    Returns:
        Bearer access token string.
    """
    now = int(time.time())
    claims = {
        "iss": client_email,
        "scope": SCOPES,
        "aud": TOKEN_URL,
        "iat": now,
        "exp": now + 3600,
    }

    signed_jwt = pyjwt.encode(claims, private_key, algorithm="RS256")

    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": signed_jwt,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
        proxies=proxies,
        verify=not proxies,
    )

    if response.status_code != 200:
        error(f"Obtaining access token (HTTP {response.status_code}): {response.text[:500]}")
        sys.exit(1)

    try:
        data = response.json()
    except Exception:
        error(f"Token endpoint returned non-JSON response (HTTP {response.status_code}): {response.text[:500]}")
        sys.exit(1)

    if "access_token" not in data:
        error(f"Token response missing access_token: {json.dumps(data, indent=2)}")
        sys.exit(1)

    return data["access_token"]
