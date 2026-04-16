#!/usr/bin/env python3
"""Reinstall all Helm charts on the current Kubernetes cluster.

This script triggers a rollback to the current revision for every Helm release,
effectively reapplying all resources. Useful when CRDs or other resources were
accidentally deleted.
"""

import argparse
import json
import re
import subprocess
import sys


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    """Run a command and return the result."""
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def helm_cmd(base: list[str], context: str | None) -> list[str]:
    """Prepend --kube-context if a context is specified."""
    if context:
        return ["helm", "--kube-context", context] + base
    return ["helm"] + base


def is_excluded(namespace: str, patterns: list[str]) -> bool:
    """Check if a namespace matches any exclusion regex pattern."""
    return any(re.search(p, namespace) for p in patterns)


def is_included(namespace: str, patterns: list[str]) -> bool:
    """Check if a namespace matches any inclusion regex pattern. Returns True if no patterns given."""
    if not patterns:
        return True
    return any(re.search(p, namespace) for p in patterns)


def is_included(namespace: str, patterns: list[str]) -> bool:
    """Check if a namespace matches any inclusion regex pattern. Returns True if no patterns given."""
    if not patterns:
        return True
    return any(re.search(p, namespace) for p in patterns)


def get_releases(context: str | None) -> list[tuple[str, str]]:
    """Return a list of (namespace, name) tuples for all Helm releases."""
    result = run(helm_cmd(["list", "--all-namespaces", "-o", "json"], context))
    if result.returncode != 0:
        print(f"Error listing releases: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    releases_data = json.loads(result.stdout) if result.stdout.strip() else []
    return [(r["namespace"], r["name"]) for r in releases_data]


def get_current_revision(namespace: str, name: str, context: str | None) -> str | None:
    """Get the current revision number for a release."""
    result = run(helm_cmd(["history", name, "--namespace", namespace, "-o", "json"], context))
    if result.returncode != 0:
        print(f"  Warning: could not get history for {name}: {result.stderr.strip()}", file=sys.stderr)
        return None

    history = json.loads(result.stdout)
    if not history:
        print(f"  Warning: no history for {name}", file=sys.stderr)
        return None

    latest = max(history, key=lambda r: r["revision"])
    return str(latest["revision"])


def rollback(namespace: str, name: str, revision: str, context: str | None) -> bool:
    """Rollback a release to the given revision."""
    result = run(helm_cmd(["rollback", name, revision, "--namespace", namespace], context))
    return result.returncode == 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Reapply all Helm charts on a Kubernetes cluster")
    parser.add_argument("-c", "--context", help="Kubernetes context to use")
    parser.add_argument("-t", "--try", dest="dry_run", action="store_true", help="Show releases and versions without rolling back")
    parser.add_argument("-e", "--exclude", action="append", default=[], help="Regex pattern for namespaces to exclude (repeatable)")
    parser.add_argument("-i", "--include", action="append", default=[], help="Regex pattern for namespaces to include (repeatable); if specified, only matching namespaces are processed")
    args = parser.parse_args()

    releases = get_releases(args.context)
    if not releases:
        print("No Helm releases found on the cluster.")
        return

    print(f"Found {len(releases)} release(s) to reapply:\n")

    success_count = 0
    fail_count = 0
    excluded_count = 0
    filtered_count = 0

    for namespace, name in releases:
        if is_excluded(namespace, args.exclude):
            print(f"Skipping {namespace}/{name}... EXCLUDED")
            excluded_count += 1
            continue

        if not is_included(namespace, args.include):
            print(f"Skipping {namespace}/{name}... NOT INCLUDED")
            filtered_count += 1
            continue

        if not is_included(namespace, args.include):
            print(f"Skipping {namespace}/{name}... NOT INCLUDED")
            filtered_count += 1
            continue

        print(f"Processing {namespace}/{name}...", end=" ")
        revision = get_current_revision(namespace, name, args.context)
        if revision is None:
            print("SKIPPED")
            fail_count += 1
            continue

        if args.dry_run:
            print(f"WOULD rollback to revision {revision}")
            success_count += 1
            continue

        if rollback(namespace, name, revision, args.context):
            print(f"OK (rolled back to revision {revision})")
            success_count += 1
        else:
            print("FAILED")
            fail_count += 1

    if args.dry_run:
        print(f"\nDry run: {success_count} release(s) would be rolled back, {fail_count} skipped, {excluded_count} excluded, {filtered_count} not included.")
    else:
        print(f"\nDone: {success_count} succeeded, {fail_count} failed, {excluded_count} excluded, {filtered_count} not included.")


if __name__ == "__main__":
    main()
