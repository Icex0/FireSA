"""Realtime Database listing via the Firebase Database Management API."""

import json

import requests

from firesa.http import print_api_error
from firesa.output import info


def get_default_rtdb_urls(project_id: str) -> list:
    """Return all default RTDB URL variants for a Firebase project."""
    return [
        f"https://{project_id}.firebaseio.com",
        f"https://{project_id}-default-rtdb.firebaseio.com",
    ]


def list_rtdb_instances(access_token: str, project_id: str, proxies: dict = None) -> list:
    """List all RTDB instances for a project.

    Returns:
        List of instance dicts.
    """
    url = f"https://firebasedatabase.googleapis.com/v1beta/projects/{project_id}/locations/-/instances"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers, timeout=15, proxies=proxies, verify=not proxies)

    if response.status_code != 200:
        print_api_error("listing RTDB instances", response)
        return []

    return response.json().get("instances", [])


def read_rtdb(access_token: str, db_url: str, path: str = "/", proxies: dict = None, shallow: bool = True) -> dict:
    """Read data from an RTDB instance, handling regional redirects.

    Args:
        access_token: Google OAuth2 bearer token.
        db_url: Full RTDB URL (e.g. https://project.firebaseio.com).
        path: Database path to read (default: root).
        proxies: Optional requests proxy dict.
        shallow: If True, only return keys (not full data).

    Returns:
        Response data dict, or empty dict on error.
    """
    url = f"{db_url.rstrip('/')}{path}.json"
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {}
    if shallow:
        params["shallow"] = "true"

    response = requests.get(
        url, headers=headers, params=params, timeout=15,
        proxies=proxies, verify=not proxies, allow_redirects=False,
    )

    # Handle regional redirects (301/302)
    if response.status_code in (301, 302):
        redirect_url = response.headers.get("Location", "")
        if redirect_url:
            info(f"Redirected to: {redirect_url}")
            response = requests.get(
                redirect_url, headers=headers, params=params, timeout=15,
                proxies=proxies, verify=not proxies,
            )

    if response.status_code == 404:
        return {}

    if response.status_code != 200:
        print_api_error(f"reading RTDB at {url}", response)
        return {}

    try:
        return response.json()
    except Exception:
        return {}


def format_rtdb_instances(instances: list) -> str:
    """Format RTDB instances for console display."""
    if not instances:
        return "No RTDB instances found."

    lines = [f"Found {len(instances)} RTDB instance(s):", "=" * 60]
    for i, inst in enumerate(instances, 1):
        name = inst.get("name", "N/A").split("/")[-1]
        db_url = inst.get("databaseUrl", "N/A")
        state = inst.get("state", "N/A")
        inst_type = inst.get("type", "N/A")
        lines.append(f"\n  Instance {i}:")
        lines.append(f"    Name: {name}")
        lines.append(f"    URL: {db_url}")
        lines.append(f"    State: {state}")
        lines.append(f"    Type: {inst_type}")

    return "\n".join(lines)


def format_rtdb_data(data, db_url: str, shallow: bool = True) -> str:
    """Format RTDB data for console display."""
    if not data:
        return f"No data found at {db_url}"

    if shallow and isinstance(data, dict):
        lines = [f"Root keys at {db_url}:", "=" * 60]
        for key in sorted(data.keys()):
            lines.append(f"  - {key}")
        lines.append(f"\nTotal: {len(data)} root key(s)")
        return "\n".join(lines)

    return json.dumps(data, indent=2)
