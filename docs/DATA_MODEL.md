# Data Model — Customer Data Migration Starter Toolkit

The toolkit writes to **two Master Data v1 entities** (`CL`, `AD`) and
**one Org Units API endpoint** (`/api/organization-units/v1`). That's
it. Custom MD entities (AR, DR, customFieldSettings) live in the
**extended toolkit** — reach out if you need them.

## A note on Master Data v1 and "required" fields

> Master Data v1 has **no fixed schema**. Every VTEX account has its
> own `CL` and `AD` schema, configured per-account.

**Therefore:**
- The OpenAPI spec at `apispec/masterdata-api.json` describes the
  *envelope* (POST/PUT/DELETE/search), not field schemas.
- The actual required fields for *your* account are at
  `GET /api/dataentities/CL/schemas` (and `/AD/schemas`).
- The fields the **toolkit** writes are the canonical B2B subset that
  works on a vanilla VTEX account and is what the Buyer Portal reads
  for org display.

Empirically validated on 2026-05-19 against a live VTEX stage account:
- A `CL` POST with **only `email`** → HTTP 201 (record stored).
- An `AD` POST with **only `userId` + `addressName`** → HTTP 201.

Everything else listed below is what the toolkit writes for B2B
*usefulness* — not what the API enforces.

---

## Entity 1: Client (`CL`)

The root organization record. One per buyer organization.

### What the toolkit writes (canonical B2B subset)

| Field | Type | Why |
|---|---|---|
| `email` | string | API-required. The toolkit synthesizes `{prefix}{accountId}@poc-test.com`. |
| `firstName`, `lastName` | string | Used by Admin's customer-name column. The toolkit splits the company name across these. |
| `isCorporate` | boolean | `true`. The Buyer Portal reads this to decide whether to show org-related panels. |
| `corporateName` | string | Legal name shown in the contracts management screen. |
| `tradeName` | string | Display name for the org. |
| `corporateDocument` | string | B2B identifier; same value as `document`. |
| `document` | string | Generic identifier; some VTEX apps look this up instead of `corporateDocument`. |
| `documentType` | string | `"accountNumber"` for the toolkit. |
| `approved` | boolean | `true`. Required for the buyer to log in via storefront. |
| `businessPhone` | string | Primary B2B contact phone. |
| `isNewsletterOptIn` | boolean | `false` by default. |
| `vtex.payments.paymentSystemIds` | string[] | Allowed payment methods. Empty array if none specified. |
| `vtex.catalog.collectionIds` | string[] | Allowed catalog collections. Empty array if none. |
| `vtex.checkout.creditCards` | string[] | Pre-tokenized credit cards. Empty array. |

That's the complete CL payload — **13 fields**. Nothing else.

### Fields you might see in your account that the toolkit does NOT write

If you `GET /api/dataentities/CL/schemas` on your account you may see
fields the toolkit doesn't touch. They generally fall into two groups:

- **Profile-system fields** that VTEX populates automatically and the
  caller never sets (`createdIn`, `updatedIn`, `id`, `dataEntityId`).
- **Optional metadata** that doesn't affect B2B behavior (e.g. `phone`,
  `gender`, `birthDate`, `localeDefault`).

If your migration needs to populate additional CL fields, copy the
toolkit and extend the payload in
`reference-implementation/adapters/vtex_adapter.py::create_client`. For
custom Master Data entities (AR, DR, customFieldSettings) that require
a schema definition, **reach out for the extended toolkit**.

---

## Entity 2: B2B Organization Unit

Created via `POST /api/organization-units/v1`. The payload is just
`{ "name": "..." }`. The toolkit:

- Sanitizes special characters in the name (`&` → `and`, `/` → `-`)
  because the API rejects them with `InvalidOrganizationUnitName`.
- Optionally creates child Org Units for departments (e.g.
  `"ACME Industries - Sales"`).
- Returns the `orgUnitId` (a UUID) used to attach scopes.

### Scopes the toolkit attaches

After creating the parent OU, the toolkit POSTs to
`POST /api/organization-units/v1/{ouId}/scopes/{scope}`:

| Scope | What it does | When the toolkit sets it |
|---|---|---|
| `contractIds` | Links the OU to the CL DocumentId | Always |
| `addresses` | Binds AD DocumentIds to the OU | Always (after addresses created) |
| `priceTables` | Restricts the OU to specific price tables | Only if `--demo-price-tables` provided |
| `paymentSystemIds` | Restricts the OU to specific payment methods | Only if `--demo-payment-systems` provided |

---

## Entity 3: Address (`AD`)

### What the toolkit writes

| Field | Type | Why |
|---|---|---|
| `userId` | string | API-required. FK to the CL DocumentId; the engine sets it automatically. |
| `addressName` | string | API-required. The toolkit uses descriptive labels like `"Billing - Accounts Payable"`. |
| `addressLabel` | string | Display label in checkout's address book; the toolkit mirrors `addressName`. |
| `addressType` | string | `"commercial"` (the standard VTEX B2B value). |
| `addressRole` | string | `"billing"` or `"shipping"`. The toolkit emits 1 billing + 2 shipping by default. |
| `street`, `city`, `state`, `postalCode`, `country` | string | Standard postal fields. `postalCode` is truncated to 5 chars. |
| `receiverName` | string | The toolkit varies it (e.g., `"Skylar Thompson (Accounts Payable)"`) so partners see realistic recipient differentiation. |
| `addressSequence` | number | Ordering hint within the org. |
| `isActive` | boolean | `true`. |

That's it. **10 fields.** Plus a few optional metadata fields the
generator emits for legibility (`recipientRole`, `accountNumber`,
`createDate`) which the adapter passes through unchanged.

---

## Buyer login user (optional, default ON)

For each parent OU, the toolkit also creates one storefront user via
`POST /api/authenticator/storefront/users` and attaches it via
`POST /api/vtexid/organization-units/{ouId}/users`. The user has no
password — partners use Admin → Impersonate to demo. See
[`USERS_AND_IDENTITY.md`](USERS_AND_IDENTITY.md) for the canonical
flow. Disable with `--no-create-buyer-users`.

---

## Source-to-target mapping

Use the `02-map-client`, `04-map-organization-unit`, and `05-map-address`
AI skills in [`skills/`](../skills/) to map your own data into this
shape conversationally. The skills know about every field above and
will ask you the right questions to map your source columns.

For each project, build a mapping like this:

| Source field | Source type | Target entity | Target field | Transform |
|---|---|---|---|---|
| `account_number` | varchar(10) | CL | `corporateDocument` | direct |
| `company_name` | varchar(100) | CL | `corporateName` | direct |
| `company_name` | varchar(100) | CL | `tradeName` | direct |
| `is_business_yn` | char(1) | CL | `isCorporate` | `"Y"`→`true`, `"N"`→`false` |
| `account_number` | varchar(10) | Org Unit | `name` | `"{company_name} Org Unit"` |
| `street_address` | varchar(200) | AD | `street` | direct |
| `zip_code` | varchar(10) | AD | `postalCode` | truncate to 5 chars |
