#!/usr/bin/env python3
"""
VTEX Customer Data Migration Starter Toolkit -- Importer

Author: Alfonso Suarez (@alfonsosuarez)

Out-of-the-box loader for B2B customer organizations into a vanilla VTEX
account. Touches only standard VTEX entities -- NO custom Master Data
schema is required.

What it loads (per organization):
  1. CL  (Client / customer profile)        standard MD V1 entity
  2. B2B Organization Unit                  /api/organization-units/v1
  3. Contract Scope                         links the org unit to the CL
  4. AD  (Address) x N                      standard MD V1 entity

What it does NOT load (those need custom schema -- the extended
toolkit, available on request, covers them):
  - AR  (Account Rules)         custom MD entity
  - DR  (Delivery Rules)        custom MD entity
  - customFieldSettings         custom MD entity (B2B custom fields)

Usage:
  # Generate sample data first:
  python3 scripts/generate_starter_accounts.py --count 5 --addresses 5

  # Then load it:
  python3 scripts/customer_starter_importer.py \\
    --env dev \\
    --files synthetic-data/

Reports go to ./reports/.
"""

import argparse
import asyncio
import csv
import json
import sys
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reference-implementation"))

from migration_engine import MigrationEngine, OrganizationResult
from adapters.vtex_adapter import VTEXAdapter


def load_envs():
    cfg_path = ROOT / "env.json"
    if not cfg_path.exists():
        raise SystemExit(
            f"env.json not found at {cfg_path}. Copy env.json.example or "
            f"fill in the existing one with your VTEX credentials."
        )
    with open(cfg_path) as f:
        cfg = json.load(f)
    account = cfg.get("account_name", "your-account")
    if account in ("your-account", "", None):
        raise SystemExit(
            "env.json has placeholder account_name. Edit env.json and set "
            "your real VTEX account_name (e.g. 'mystore')."
        )
    envs = {}
    for name, env_cfg in cfg.get("environments", {}).items():
        envs[name] = {
            "account": account,
            "host": env_cfg["host"].replace("{{account_name}}", account),
            "app_key": env_cfg["app_key"].replace("{{account_name}}", account),
            "app_token": env_cfg["app_token"],
        }
    return envs


def collect_files(paths: list) -> list:
    out = []
    for p in paths:
        path = Path(p)
        if path.is_file() and path.suffix == ".json":
            out.append(str(path))
        elif path.is_dir():
            for f in sorted(path.rglob("*.json")):
                # Skip manifest files
                if f.name == "manifest.json":
                    continue
                out.append(str(f))
    return out


def write_reports(results: list, env_name: str, host: str) -> tuple:
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    # JSON
    json_path = report_dir / f"starter_load_{env_name}_{ts}.json"
    with open(json_path, "w") as f:
        json.dump(
            {
                "env": env_name,
                "host": host,
                "mode": "starter (basic, no schema setup)",
                "generated": ts,
                "organizations": [
                    {
                        "source_id": r.source_id,
                        "target_id": r.target_id,
                        "success": r.success,
                        "total_time_ms": r.total_time_ms,
                        "created_ids": r.created_ids,
                        "steps": [asdict(s) for s in r.steps],
                        "failed_messages": r.failed_messages,
                    }
                    for r in results
                ],
            },
            f,
            indent=2,
        )

    # CSV summary (one row per organization).
    # company_name and org_unit_name are placed up front so a presenter
    # scanning the report mid-demo can find a record by name without
    # cracking open the JSON.
    csv_path = report_dir / f"starter_load_{env_name}_{ts}.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "company_name", "org_unit_name",
            "source_id", "target_id", "success", "total_time_ms",
            "cl_doc_id", "org_unit_id", "child_org_unit_count",
            "address_count", "buyer_user_id", "buyer_user_email",
            "verify_url"
        ])
        for r in results:
            cl = r.created_ids.get("CL", "")
            org = r.created_ids.get("B2B-ORG", "")
            company_name = r.created_ids.get("COMPANY-NAME", "")
            ou_name = r.created_ids.get("OU-NAME", "")
            addr_count = sum(1 for k in r.created_ids if k.startswith("AD-"))
            child_count = sum(1 for k in r.created_ids if k.startswith("B2B-CHILD-"))
            buyer_uid = r.created_ids.get("BUYER-USER", "")
            buyer_email = r.created_ids.get("BUYER-EMAIL", "")
            verify = (
                f"{host}/admin/contracts-management/contract/{cl}/profile"
                if cl else ""
            )
            w.writerow([
                company_name, ou_name,
                r.source_id, r.target_id, r.success, int(r.total_time_ms),
                cl, org, child_count, addr_count,
                buyer_uid, buyer_email,
                verify,
            ])

    return json_path, csv_path


async def main_async(args):
    envs = load_envs()
    if args.env not in envs:
        raise SystemExit(
            f"Unknown env '{args.env}'. Available: {list(envs.keys())}"
        )
    env_cfg = envs[args.env]

    files = collect_files(args.files)
    if not files:
        raise SystemExit(f"No .json files found in: {args.files}")

    print()
    print("  Customer Data Migration Starter Toolkit")
    print("  " + "=" * 60)
    print(f"  Environment:    {args.env} ({env_cfg['account']})")
    print(f"  Host:           {env_cfg['host']}")
    print(f"  App Key:        {env_cfg['app_key']}")
    print(f"  Files to load:  {len(files)}")
    print(f"  Concurrency:    {args.concurrency}")
    print(f"  Test prefix:    {args.test_prefix}")
    print(f"  Mode:           STARTER -- basic, no schema setup needed")
    print(f"                  Loads CL + Org Unit + Scopes + AD")
    print(f"                  Child Org Units / parent: {args.child_org_units}")
    print(f"                  Attach address scope:     {args.attach_address_scope}")
    print(f"                  Create buyer users:       {args.create_buyer_users}")
    if args.demo_price_tables:
        print(f"                  Demo price tables:        {args.demo_price_tables}")
    if args.demo_payment_systems:
        print(f"                  Demo payment systems:     {args.demo_payment_systems}")
    print(f"                  Skips AR, DR, customFieldSettings (custom MD)")
    print()

    adapter = VTEXAdapter(
        host=env_cfg["host"],
        app_key=env_cfg["app_key"],
        app_token=env_cfg["app_token"],
        test_prefix=args.test_prefix,
    )
    price_table_ids = (
        [s.strip() for s in args.demo_price_tables.split(",") if s.strip()]
        if args.demo_price_tables else []
    )
    payment_system_ids = (
        [s.strip() for s in args.demo_payment_systems.split(",") if s.strip()]
        if args.demo_payment_systems else []
    )
    engine = MigrationEngine(
        adapter,
        concurrency=args.concurrency,
        test_prefix=args.test_prefix,
        skip_b2b=False,
        skip_account_rules=True,
        skip_delivery_rules=True,
        skip_custom_fields=True,
        child_org_units=args.child_org_units,
        attach_address_scope=args.attach_address_scope,
        demo_price_table_ids=price_table_ids,
        demo_payment_system_ids=payment_system_ids,
        create_buyer_users=args.create_buyer_users,
    )

    t0 = time.perf_counter()
    results = await engine.run(files, cleanup=False)
    elapsed = time.perf_counter() - t0

    ok = sum(1 for r in results if r.success)
    failed = len(results) - ok
    total_addresses = sum(
        sum(1 for k in r.created_ids if k.startswith("AD-")) for r in results
    )

    print()
    print("  Results")
    print("  -------")
    for r in results:
        cl = r.created_ids.get("CL", "?")[:8]
        org = r.created_ids.get("B2B-ORG", "?")[:8]
        ads = sum(1 for k in r.created_ids if k.startswith("AD-"))
        name = r.created_ids.get("COMPANY-NAME", "")[:28]
        tag = "OK  " if r.success else "FAIL"
        print(f"    [{tag}]  {name:<28}  tgt={r.target_id:>12}  "
              f"cl={cl}  org={org}  addr={ads}  {r.total_time_ms/1000:.1f}s")

    print()
    print(f"  Organizations: {ok}/{len(results)} succeeded ({failed} failed)")
    print(f"  Addresses:     {total_addresses}")
    print(f"  Wall time:     {elapsed:.1f}s")

    json_path, csv_path = write_reports(results, args.env, env_cfg["host"])
    print()
    print(f"  Reports:")
    print(f"    {json_path}")
    print(f"    {csv_path}")
    print()
    print("  Verify in the VTEX Admin:")
    print(f"    {env_cfg['host']}/admin/contracts-management")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", required=True,
                        help="Environment name from env.json (e.g. dev, stage)")
    parser.add_argument("--files", nargs="+", required=True,
                        help="JSON file(s) or director(y/ies) of synthetic accounts")
    parser.add_argument("--concurrency", type=int, default=10,
                        help="Concurrent organizations to process (default: 10)")
    parser.add_argument("--test-prefix", default="99",
                        help="Prefix added to source IDs to make test IDs (default: 99)")
    parser.add_argument("--child-org-units", type=int, default=2,
                        help="Number of child Org Units (departments) to create "
                             "under each parent. Set 0 to disable. Default: 2")
    parser.add_argument("--attach-address-scope", action="store_true", default=True,
                        help="Bind created AD documentIds to the parent Org "
                             "Unit's `addresses` scope so they show up in "
                             "Admin (default: on)")
    parser.add_argument("--no-attach-address-scope", dest="attach_address_scope",
                        action="store_false",
                        help="Disable address-scope binding")
    parser.add_argument("--demo-price-tables", default="",
                        help="Comma-separated trade-policy / price-table IDs "
                             "to attach to each Org Unit (e.g. '1,2'). "
                             "Optional — placeholders only.")
    parser.add_argument("--demo-payment-systems", default="",
                        help="Comma-separated paymentSystemIds to attach to "
                             "each Org Unit. Optional — placeholders only.")
    parser.add_argument("--create-buyer-users", action="store_true", default=True,
                        help="Create one storefront login user per "
                             "organization and attach to the parent Org Unit. "
                             "Default: ON.")
    parser.add_argument("--no-create-buyer-users", dest="create_buyer_users",
                        action="store_false",
                        help="Skip buyer-user creation (no orphan VTEX-Id "
                             "records left behind)")
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
