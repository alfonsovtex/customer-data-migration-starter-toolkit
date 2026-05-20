#!/usr/bin/env python3
"""
VTEX Customer Data Migration Starter Toolkit -- Update API Specs

Author: Alfonso Suarez (@alfonsosuarez)

Refreshes the OpenAPI specifications used by this toolkit so the docs and
the agent skills can stay current as VTEX evolves its APIs.

Source of truth: https://github.com/vtex/openapi-schemas
This is VTEX's official OpenAPI repo; the dev portal at
https://developers.vtex.com/ is rendered from these same JSON files.
We pull the raw JSONs directly so we always get the authoritative spec
and avoid the occasional rendering bugs in the portal.

Specs we track (Buyer Portal scope-based model only):
  - Master Data v1                Customer profile (CL) + addresses (AD)
  - Organization Units API        OU hierarchy + scopes + user attach
  - VTEX ID API                   Storefront user creation (login users)
  - Logistics API                 Pickup points (named locations)
  - Catalog API                   Product collections (catalog scopes)
  - Buying Policies API           Trade policies / payment configuration

Usage:
  python3 scripts/update_api_specs.py            # download fresh
  python3 scripts/update_api_specs.py --diff     # only show what changed
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APISPEC_DIR = ROOT / "apispec"

# Each entry: local filename -> (github filename in vtex/openapi-schemas,
#                                 fallback dev-portal URL).
# GitHub raw is primary; dev portal is fallback in case the repo is
# renamed or temporarily unavailable.
GITHUB_RAW = "https://raw.githubusercontent.com/vtex/openapi-schemas/master"
PORTAL = "https://developers.vtex.com/api/openapi"

OPENAPI_SOURCES = {
    "masterdata-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20MasterData%20API%20-%20v10.2.json",
        f"{PORTAL}/masterdata-api",
    ),
    "organization-units-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20Organization%20Units%20API.json",
        f"{PORTAL}/organization-units-api",
    ),
    "vtexid-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20VTEX%20ID%20API.json",
        f"{PORTAL}/vtex-id-api",
    ),
    "logistics-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20Logistics%20API.json",
        None,
    ),
    "catalog-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20Catalog%20API.json",
        None,
    ),
    "buying-policies-api.json": (
        f"{GITHUB_RAW}/VTEX%20-%20Buying%20Policies%20API.json",
        None,
    ),
}


def download(url: str, dest: Path) -> int:
    """Download a JSON spec to dest. Returns size in bytes."""
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return len(data)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize_spec(path: Path) -> dict:
    with open(path) as f:
        spec = json.load(f)
    paths = spec.get("paths", {})
    components = (spec.get("components") or {}).get("schemas", {})
    return {
        "title": (spec.get("info") or {}).get("title", ""),
        "version": (spec.get("info") or {}).get("version", ""),
        "endpoint_count": len(paths),
        "schema_count": len(components),
        "sha256": sha256(path),
        "size_bytes": path.stat().st_size,
        "endpoints": sorted(paths.keys())[:10],  # first 10 paths for quick scan
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diff", action="store_true",
                        help="Compare current files against fresh downloads")
    args = parser.parse_args()

    APISPEC_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = APISPEC_DIR / "manifest.json"
    manifest = {
        "downloaded": datetime.utcnow().isoformat() + "Z",
        "specs": {},
    }

    print(f"\n  Updating API specs in: {APISPEC_DIR}")
    print(f"  Source of truth: github.com/vtex/openapi-schemas\n")
    for filename, urls in OPENAPI_SOURCES.items():
        primary, fallback = urls if isinstance(urls, tuple) else (urls, None)
        dest = APISPEC_DIR / filename
        old_sha = sha256(dest) if dest.exists() else None

        size = None
        used_url = primary
        last_err = None
        for url in (primary, fallback):
            if not url:
                continue
            try:
                size = download(url, dest)
                used_url = url
                break
            except Exception as e:
                last_err = e
        if size is None:
            print(f"  [FAIL]  {filename:30s}  {last_err}")
            continue

        new_sha = sha256(dest)
        if old_sha is None:
            changed = "(new)"
        elif old_sha != new_sha:
            changed = "(changed)"
        else:
            changed = "(same)"
        if args.diff and changed == "(same)":
            continue
        src_tag = "github" if used_url.startswith(GITHUB_RAW) else "portal"
        print(f"  [OK  ]  {filename:30s}  {size:>10,d} B  {changed:>10s}  ({src_tag})")

        manifest["specs"][filename] = summarize_spec(dest)
        manifest["specs"][filename]["source_url"] = used_url

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n  Manifest written: {manifest_path}")
    print()
    print("  Summary:")
    for name, info in manifest["specs"].items():
        print(f"    {name}: {info['endpoint_count']} endpoints, "
              f"{info['schema_count']} schemas, v{info['version']}")


if __name__ == "__main__":
    main()
