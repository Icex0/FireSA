"""IAM and project info listing."""

import requests

from firesa.http import print_api_error


def list_service_accounts(access_token: str, project_id: str, proxies: dict = None) -> list:
    """List all service accounts in the project.

    Returns:
        List of service account dicts.
    """
    url = f"https://iam.googleapis.com/v1/projects/{project_id}/serviceAccounts"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers, timeout=15, proxies=proxies, verify=not proxies)

    if response.status_code != 200:
        print_api_error("listing service accounts", response)
        return []

    return response.json().get("accounts", [])


def get_project_info(access_token: str, project_id: str, proxies: dict = None) -> dict:
    """Get Firebase project info.

    Returns:
        Project info dict.
    """
    url = f"https://firebase.googleapis.com/v1beta1/projects/{project_id}"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers, timeout=15, proxies=proxies, verify=not proxies)

    if response.status_code != 200:
        print_api_error("getting project info", response)
        return {}

    return response.json()


def format_service_accounts(accounts: list) -> str:
    """Format service accounts for console display."""
    if not accounts:
        return "No service accounts found."

    lines = [f"Found {len(accounts)} service account(s):", "=" * 60]
    for i, sa in enumerate(accounts, 1):
        email = sa.get("email", "N/A")
        display_name = sa.get("displayName", "")
        disabled = sa.get("disabled", False)

        lines.append(f"\n  Service Account {i}:")
        lines.append(f"    Email: {email}")
        if display_name:
            lines.append(f"    Display Name: {display_name}")
        if disabled:
            lines.append("    Status: DISABLED")

    return "\n".join(lines)


def format_project_info(info: dict) -> str:
    """Format project info for console display."""
    if not info:
        return "Could not retrieve project info."

    lines = ["Project Info:", "=" * 60]
    lines.append(f"  Project ID: {info.get('projectId', 'N/A')}")
    lines.append(f"  Project Number: {info.get('projectNumber', 'N/A')}")
    lines.append(f"  Display Name: {info.get('displayName', 'N/A')}")
    lines.append(f"  State: {info.get('state', 'N/A')}")

    resources = info.get("resources", {})
    if resources:
        if resources.get("realtimeDatabaseInstance"):
            lines.append(f"  Default RTDB: {resources['realtimeDatabaseInstance']}")
        if resources.get("storageBucket"):
            lines.append(f"  Default Bucket: {resources['storageBucket']}")
        if resources.get("locationId"):
            lines.append(f"  Location: {resources['locationId']}")

    return "\n".join(lines)
