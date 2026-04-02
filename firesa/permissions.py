"""IAM permission checking via Cloud Resource Manager testIamPermissions."""

import requests

from firesa.http import print_api_error

GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"

PERMISSION_GROUPS = {
    "Firebase Auth": [
        ("firebaseauth.users.get", "Read users"),
        ("firebaseauth.users.create", "Create users"),
        ("firebaseauth.users.update", "Update users"),
        ("firebaseauth.users.delete", "Delete users"),
    ],
    "Realtime Database": [
        ("firebasedatabase.instances.list", "List instances"),
        ("firebasedatabase.instances.get", "Read data"),
        ("firebasedatabase.instances.update", "Write data"),
    ],
    "Firestore": [
        ("datastore.databases.get", "Get databases"),
        ("datastore.entities.get", "Read documents"),
        ("datastore.entities.list", "List documents"),
        ("datastore.entities.create", "Create documents"),
        ("datastore.entities.update", "Update documents"),
        ("datastore.entities.delete", "Delete documents"),
    ],
    "Storage": [
        ("storage.objects.list", "List files"),
        ("storage.objects.get", "Read files"),
        ("storage.objects.create", "Upload files"),
        ("storage.objects.update", "Update files"),
        ("storage.objects.delete", "Delete files"),
    ],
    "Storage Buckets": [
        ("storage.buckets.list", "List buckets"),
        ("storage.buckets.get", "Get bucket metadata"),
    ],
    "Project / IAM": [
        ("firebase.projects.get", "Get project info"),
        ("iam.serviceAccounts.list", "List service accounts"),
    ],
}


def get_all_permissions() -> list:
    """Return flat list of all permissions to test."""
    perms = []
    for group_perms in PERMISSION_GROUPS.values():
        perms.extend(perm for perm, _ in group_perms)
    return perms


def check_permissions(access_token: str, project_id: str, proxies: dict = None) -> dict:
    """Test which IAM permissions the service account holds on the project.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: GCP project ID.
        proxies: Optional requests proxy dict.

    Returns:
        Dict with 'granted' and 'denied' lists, or empty dict on error.
    """
    url = f"https://cloudresourcemanager.googleapis.com/v1/projects/{project_id}:testIamPermissions"
    permissions_to_test = get_all_permissions()

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={"permissions": permissions_to_test},
        timeout=15,
        proxies=proxies,
        verify=not proxies,
    )

    if response.status_code != 200:
        print_api_error("checking permissions", response)
        return {}

    granted = set(response.json().get("permissions", []))

    for group_name, perms in PERMISSION_GROUPS.items():
        print(f"\n  {group_name}:")
        for perm, label in perms:
            status = f"{GREEN}✓{RESET}" if perm in granted else f"{RED}✗{RESET}"
            print(f"    {status} {label} ({perm})")

    print(f"\n  {len(granted)}/{len(permissions_to_test)} permissions granted")

    return {
        "granted": sorted(granted),
        "denied": sorted(set(permissions_to_test) - granted),
    }
