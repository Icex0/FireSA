"""CLI entry point for firesa."""

import argparse
import json
import sys
from pathlib import Path

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from firesa.auth import get_access_token
from firesa.firestore import (
    format_firestore_collections,
    format_firestore_databases,
    list_firestore_collections,
    list_firestore_databases,
)
from firesa.iam import (
    format_service_accounts,
    list_service_accounts,
)
from firesa.output import error, info, warn
from firesa.permissions import check_permissions
from firesa.rtdb import (
    format_rtdb_data,
    format_rtdb_instances,
    get_default_rtdb_urls,
    list_rtdb_instances,
    read_rtdb,
)
from firesa.storage import format_storage_files, get_default_buckets, list_storage_files
from firesa.users import create_user, delete_user, format_user, list_users, lookup_user, update_user


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="firesa",
        description="Firebase service account exploitation tool — enumerate data across Firebase services",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  firesa --service-account SA@proj.iam.gserviceaccount.com --private-key key.pem --list-users
  firesa --service-account SA@proj.iam.gserviceaccount.com --private-key key.pem --list-all
  firesa --service-account SA@proj.iam.gserviceaccount.com --private-key key.pem --check-permissions
  firesa --service-account SA@proj.iam.gserviceaccount.com --private-key key.pem --list-storage --json
""",
    )

    # Required
    parser.add_argument(
        "--service-account", required=True,
        help="Service account email (client_email)",
    )
    parser.add_argument(
        "--private-key", required=True,
        help="Path to PEM private key file, or inline key string",
    )
    parser.add_argument(
        "--project-id",
        help="Firebase project ID (default: extracted from service account email)",
    )

    # Listing commands
    listing = parser.add_argument_group("listing commands")
    listing.add_argument(
        "--list-all", action="store_true",
        help="List data from all services (users, RTDB, Firestore, Storage, IAM)",
    )
    listing.add_argument(
        "--list-users", action="store_true",
        help="List Firebase Auth users",
    )
    listing.add_argument(
        "--lookup-user",
        help="Look up a single user by email address",
    )
    listing.add_argument(
        "--list-rtdb", action="store_true",
        help="List Realtime Database instances",
    )
    listing.add_argument(
        "--list-firestore", action="store_true",
        help="List Firestore databases and their root collections",
    )
    listing.add_argument(
        "--list-storage", action="store_true",
        help="List files in Cloud Storage buckets",
    )
    listing.add_argument(
        "--list-iam", action="store_true",
        help="List service accounts and project info",
    )

    # User modification
    modify = parser.add_argument_group("user modification")
    modify.add_argument(
        "--update-user",
        help="UID of the user to update (requires at least one --set-* flag)",
    )
    modify.add_argument(
        "--set-email",
        help="Set the user's email address",
    )
    modify.add_argument(
        "--set-display-name",
        help="Set the user's display name",
    )
    modify.add_argument(
        "--set-password",
        help="Set the user's password",
    )
    modify.add_argument(
        "--set-phone",
        help="Set the user's phone number",
    )
    modify.add_argument(
        "--set-disabled", choices=["true", "false"],
        help="Enable or disable the user account",
    )
    modify.add_argument(
        "--create-user", nargs=2, metavar=("EMAIL", "PASSWORD"),
        help="Create a new user with email and password",
    )
    modify.add_argument(
        "--delete-user",
        help="Delete a user by UID",
    )

    # Permissions
    parser.add_argument(
        "--check-permissions", action="store_true",
        help="Check what IAM permissions the service account has (no data is read or modified)",
    )

    # Options
    options = parser.add_argument_group("options")
    options.add_argument(
        "--max-users", type=int, default=100,
        help="Maximum number of users to list (default: 100)",
    )
    options.add_argument(
        "--max-files", type=int, default=100,
        help="Maximum number of storage files to list (default: 100)",
    )
    options.add_argument(
        "--bucket",
        help="Storage bucket name (default: PROJECT.appspot.com)",
    )
    options.add_argument(
        "--json", action="store_true",
        help="Output raw JSON instead of formatted text",
    )
    options.add_argument(
        "--proxy", "-x",
        help="Proxy for HTTP requests (e.g., http://127.0.0.1:8080)",
    )

    args = parser.parse_args()

    # Default to --list-users if no command is specified
    has_command = any([
        args.list_all, args.list_users, args.lookup_user, args.list_rtdb,
        args.list_firestore, args.list_storage, args.list_iam, args.check_permissions,
        args.update_user, args.create_user, args.delete_user,
    ])
    if not has_command:
        args.list_users = True

    return args


def resolve_private_key(raw: str) -> str:
    """Read private key from file path or inline string."""
    key_path = Path(raw)
    if key_path.exists() and key_path.is_file():
        private_key = key_path.read_text(encoding="utf-8")
    else:
        private_key = raw

    if "\\n" in private_key:
        private_key = private_key.replace("\\n", "\n")

    if "-----BEGIN" not in private_key:
        error("Private key must be PEM-encoded (-----BEGIN PRIVATE KEY-----)")
        sys.exit(1)

    return private_key


def resolve_project_id(email: str, explicit_id: str = None) -> str:
    """Extract project ID from service account email or use explicit value."""
    if explicit_id:
        return explicit_id

    if ".iam.gserviceaccount.com" in email:
        return email.split("@")[1].replace(".iam.gserviceaccount.com", "")
    elif "@appspot.gserviceaccount.com" in email:
        return email.split("@")[0]

    error("Could not extract project ID from service account email. Use --project-id")
    sys.exit(1)


def cmd_list_users(access_token: str, project_id: str, args, proxies: dict):
    """List Firebase Auth users."""
    info(f"Listing users (max {args.max_users})...")
    users = list_users(access_token, project_id, args.max_users, proxies)

    if not users:
        warn("No users found (or access denied)")
        return

    if args.json:
        print(json.dumps(users, indent=2))
    else:
        info(f"Found {len(users)} user(s):")
        print("=" * 60)
        for i, user in enumerate(users, 1):
            print(f"\nUser {i}:")
            print(format_user(user))
            if i < len(users):
                print("-" * 40)
        print(f"\nTotal: {len(users)} user(s)")


def cmd_list_rtdb(access_token: str, project_id: str, args, proxies: dict):
    """List RTDB instances and read root keys from all URL variants."""
    info("Listing Realtime Database instances...")
    instances = list_rtdb_instances(access_token, project_id, proxies)

    if args.json:
        print(json.dumps(instances, indent=2))
    else:
        print(format_rtdb_instances(instances))

    # Read root keys from all known URL variants
    db_urls = get_default_rtdb_urls(project_id)
    # Also add URLs from discovered instances
    for inst in instances:
        inst_url = inst.get("databaseUrl", "")
        if inst_url and inst_url not in db_urls:
            db_urls.append(inst_url)

    info(f"Reading root keys from {len(db_urls)} RTDB URL(s)...")
    for db_url in db_urls:
        info(f"Trying {db_url}...")
        data = read_rtdb(access_token, db_url, proxies=proxies)
        if data:
            if args.json:
                print(json.dumps({"url": db_url, "data": data}, indent=2))
            else:
                print(format_rtdb_data(data, db_url))
        else:
            warn(f"No data or not accessible at {db_url}")


def cmd_list_firestore(access_token: str, project_id: str, args, proxies: dict):
    """List Firestore databases and their root collections."""
    info("Listing Firestore databases...")
    databases = list_firestore_databases(access_token, project_id, proxies)

    if args.json:
        result = {"databases": databases, "collections": {}}
        for db in databases:
            db_name = db.get("name", "").split("/")[-1]
            collections = list_firestore_collections(access_token, project_id, db_name, proxies)
            result["collections"][db_name] = collections
        print(json.dumps(result, indent=2))
    else:
        print(format_firestore_databases(databases))

        for db in databases:
            db_name = db.get("name", "").split("/")[-1]
            info(f"Listing collections in '{db_name}'...")
            collections = list_firestore_collections(access_token, project_id, db_name, proxies)
            print(format_firestore_collections(collections, db_name))


def cmd_list_storage(access_token: str, project_id: str, args, proxies: dict):
    """List Cloud Storage files from all bucket variants."""
    if args.bucket:
        buckets = [args.bucket]
    else:
        buckets = get_default_buckets(project_id)

    for bucket in buckets:
        info(f"Listing files in bucket '{bucket}' (max {args.max_files})...")
        files = list_storage_files(access_token, project_id, bucket, args.max_files, proxies)

        if args.json:
            print(json.dumps({"bucket": bucket, "files": files}, indent=2))
        else:
            print(format_storage_files(files, bucket))
        print()


def cmd_list_iam(access_token: str, project_id: str, args, proxies: dict):
    """List service accounts."""
    info("Listing service accounts...")
    accounts = list_service_accounts(access_token, project_id, proxies)
    if args.json:
        print(json.dumps(accounts, indent=2))
    else:
        print(format_service_accounts(accounts))


def main():
    args = parse_args()

    private_key = resolve_private_key(args.private_key)
    project_id = resolve_project_id(args.service_account, args.project_id)

    proxies = None
    if args.proxy:
        proxies = {"http": args.proxy, "https": args.proxy}

    info(f"Project: {project_id}")
    info(f"Service Account: {args.service_account}")
    print()

    # Authenticate
    info("Obtaining access token...")
    access_token = get_access_token(args.service_account, private_key, proxies)
    info("Access token obtained successfully")
    print()

    # Check permissions mode
    if args.check_permissions:
        info("Checking service account permissions...")
        check_permissions(access_token, project_id, proxies)
        return

    # Update user
    if args.update_user:
        updates = {}
        if args.set_email:
            updates["email"] = args.set_email
        if args.set_display_name:
            updates["displayName"] = args.set_display_name
        if args.set_password:
            updates["password"] = args.set_password
        if args.set_phone:
            updates["phoneNumber"] = args.set_phone
        if args.set_disabled is not None:
            updates["disableUser"] = args.set_disabled == "true"

        if not updates:
            error("--update-user requires at least one --set-* flag")
            sys.exit(1)

        info(f"Updating user {args.update_user}...")
        info(f"Changes: {', '.join(f'{k}={v}' for k, v in updates.items())}")
        result = update_user(access_token, project_id, args.update_user, updates, proxies)
        if result:
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                info("User updated successfully.")
                updated = lookup_user(access_token, project_id, result.get("email", ""), proxies)
                if updated:
                    print(format_user(updated))
        return

    # Create user
    if args.create_user:
        email, password = args.create_user
        info(f"Creating user {email}...")
        result = create_user(
            access_token, project_id, email, password,
            display_name=args.set_display_name, proxies=proxies,
        )
        if result:
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                info("User created successfully.")
                uid = result.get("localId", "N/A")
                print(f"  UID: {uid}")
                print(f"  Email: {email}")
        return

    # Delete user
    if args.delete_user:
        info(f"Deleting user {args.delete_user}...")
        if delete_user(access_token, project_id, args.delete_user, proxies):
            info("User deleted successfully.")
        return

    # Listing commands
    run_all = args.list_all

    if args.lookup_user:
        info(f"Looking up user: {args.lookup_user}")
        user = lookup_user(access_token, project_id, args.lookup_user, proxies)
        if not user:
            warn("User not found.")
        elif args.json:
            print(json.dumps(user, indent=2))
        else:
            print(format_user(user))
        print()

    if run_all or args.list_users:
        cmd_list_users(access_token, project_id, args, proxies)
        print()

    if run_all or args.list_rtdb:
        cmd_list_rtdb(access_token, project_id, args, proxies)
        print()

    if run_all or args.list_firestore:
        cmd_list_firestore(access_token, project_id, args, proxies)
        print()

    if run_all or args.list_storage:
        cmd_list_storage(access_token, project_id, args, proxies)
        print()

    if run_all or args.list_iam:
        cmd_list_iam(access_token, project_id, args, proxies)
        print()
