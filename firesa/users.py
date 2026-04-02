"""Firebase Auth user enumeration via the Identity Toolkit Admin API."""

import json
import time

import requests

from firesa.http import print_api_error


def list_users(access_token: str, project_id: str, max_users: int, proxies: dict = None) -> list:
    """Download Firebase Auth user accounts.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        max_users: Maximum number of user records to retrieve.
        proxies: Optional requests proxy dict.

    Returns:
        List of user record dicts.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/projects/{project_id}/accounts:batchGet"
    headers = {"Authorization": f"Bearer {access_token}"}

    all_users = []
    next_page_token = None
    page_size = min(max_users, 1000)

    while len(all_users) < max_users:
        params = {"maxResults": page_size}
        if next_page_token:
            params["nextPageToken"] = next_page_token

        response = requests.get(
            url, headers=headers, params=params, timeout=15,
            proxies=proxies, verify=not proxies,
        )

        if response.status_code != 200:
            print_api_error("listing users", response)
            break

        data = response.json()
        users = data.get("users", [])

        if not users:
            break

        all_users.extend(users)
        next_page_token = data.get("nextPageToken")

        if not next_page_token:
            break

    return all_users[:max_users]


def lookup_user(access_token: str, project_id: str, email: str, proxies: dict = None) -> dict:
    """Look up a single user by email address.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        email: Email address to look up.
        proxies: Optional requests proxy dict.

    Returns:
        User record dict, or empty dict if not found.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/projects/{project_id}/accounts:lookup"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        url, headers=headers, json={"email": [email]}, timeout=15,
        proxies=proxies, verify=not proxies,
    )

    if response.status_code != 200:
        print_api_error("looking up user", response)
        return {}

    users = response.json().get("users", [])
    return users[0] if users else {}


def create_user(
    access_token: str, project_id: str, email: str, password: str,
    display_name: str = None, proxies: dict = None,
) -> dict:
    """Create a new user account.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        email: Email address for the new user.
        password: Password for the new user.
        display_name: Optional display name.
        proxies: Optional requests proxy dict.

    Returns:
        Created user record dict, or empty dict on error.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/projects/{project_id}/accounts"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {"email": email, "password": password, "emailVerified": False}
    if display_name:
        payload["displayName"] = display_name

    response = requests.post(
        url, headers=headers, json=payload, timeout=15,
        proxies=proxies, verify=not proxies,
    )

    if response.status_code != 200:
        print_api_error("creating user", response)
        return {}

    return response.json()


def delete_user(access_token: str, project_id: str, uid: str, proxies: dict = None) -> bool:
    """Delete a user account by UID.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        uid: The user's localId (UID).
        proxies: Optional requests proxy dict.

    Returns:
        True if deleted successfully, False on error.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/projects/{project_id}/accounts:delete"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        url, headers=headers, json={"localId": uid}, timeout=15,
        proxies=proxies, verify=not proxies,
    )

    if response.status_code != 200:
        print_api_error("deleting user", response)
        return False

    return True


def update_user(
    access_token: str, project_id: str, uid: str, updates: dict, proxies: dict = None,
) -> dict:
    """Update a user's properties.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        uid: The user's localId (UID).
        updates: Dict of fields to update (e.g. displayName, email, disabled, password).
        proxies: Optional requests proxy dict.

    Returns:
        Updated user record dict, or empty dict on error.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/projects/{project_id}/accounts:update"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {"localId": uid, **updates}

    response = requests.post(
        url, headers=headers, json=payload, timeout=15,
        proxies=proxies, verify=not proxies,
    )

    if response.status_code != 200:
        print_api_error("updating user", response)
        return {}

    return response.json()


def format_user(user: dict) -> str:
    """Format a single user record for console display."""
    lines = []
    uid = user.get("localId", "N/A")
    lines.append(f"  UID: {uid}")

    if user.get("email"):
        verified = " (verified)" if user.get("emailVerified") else " (unverified)"
        lines.append(f"  Email: {user['email']}{verified}")

    if user.get("phoneNumber"):
        lines.append(f"  Phone: {user['phoneNumber']}")

    if user.get("displayName"):
        lines.append(f"  Display Name: {user['displayName']}")

    if user.get("photoUrl"):
        lines.append(f"  Photo URL: {user['photoUrl']}")

    if user.get("providerUserInfo"):
        providers = [p.get("providerId", "unknown") for p in user["providerUserInfo"]]
        lines.append(f"  Providers: {', '.join(providers)}")

    if user.get("customAttributes"):
        lines.append(f"  Custom Claims: {user['customAttributes']}")

    if user.get("disabled"):
        lines.append("  Status: DISABLED")

    if user.get("createdAt"):
        created = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(user["createdAt"]) / 1000))
        lines.append(f"  Created: {created}")

    if user.get("lastLoginAt"):
        last_login = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(user["lastLoginAt"]) / 1000))
        lines.append(f"  Last Login: {last_login}")

    if user.get("lastRefreshAt"):
        lines.append(f"  Last Refresh: {user['lastRefreshAt']}")

    if user.get("mfaInfo"):
        lines.append(f"  MFA Enrolled: {len(user['mfaInfo'])} factor(s)")

    return "\n".join(lines)
