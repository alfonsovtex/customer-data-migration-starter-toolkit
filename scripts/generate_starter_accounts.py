#!/usr/bin/env python3
"""
VTEX Customer Data Migration Starter Toolkit -- Synthetic Data Generator

Author: Alfonso Suarez (@alfonsosuarez)

Generates realistic mock B2B customer organization JSON files for the
starter toolkit. The output format is intentionally minimal -- it only
includes the fields the basic-mode importer reads (CL fields + addresses).

It does NOT include AR or DR fields. If you need those, the extended
toolkit (available on request) ships its own generator.

Usage:
  python3 scripts/generate_starter_accounts.py            # default: 5 small accounts
  python3 scripts/generate_starter_accounts.py --count 10 --addresses 5
  python3 scripts/generate_starter_accounts.py --tier-mix              # 3 small + 2 medium
"""

import argparse
import json
import random
import string
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

US_LOCS = [
    ("ATLANTA", "GA", "30301"),
    ("AUSTIN", "TX", "73301"),
    ("BOSTON", "MA", "02108"),
    ("CHARLOTTE", "NC", "28201"),
    ("CHICAGO", "IL", "60601"),
    ("DALLAS", "TX", "75201"),
    ("DENVER", "CO", "80201"),
    ("HOUSTON", "TX", "77001"),
    ("INDIANAPOLIS", "IN", "46201"),
    ("LAS VEGAS", "NV", "89101"),
    ("LOS ANGELES", "CA", "90001"),
    ("MIAMI", "FL", "33101"),
    ("NEW YORK", "NY", "10001"),
    ("PHILADELPHIA", "PA", "19101"),
    ("PHOENIX", "AZ", "85001"),
    ("PORTLAND", "OR", "97201"),
    ("RALEIGH", "NC", "27601"),
    ("SAN FRANCISCO", "CA", "94101"),
    ("SEATTLE", "WA", "98101"),
    ("TAMPA", "FL", "33601"),
]

COMPANY_PREFIXES = [
    "ACME", "ATLANTIC", "BEACON", "CATALYST", "CENTRAL", "GLOBAL",
    "HORIZON", "METRO", "NATIONAL", "NEXUS", "PACIFIC", "PINNACLE",
    "PREMIER", "SENTINEL", "SUMMIT", "SYNERGY", "UNITED", "VANGUARD",
    "VERTEX", "WESTERN",
]

COMPANY_SUFFIXES = [
    "ASSOCIATES", "CONSULTING", "CORPORATION", "DYNAMICS", "ENTERPRISES",
    "GROUP", "HOLDINGS", "INDUSTRIES", "LOGISTICS", "PARTNERS", "SERVICES",
    "SOLUTIONS", "SUPPLY CO", "SYSTEMS", "TECHNOLOGIES",
]

STREETS = [
    "MAIN ST", "OAK AVE", "MAPLE DR", "CEDAR LN", "ELM ST",
    "BIRCH BLVD", "PINE WAY", "HIGHLAND DR", "PARK AVE", "ENTERPRISE WAY",
    "INDUSTRIAL BLVD", "CORPORATE DR", "BUSINESS PKWY", "COMMERCE ST",
]

DEPARTMENT_NAMES = [
    "Procurement", "Operations", "Engineering", "Finance", "HR",
    "Marketing", "Sales", "IT", "R&D", "Logistics", "Facilities",
]

# Realistic recipient labels used to make synthetic addresses look like
# actual B2B delivery destinations rather than 5x the company name.
BILLING_RECIPIENT_ROLES = [
    "Accounts Payable",
    "Finance Department",
    "Billing Office",
]

SHIPPING_RECIPIENT_ROLES = [
    "Receiving Dock",
    "Mailroom",
    "Front Desk",
    "Shipping & Receiving",
    "Loading Dock",
    "Stockroom",
]

CONTACT_FIRST_NAMES = [
    "Alex", "Casey", "Drew", "Jamie", "Jordan", "Morgan", "Pat",
    "Quinn", "Riley", "Sam", "Skylar", "Taylor",
]

CONTACT_LAST_NAMES = [
    "Anderson", "Brown", "Clarke", "Davis", "Evans", "Garcia",
    "Hernandez", "Johnson", "Lee", "Martinez", "Patel", "Robinson",
    "Singh", "Smith", "Thompson", "Wilson",
]


def make_contact_name(rng: random.Random) -> str:
    return f"{rng.choice(CONTACT_FIRST_NAMES)} {rng.choice(CONTACT_LAST_NAMES)}"


def make_company_name(rng: random.Random) -> str:
    suffix_letters = "".join(rng.choices(string.ascii_uppercase, k=3))
    return f"{rng.choice(COMPANY_PREFIXES)} {rng.choice(COMPANY_SUFFIXES)} {suffix_letters}"


def build_account(account_id: str, num_addresses: int,
                   num_departments: int = 2,
                   run_id: str = "") -> list:
    rng = random.Random(account_id)
    company = make_company_name(rng)
    today = datetime.utcnow().date().isoformat()
    departments = rng.sample(DEPARTMENT_NAMES, min(num_departments, len(DEPARTMENT_NAMES)))
    # Stamp each generation with a per-run id so re-running the generator
    # always produces fresh buyer emails (which avoids HTTP 409 on user
    # creation in subsequent imports). Bundled samples are stamped at
    # build time and re-importing them will hit the 409 soft-skip path,
    # which is logged but doesn't break the load.
    buyer_email_local = f"buyer-{account_id}-{run_id}" if run_id else f"buyer-{account_id}"

    # Canonical VTEX B2B CL fields only -- see docs/DATA_MODEL.md.
    # `sourceAccountId`, `buyerEmail`, `departments`, and `createDate`
    # are toolkit-meta fields used by the importer; they are NOT
    # written to the CL document.
    cl_record = {
        "messageType": "Master Data CL",
        "sourceAccountId": account_id,
        "email": f"{account_id}@starter-test.com",
        "buyerEmail": f"{buyer_email_local}@poc-test.com",
        "firstName": company.split()[0],
        "lastName": " ".join(company.split()[1:]),
        "isCorporate": True,
        "corporateName": company,
        "tradeName": company,
        "corporateDocument": account_id,
        "document": account_id,
        "documentType": "accountNumber",
        "approved": True,
        "businessPhone": f"555{rng.randint(1000000, 9999999)}",
        "isNewsletterOptIn": False,
        "createDate": today,
        "departments": departments,
        "restrictions": {"vtex.payments": {"paymentSystemIds": []}},
    }

    # Tier A: emit 1 billing + (N-1) shipping addresses so SIs see the
    # billing/shipping distinction without needing custom MD fields.
    # All ADs use addressType="commercial" (the standard B2B value);
    # the role + named recipient give each address its own identity.
    address_objs = []
    total = max(1, num_addresses)
    used_shipping_roles = []
    for seq in range(1, total + 1):
        city, state, postal = rng.choice(US_LOCS)
        contact = make_contact_name(rng)
        if seq == 1:
            role = "billing"
            recipient_role = rng.choice(BILLING_RECIPIENT_ROLES)
            label = f"Billing - {recipient_role}"
        else:
            role = "shipping"
            # Avoid repeating the same shipping role on the same account.
            available = [r for r in SHIPPING_RECIPIENT_ROLES if r not in used_shipping_roles]
            if not available:
                available = SHIPPING_RECIPIENT_ROLES
            recipient_role = rng.choice(available)
            used_shipping_roles.append(recipient_role)
            label = f"Shipping {seq - 1} - {recipient_role}"
        # receiverName mixes a contact person with the receiver role so
        # the AD looks like a real delivery destination, not company name x N.
        receiver = f"{contact} ({recipient_role})"
        address_objs.append(
            {
                "addressSequence": seq,
                "masterDataAD": {
                    "addressType": "commercial",
                    "addressName": label,
                    "addressLabel": label,
                    "addressRole": role,
                    "recipientRole": recipient_role,
                    "isValidated": "true",
                    "addressOverriden": "false",
                    "accountNumber": int("".join(c for c in account_id if c.isdigit()) or 0),
                    "addressSequence": seq,
                    "receiverName": receiver,
                    "street": f"{rng.randint(100, 9999)} {rng.choice(STREETS)}",
                    "complement": "",
                    "city": city,
                    "state": state,
                    "postalCode": postal,
                    "neighborhood": "",
                    "country": "USA",
                    "geoCode": 0,
                    "poBox": "false",
                    "dunsNumber": 0,
                    "isActive": "true",
                    "rdi": "Commercial",
                    "createDate": today,
                },
            }
        )

    addr_record = {"messageType": "address", "addresses": address_objs}
    return [cl_record, addr_record]


def write_account(out_dir: Path, account_id: str, payload: list) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{account_id}.json"
    with open(path, "w") as f:
        json.dump(payload, f, indent=2)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=5,
                        help="Number of accounts to generate (default: 5)")
    parser.add_argument("--addresses", type=int, default=3,
                        help="Addresses per account (default: 3 = "
                             "1 billing + 2 shipping)")
    parser.add_argument("--departments", type=int, default=2,
                        help="Number of departments (child Org Units) per "
                             "account (default: 2)")
    parser.add_argument("--tier-mix", action="store_true",
                        help="Generate a mix: 3 small (3 addr) + 2 medium (10 addr)")
    parser.add_argument("--archetype-mix", action="store_true",
                        help="Generate 5 archetypal accounts (single-location, "
                             "SMB, regional distributor, multi-department "
                             "enterprise, national account). This is the "
                             "shape of the bundled sample-*.json files.")
    parser.add_argument("--output-dir", default=str(ROOT / "synthetic-data"),
                        help="Where to write the .json files (default: ./synthetic-data)")
    parser.add_argument("--prefix", default=None,
                        help="Account ID prefix (default: time-based 'STARTER')")
    args = parser.parse_args()

    out = Path(args.output_dir)
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    if out.exists():
        # Wipe + regenerate so each run is deterministic for the user
        for p in out.glob("**/*.json"):
            p.unlink()

    base_id = args.prefix or f"800{int(time.time()) % 100000:05d}"
    # plan items are (acct_id, num_addresses, tier_dir, num_departments, label)
    plan = []
    if args.archetype_mix:
        plan = [
            (f"{base_id}000",  1, "starter", 0, "single-location startup"),
            (f"{base_id}001",  3, "starter", 2, "standard SMB"),
            (f"{base_id}002",  8, "starter", 3, "regional distributor"),
            (f"{base_id}003",  5, "starter", 5, "multi-department enterprise"),
            (f"{base_id}004", 12, "starter", 4, "national account"),
        ]
    elif args.tier_mix:
        plan = (
            [(f"{base_id}{i:03d}", 3, "small", args.departments, "small")
             for i in range(3)]
            + [(f"{base_id}{100+i:03d}", 10, "medium", args.departments, "medium")
               for i in range(2)]
        )
    else:
        plan = [(f"{base_id}{i:03d}", args.addresses, "starter",
                 args.departments, "starter")
                for i in range(args.count)]

    # 6-char run id stamps the buyer emails so re-running the generator
    # always produces fresh emails (avoids HTTP 409 on user creation).
    run_id = f"{int(time.time()) % 1000000:06d}"

    files = []
    for acct_id, naddr, tier, ndept, label in plan:
        payload = build_account(acct_id, naddr,
                                 num_departments=ndept,
                                 run_id=run_id)
        path = write_account(out / tier, acct_id, payload)
        files.append((acct_id, naddr, tier, label, path))

    print()
    print(f"  Generated {len(files)} account(s):")
    print()
    print(f"  {'TIER':10s}  {'ACCOUNT_ID':12s}  {'ADDRS':>5s}  {'ARCHETYPE':30s}  PATH")
    print(f"  {'-'*10}  {'-'*12}  {'-'*5}  {'-'*30}  {'-'*60}")
    for acct, naddr, tier, label, path in files:
        try:
            rel = path.relative_to(ROOT)
        except ValueError:
            rel = path  # output-dir is outside repo root; show absolute
        print(f"  {tier:10s}  {acct:12s}  {naddr:>5d}  {label:30s}  {rel}")
    print()
    print(f"  Total addresses: {sum(n for _, n, _, _, _ in files)}")
    print()
    print("  Next step:")
    print(f"    python3 scripts/customer_starter_importer.py --env dev --files {out}")


if __name__ == "__main__":
    main()
