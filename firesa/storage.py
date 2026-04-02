"""Cloud Storage listing via the JSON API."""

import requests

from firesa.http import print_api_error


def get_default_buckets(project_id: str) -> list:
    """Return all default bucket name variants for a Firebase project."""
    return [
        f"{project_id}.appspot.com",
        f"{project_id}.firebasestorage.app",
    ]


def list_storage_files(
    access_token: str, project_id: str, bucket: str = None, max_files: int = 100, proxies: dict = None,
) -> list:
    """List files in a Cloud Storage bucket.

    Args:
        access_token: Google OAuth2 bearer token.
        project_id: Firebase project ID.
        bucket: Bucket name (default: tries both .appspot.com and .firebasestorage.app).
        max_files: Maximum number of files to return.
        proxies: Optional requests proxy dict.

    Returns:
        List of object dicts.
    """
    if not bucket:
        bucket = f"{project_id}.appspot.com"

    url = f"https://storage.googleapis.com/storage/v1/b/{bucket}/o"
    headers = {"Authorization": f"Bearer {access_token}"}

    all_files = []
    page_token = None

    while len(all_files) < max_files:
        params = {"maxResults": min(max_files - len(all_files), 1000)}
        if page_token:
            params["pageToken"] = page_token

        response = requests.get(
            url, headers=headers, params=params, timeout=15,
            proxies=proxies, verify=not proxies,
        )

        if response.status_code != 200:
            print_api_error(f"listing storage files in '{bucket}'", response)
            break

        data = response.json()
        items = data.get("items", [])

        if not items:
            break

        all_files.extend(items)
        page_token = data.get("nextPageToken")

        if not page_token:
            break

    return all_files[:max_files]


def format_storage_files(files: list, bucket: str) -> str:
    """Format storage file listing for console display."""
    if not files:
        return f"No files found in bucket '{bucket}'."

    lines = [f"Found {len(files)} file(s) in '{bucket}':", "=" * 60]
    for f in files:
        name = f.get("name", "N/A")
        size = int(f.get("size", 0))
        content_type = f.get("contentType", "N/A")

        if size >= 1024 * 1024:
            size_str = f"{size / (1024 * 1024):.1f} MB"
        elif size >= 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size} B"

        lines.append(f"  - {name} ({size_str}, {content_type})")

    return "\n".join(lines)
