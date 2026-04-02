"""Firestore listing via the Firestore REST API."""

import requests

from firesa.http import print_api_error


def list_firestore_databases(access_token: str, project_id: str, proxies: dict = None) -> list:
    """List all Firestore databases in a project.

    Returns:
        List of database dicts.
    """
    url = f"https://firestore.googleapis.com/v1/projects/{project_id}/databases"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers, timeout=15, proxies=proxies, verify=not proxies)

    if response.status_code != 200:
        print_api_error("listing Firestore databases", response)
        return []

    return response.json().get("databases", [])


def list_firestore_collections(
    access_token: str, project_id: str, database: str = "(default)", proxies: dict = None,
) -> list:
    """List root-level collections in a Firestore database.

    Returns:
        List of collection ID strings.
    """
    url = (
        f"https://firestore.googleapis.com/v1/projects/{project_id}"
        f"/databases/{database}/documents:listCollectionIds"
    )
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    response = requests.post(url, headers=headers, json={}, timeout=15, proxies=proxies, verify=not proxies)

    if response.status_code != 200:
        print_api_error("listing collections", response)
        return []

    return response.json().get("collectionIds", [])


def format_firestore_databases(databases: list) -> str:
    """Format Firestore databases for console display."""
    if not databases:
        return "No Firestore databases found."

    lines = [f"Found {len(databases)} Firestore database(s):", "=" * 60]
    for i, db in enumerate(databases, 1):
        name = db.get("name", "N/A").split("/")[-1]
        location = db.get("locationId", "N/A")
        db_type = db.get("type", "N/A")
        lines.append(f"\n  Database {i}:")
        lines.append(f"    Name: {name}")
        lines.append(f"    Location: {location}")
        lines.append(f"    Type: {db_type}")

    return "\n".join(lines)


def format_firestore_collections(collections: list, database: str = "(default)") -> str:
    """Format Firestore collections for console display."""
    if not collections:
        return f"No collections found in database '{database}'."

    lines = [f"Found {len(collections)} collection(s) in '{database}':", "=" * 60]
    for collection in sorted(collections):
        lines.append(f"  - {collection}")

    return "\n".join(lines)
