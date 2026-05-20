#!/usr/bin/env python3
"""
VTEX Customer Data Migration Starter Toolkit -- Cleanup

Author: Alfonso Suarez (@alfonsosuarez)

Reverse-dependency cleanup of records created by customer_starter_importer.
Reads a previous load report and DELETEs everything in the right order.

Usage:
  python3 scripts/cleanup_starter_load.py --env dev \\
    --report reports/starter_load_dev_20260519_182900.json

  # Skip prompt:
  python3 scripts/cleanup_starter_load.py --env dev --report <path> --yes
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from customer_starter_importer import load_envs


async def delete_record(session, host, headers, entity, doc_id, parent_org_id=None):
    if entity in ("B2B-ORG", "B2B-CHILD"):
        # Cascade=true so children/scopes go with the parent.
        url = (
            f"{host}/api/organization-units/v1/{doc_id}?cascade=true"
        )
    elif entity == "B2B-SCOPE":
        # Scopes are deleted as part of the org unit deletion
        return None
    elif entity == "BUYER-USER":
        # Detach the user from the OU first; the underlying VTEX-Id record
        # has no public hard-delete (see docs/USERS_AND_IDENTITY.md). We do
        # what we can, which is sever the OU attachment so the record stops
        # appearing in the org's user list.
        if not parent_org_id:
            return None
        url = f"{host}/api/vtexid/organization-units/{parent_org_id}/users"
        async with session.request(
            "DELETE", url, headers=headers, json={"userIds": [doc_id]},
        ) as r:
            return r.status
    else:
        url = f"{host}/api/dataentities/{entity}/documents/{doc_id}"
    async with session.delete(url, headers=headers) as r:
        return r.status


async def main_async(args):
    envs = load_envs()
    env_cfg = envs[args.env]

    with open(args.report) as f:
        report = json.load(f)

    headers = {
        "X-VTEX-API-AppKey": env_cfg["app_key"],
        "X-VTEX-API-AppToken": env_cfg["app_token"],
        "Accept": "application/json",
    }

    targets = []  # list of (org_label, parent_org_id, [(entity, doc_id, label), ...])
    for org in report.get("organizations", []):
        ids = org.get("created_ids", {}) or {}
        parent_org_id = ids.get("B2B-ORG")
        # Reverse dependency order: detach buyer user -> ADs -> children
        # -> Parent Org -> CL.
        # (Cascade on parent will catch children too, but we delete children
        # first explicitly so a partial parent-delete doesn't orphan them.)
        order = []
        if ids.get("BUYER-USER"):
            order.append(("BUYER-USER", ids["BUYER-USER"], "BUYER-USER"))
        for k, v in ids.items():
            if k.startswith("AD-"):
                order.append(("AD", v, k))
        for k, v in ids.items():
            if k.startswith("B2B-CHILD-"):
                order.append(("B2B-CHILD", v, k))
        order.append(("B2B-ORG", parent_org_id, "B2B-ORG"))
        order.append(("CL", ids.get("CL"), "CL"))
        targets.append((
            org.get("target_id", "?"),
            parent_org_id,
            [(e, d, label) for (e, d, label) in order if d],
        ))

    total = sum(len(items) for _, _, items in targets)
    print(f"\n  Will DELETE {total} record(s) across {len(targets)} organization(s):")
    for label, _, items in targets:
        print(f"    Org {label}: {len(items)} record(s)")
    print()

    if not args.yes:
        confirm = input("  Type 'yes' to confirm deletion: ")
        if confirm.strip().lower() != "yes":
            print("  Aborted.")
            return

    print()
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as s:
        deleted = 0
        failed = 0
        for label, parent_org_id, items in targets:
            for entity, doc_id, key in items:
                status = await delete_record(
                    s, env_cfg["host"], headers, entity, doc_id,
                    parent_org_id=parent_org_id,
                )
                if status is None:
                    continue
                ok = status in (200, 204)
                tag = "OK  " if ok else "FAIL"
                print(f"    [{tag}]  {label}  {key:<10s}  HTTP {status}")
                deleted += int(ok)
                failed += int(not ok)
    print()
    print(f"  Deleted: {deleted}   Failed: {failed}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", required=True)
    parser.add_argument("--report", required=True,
                        help="Path to a starter_load_*.json report")
    parser.add_argument("--yes", action="store_true",
                        help="Skip the confirmation prompt")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
