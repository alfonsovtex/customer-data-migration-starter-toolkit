#!/usr/bin/env python3
"""
Customer Data Migration Engine — Platform-Agnostic Reference Implementation

This engine handles the orchestration logic (parse → transform → chain → load)
while delegating actual API calls to a platform adapter. To port to a new platform,
implement a new adapter (see VTEXAdapter and SupabaseAdapter as examples).

Architecture:
  - Parse all data for an organization into memory before any API call
  - Create entities sequentially within an organization (dependency chain)
  - Parallelize across organizations (15-20 concurrent)
  - Retry with exponential backoff on transient errors

Usage:
  from migration_engine import MigrationEngine
  from adapters.vtex_adapter import VTEXAdapter

  adapter = VTEXAdapter(host="https://mystore.myvtex.com", app_key="...", app_token="...")
  engine = MigrationEngine(adapter, concurrency=20)
  results = await engine.run(["account1.json", "account2.json"])
"""

import asyncio
import json
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# Data models (platform-agnostic)
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    entity: str
    method: str
    status: int
    document_id: str
    time_ms: float
    retries: int = 0
    detail: str = ""
    error: str = ""


@dataclass
class OrganizationResult:
    source_id: str
    target_id: str
    total_time_ms: float = 0
    steps: list = field(default_factory=list)
    success: bool = True
    created_ids: dict = field(default_factory=dict)
    failed_messages: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# Platform Adapter Interface
# ---------------------------------------------------------------------------

class PlatformAdapter(ABC):
    """
    Abstract base for platform-specific API calls.
    Implement this for each target platform (VTEX, Supabase, Salesforce, etc.)
    """

    @abstractmethod
    async def create_client(self, data: dict) -> StepResult:
        """Create the root organization/client record. Returns DocumentId."""
        ...

    @abstractmethod
    async def create_account_rules(self, user_id: str, data: dict) -> StepResult:
        """Create account rules linked to the client."""
        ...

    @abstractmethod
    async def create_org_unit(self, user_id: str, name: str) -> StepResult:
        """Create B2B organization unit."""
        ...

    @abstractmethod
    async def create_contract_scope(self, org_unit_id: str, user_id: str) -> StepResult:
        """Associate contract scope with org unit."""
        ...

    async def create_org_unit_scope(self, org_unit_id: str, scope: str,
                                     ids: list) -> StepResult:
        """Add an arbitrary scope (priceTables, paymentSystemIds, addresses, ...)
        to an org unit. Default no-op so non-VTEX adapters don't have to
        implement it."""
        return StepResult(f"B2B-SCOPE-{scope}", "POST", 0, org_unit_id, 0, 0,
                          error="adapter does not implement create_org_unit_scope")

    async def move_org_unit(self, child_id: str, parent_id: str) -> StepResult:
        """Re-parent a child org unit. Default no-op."""
        return StepResult("B2B-MOVE", "PUT", 0, child_id, 0, 0,
                          error="adapter does not implement move_org_unit")

    async def create_storefront_user(self, email: str) -> StepResult:
        """Create a storefront login user. Default no-op."""
        return StepResult("USER", "POST", 0, "", 0, 0,
                          error="adapter does not implement create_storefront_user")

    async def attach_user_to_org_unit(self, ou_id: str, user_id: str) -> StepResult:
        """Attach a userId to an org unit. Default no-op."""
        return StepResult("USER-ATTACH", "POST", 0, user_id, 0, 0,
                          error="adapter does not implement attach_user_to_org_unit")

    async def detach_user_from_org_unit(self, ou_id: str, user_id: str) -> int:
        """Reverse of attach. Default no-op returning 0."""
        return 0

    @abstractmethod
    async def create_custom_fields(self, user_id: str, fields: list) -> StepResult:
        """Set custom field definitions for the organization."""
        ...

    @abstractmethod
    async def create_address(self, user_id: str, data: dict) -> StepResult:
        """Create an address record. Returns DocumentId for delivery rules."""
        ...

    @abstractmethod
    async def create_delivery_rules(self, address_id: str, data: dict) -> StepResult:
        """Create delivery rules linked to an address."""
        ...

    @abstractmethod
    async def delete_record(self, entity: str, doc_id: str) -> int:
        """Delete a record. Returns HTTP status."""
        ...

    async def initialize(self):
        """Called once before processing starts. Override for session setup."""
        pass

    async def shutdown(self):
        """Called after processing completes. Override for cleanup."""
        pass


# ---------------------------------------------------------------------------
# Data transformation (platform-agnostic)
# ---------------------------------------------------------------------------

def normalize_bool(raw: dict, key: str) -> bool:
    val = raw.get(key, "false")
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.lower() in ("true", "1", "yes")
    return bool(val)


def parse_organization_payload(filepath: str) -> dict:
    """
    Parse an organization JSON file into a structured dict.
    Expected format: array of records with messageType field.
    Adapt this function if your source format differs.
    """
    with open(filepath) as f:
        records = json.load(f)

    org = {"client": None, "rules": None, "addresses": [], "source_file": filepath}

    for record in records:
        msg_type = record.get("messageType", "")
        if msg_type == "Master Data CL":
            org["client"] = record
        elif msg_type == "Master Data AR":
            org["rules"] = record
        elif msg_type == "address":
            org["addresses"] = record.get("addresses", [])

        client = org.get("client") or {}
        org["source_id"] = client.get("sourceAccountId", "unknown")
    return org


# ---------------------------------------------------------------------------
# Migration Engine
# ---------------------------------------------------------------------------

B2B_CUSTOM_FIELDS = [
    {"name": "PO Number",   "enabled": True, "required": False, "level": "order", "type": "option"},
    {"name": "Cost Center",  "enabled": True, "required": False, "level": "order", "type": "option"},
    {"name": "Release",      "enabled": True, "required": False, "level": "order", "type": "option"},
    {"name": "Location",     "enabled": True, "required": False, "level": "order", "type": "option"},
]


class MigrationEngine:
    """
    Platform-agnostic migration orchestrator.

    Handles: parsing, transformation, dependency chaining, concurrency control.
    Delegates: actual API calls to the platform adapter.
    """

    def __init__(self, adapter: PlatformAdapter, concurrency: int = 20,
                 test_prefix: str = "99", skip_b2b: bool = False,
                 skip_account_rules: bool = False,
                 skip_delivery_rules: bool = False,
                 skip_custom_fields: bool = False,
                 child_org_units: int = 0,
                 attach_address_scope: bool = False,
                 demo_price_table_ids: list = None,
                 demo_payment_system_ids: list = None,
                 create_buyer_users: bool = False,
                 buyer_email_domain: str = "poc-test.com"):
        """
        Skip flags exist so the same engine can run in two modes:
          - "starter" (basic): only standard VTEX entities, no custom MD schema
            required. Use skip_account_rules + skip_delivery_rules +
            skip_custom_fields = True. Touches only CL + AD + Org Unit +
            Contract Scope.
          - "extended" (full): everything including custom MD
            entities (AR, DR, customFieldSettings). Requires schema setup
            on the target account.

        Tier A enrichment flags (starter only — opt-in):
          - child_org_units:        create N child Org Units under the parent
                                    (uses "departments" from CL data, falls back
                                    to numbered names). Default 0 = off.
          - attach_address_scope:   after addresses are created, attach their
                                    documentIds to the parent Org Unit's
                                    `addresses` scope so they show up in Admin.
          - demo_price_table_ids:   if set, attach as `priceTables` scope
                                    (placeholder demonstrating trade-policy
                                    binding). Should be valid trade-policy IDs
                                    on the target account; otherwise scope
                                    creation will still POST but be cosmetic.
          - demo_payment_system_ids: if set, attach as `paymentSystemIds` scope.
        """
        self.adapter = adapter
        self.concurrency = concurrency
        self.test_prefix = test_prefix
        self.skip_b2b = skip_b2b
        self.skip_account_rules = skip_account_rules
        self.skip_delivery_rules = skip_delivery_rules
        self.skip_custom_fields = skip_custom_fields
        self.child_org_units = max(0, int(child_org_units))
        self.attach_address_scope = attach_address_scope
        self.demo_price_table_ids = demo_price_table_ids or []
        self.demo_payment_system_ids = demo_payment_system_ids or []
        self.create_buyer_users = create_buyer_users
        self.buyer_email_domain = buyer_email_domain

    async def import_single_organization(self, org_data: dict,
                                          target_id: str) -> OrganizationResult:
        """Import one organization: sequential entity creation with dependency chaining."""
        result = OrganizationResult(source_id=org_data["source_id"], target_id=target_id)
        start = time.perf_counter()

        # 1. Create Client (root entity)
        step_cl = await self.adapter.create_client(org_data["client"])
        result.steps.append(step_cl)

        if step_cl.status not in (200, 201):
            result.success = False
            result.failed_messages.append({"entity": "CL", "error": step_cl.error})
            result.total_time_ms = (time.perf_counter() - start) * 1000
            return result

        user_id = step_cl.document_id
        result.created_ids["CL"] = user_id

        # Capture human-readable identifiers up front so the CSV report
        # has names a user can actually search for in the Admin without
        # having to crack open the JSON.
        trade_name = org_data["client"].get("tradeName", "")
        corporate_name = org_data["client"].get("corporateName", "")
        result.created_ids["COMPANY-NAME"] = trade_name or corporate_name or ""

        parent_org_id = ""
        # 2. B2B structures (optional, but standard VTEX endpoints)
        if not self.skip_b2b:
            org_name = f"{trade_name} Org Unit" if trade_name else f"Org Unit {user_id[:8]}"
            result.created_ids["OU-NAME"] = org_name

            step_org = await self.adapter.create_org_unit(user_id, org_name)
            result.steps.append(step_org)
            if step_org.document_id:
                parent_org_id = step_org.document_id
                result.created_ids["B2B-ORG"] = parent_org_id

                step_scope = await self.adapter.create_contract_scope(parent_org_id, user_id)
                result.steps.append(step_scope)

                if self.demo_price_table_ids:
                    step_pt = await self.adapter.create_org_unit_scope(
                        parent_org_id, "priceTables",
                        [str(x) for x in self.demo_price_table_ids],
                    )
                    result.steps.append(step_pt)

                if self.demo_payment_system_ids:
                    step_ps = await self.adapter.create_org_unit_scope(
                        parent_org_id, "paymentSystemIds",
                        [str(x) for x in self.demo_payment_system_ids],
                    )
                    result.steps.append(step_ps)

                if self.child_org_units > 0:
                    departments = org_data["client"].get("departments") or []
                    for i in range(self.child_org_units):
                        dept = (
                            departments[i] if i < len(departments)
                            else f"Department {i+1}"
                        )
                        # VTEX Org Unit names reject "/" and "&".
                        # Sanitize to alphanumeric + space + hyphen.
                        dept_safe = dept.replace("&", "and").replace("/", "-")
                        parent_safe = (
                            (trade_name or "Org").replace("&", "and").replace("/", "-")
                        )
                        child_name = f"{parent_safe} - {dept_safe}"
                        step_child = await self.adapter.create_org_unit(user_id, child_name)
                        step_child.detail = step_child.detail or f"child[{i+1}]: {dept}"
                        result.steps.append(step_child)
                        if not step_child.document_id:
                            continue
                        result.created_ids[f"B2B-CHILD-{i+1}"] = step_child.document_id
                        step_move = await self.adapter.move_org_unit(
                            step_child.document_id, parent_org_id,
                        )
                        step_move.detail = step_move.detail or f"child[{i+1}] -> parent"
                        result.steps.append(step_move)

            if not self.skip_custom_fields:
                step_cf = await self.adapter.create_custom_fields(user_id, B2B_CUSTOM_FIELDS)
                result.steps.append(step_cf)

        # 3. Account Rules — custom MD entity, opt-out for starter / no-schema demos
        if not self.skip_account_rules:
            step_ar = await self.adapter.create_account_rules(user_id, org_data.get("rules") or {})
            result.steps.append(step_ar)
            if step_ar.document_id:
                result.created_ids["AR"] = step_ar.document_id

        # 4. Addresses + Delivery Rules (sequential per address)
        for i, addr in enumerate(org_data["addresses"], 1):
            step_ad = await self.adapter.create_address(user_id, addr)
            step_ad.detail = step_ad.detail or f"addr[{i}]"
            result.steps.append(step_ad)

            if step_ad.status not in (200, 201):
                result.failed_messages.append({"entity": "AD", "index": i, "error": step_ad.error})
                continue

            result.created_ids[f"AD-{i}"] = step_ad.document_id

            if not self.skip_delivery_rules:
                step_dr = await self.adapter.create_delivery_rules(step_ad.document_id, addr)
                step_dr.detail = step_dr.detail or f"addr[{i}] delivery rules"
                result.steps.append(step_dr)
                if step_dr.document_id:
                    result.created_ids[f"DR-{i}"] = step_dr.document_id

        # 5. Optionally bind address documentIds to the parent Org Unit's
        #    `addresses` scope so they're navigable in Admin.
        if self.attach_address_scope and parent_org_id:
            addr_ids = [v for k, v in result.created_ids.items() if k.startswith("AD-")]
            if addr_ids:
                step_addr = await self.adapter.create_org_unit_scope(
                    parent_org_id, "addresses", addr_ids,
                )
                result.steps.append(step_addr)

        # 6. Optionally create a buyer login user and attach to parent OU.
        #    This is the "fully end-to-end" demo: a partner can pop into
        #    Admin -> Customers, find this user, and Impersonate them to see
        #    the storefront B2B context the org will get.
        #    The user has no password; they can't log in directly without
        #    the OTP / password-reset flow. See docs/USERS_AND_IDENTITY.md.
        if self.create_buyer_users and parent_org_id:
            buyer_email = (
                org_data["client"].get("buyerEmail")
                or f"buyer-{target_id}@{self.buyer_email_domain}"
            )
            step_user = await self.adapter.create_storefront_user(buyer_email)
            result.steps.append(step_user)
            if step_user.document_id:
                user_id = step_user.document_id
                result.created_ids["BUYER-USER"] = user_id
                result.created_ids["BUYER-EMAIL"] = buyer_email
                step_attach = await self.adapter.attach_user_to_org_unit(
                    parent_org_id, user_id,
                )
                result.steps.append(step_attach)

        result.total_time_ms = (time.perf_counter() - start) * 1000
        return result

    async def run(self, file_paths: list, cleanup: bool = False) -> list[OrganizationResult]:
        """Load multiple organizations concurrently."""
        await self.adapter.initialize()

        orgs = []
        for fpath in file_paths:
            org_data = parse_organization_payload(fpath)
            target_id = self.test_prefix + org_data["source_id"]
            orgs.append((org_data, target_id))

        sem = asyncio.Semaphore(self.concurrency)

        async def throttled(org, tid):
            async with sem:
                return await self.import_single_organization(org, tid)

        start = time.perf_counter()
        tasks = [throttled(org, tid) for org, tid in orgs]
        results = await asyncio.gather(*tasks)
        wall_ms = (time.perf_counter() - start) * 1000

        if cleanup:
            for r in results:
                for key, doc_id in reversed(list(r.created_ids.items())):
                    entity = key.split("-")[0]
                    if entity == "B2B":
                        continue
                    await self.adapter.delete_record(entity, doc_id)

        await self.adapter.shutdown()

        # Print summary
        ok = sum(1 for r in results if r.success)
        retries = sum(s.retries for r in results for s in r.steps)
        total_steps = sum(len(r.steps) for r in results)
        print(f"\n  {len(results)} organizations loaded ({ok} ok) in {wall_ms/1000:.1f}s")
        print(f"  API calls: {total_steps} | Retries: {retries} | Concurrency: {self.concurrency}")

        return list(results)
