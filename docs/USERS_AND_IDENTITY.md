# Users and Identity in the VTEX B2B Buyer Portal

> **TL;DR** A `CL` Master Data record is **not** a login user. It is the
> corporate profile. The buyer who actually logs into the storefront is
> a separate **VTEX-Id storefront user**, identified by a `userId`
> (GUID). What gives that buyer their B2B access is **attaching the
> `userId` to an Org Unit** — they then inherit all of the OU's scopes
> (contracts, addresses, price tables, payment systems, …)
> automatically.

This document is the partner-facing reference for the question "where
do users live, and how do I create one?". The toolkit operates on the
**modern Buyer Portal model**: identity comes from VTEX-Id, and
authorization comes from **OU scope inheritance**. Every claim below
was verified against a live VTEX stage account on May 19, 2026.

---

## The two identity concepts that matter

| # | Concept | Storage | Created via | Identifier |
|---|---|---|---|---|
| 1 | **Client profile** (corporate / customer record) | Master Data v1, entity `CL` | `POST /api/dataentities/CL/documents` | `DocumentId` (GUID) |
| 2 | **Storefront user** (the person who logs into the site) | VTEX-Id | `POST /api/authenticator/storefront/users` | `userId` (GUID) |

That's it for the buyer-facing flow. The toolkit deals only with these
two. Admin users (employees who log into VTEX Admin) are managed
separately and are out of scope for the buyer-organizations story.

### A common pitfall

`CL.userId` and `AD.userId` are fields *inside* the Master Data
records. Their meaning depends on context:

- `AD.userId` → the `DocumentId` of the parent CL record. This is how
  addresses are linked to a corporate profile.
- `CL.userId` → optionally, the VTEX-Id `userId` of the storefront user
  who owns this profile. **Not auto-populated when you POST a CL.** It
  gets stamped when a storefront user logs in and fills out their
  profile.

The toolkit treats them as opaque link fields. What you need to know:
the GUID returned from the CL POST is *not* a login user. Creating a
CL does not create a login.

---

## Authorization model: scopes, not roles

This is the single most important thing to internalize about the
modern Buyer Portal:

> **Buyers don't have roles. They have scopes, inherited from the Org
> Unit they're attached to.**

When a `userId` is attached to an Org Unit:

- The user can immediately call the storefront with that B2B context.
- They see only the contracts, addresses, price tables, payment
  systems, and (optionally) catalog collections that the OU has scopes
  for.
- Adding or revoking access is done by adding/removing the user from
  the OU, or by changing the OU's scopes — never by toggling a role.

This is fundamentally different from older permission models that
relied on installable role apps. The toolkit deliberately works only
with scopes because that is the supported model going forward and it
requires zero additional app installation on the partner's account.

---

## The canonical create-and-attach flow

This is everything the toolkit does end-to-end:

```
1. POST /api/dataentities/CL/documents
   → returns CL DocumentId  (corporate profile, not a login)

2. POST /api/organization-units/v1
   → returns Org Unit id  (the "company" in the Buyer Portal Admin)

3. POST /api/organization-units/v1/{ouId}/scopes/contractIds
       body { "ids": ["<CL DocumentId>"] }
   → 200  (OU is bound to the CL profile as its contract)

4. POST /api/dataentities/AD/documents (× N)
       body includes  "userId": "<CL DocumentId>"
   → returns AD DocumentId per address

5. POST /api/organization-units/v1/{ouId}/scopes/addresses
       body { "ids": ["<AD-1>", "<AD-2>", ...] }
   → 200  (addresses attached to the OU)

6. POST /api/authenticator/storefront/users
       body { "identifiers":[{"type":"email","value":"buyer@..."}] }
   → 201  returns { "userId": "<VTEX-Id GUID>" }     ← THE LOGIN USER

7. POST /api/vtexid/organization-units/{ouId}/users
       body { "userIds": ["<VTEX-Id GUID>"] }
   → 200  returns { addedUserIds: [...], failedUserIds: [] }
```

After step 7, calling
`GET /api/organization-units/v1/users/{userId}/scopes` returns the
OU's scopes (contracts, addresses, …) directly **for the user**.
They've inherited everything by being attached. **No role assignment
is performed, and none is needed.**

---

## Buyer user creation in the starter — DEFAULT ON

The starter toolkit creates one buyer user per organization by default
(steps 6–7 above). Each organization gets a deterministic email of the
form:

    buyer-{accountId}-{runId}@poc-test.com

The `runId` is a per-generation suffix so re-running the generator
always produces fresh emails. The user is created via
`POST /api/authenticator/storefront/users` and attached to the parent
Org Unit via `POST /api/vtexid/organization-units/{ouId}/users`.

### Disabling

```bash
python3 scripts/customer_starter_importer.py --no-create-buyer-users \
  --env stage --files synthetic-data/
```

### Demo workflow on the partner side

The created user has **no password** — they can't log in directly.
The realistic demo path is:

1. Open `Admin → Customers → Customer profiles → search for the buyer email`.
2. Click **Impersonate** in the user's profile menu.
3. The Admin opens the storefront in an iframe as that user. All B2B
   scopes (contractIds, addresses, optional priceTables /
   paymentSystemIds) inherited from the parent OU are now active.
4. Place a test order, browse the catalog, etc.

Alternatively, partners can trigger the storefront access-key flow
(OTP email) for the buyer email and log in for real, but that
requires mailbox access for the synthetic email which is not part of
the toolkit.

### Cleanup behavior

`cleanup_starter_load.py` detaches the user from the OU
(`DELETE /api/vtexid/organization-units/{ouId}/users` with the userId
in the body, returns HTTP 204). The user is removed from the OU's
member list, which is what matters for repeated demos.

VTEX-Id has no public hard-delete endpoint for the underlying user
record (`DELETE /api/authenticator/storefront/users/{userId}` returns
404). The synthetic users are clearly marked by the `@poc-test.com`
test domain and were created without a password, so they remain
inert. Partners who want to scrub them entirely can do so manually in
**Admin → Customers** in a one-off cleanup pass.

---

## What about the documented `/api//vtexid/...` URLs?

The official VTEX dev portal currently lists the user-attach endpoints
twice with two different paths:

- Index list: `POST /api/organization-units/v1/{ouId}/users`
- Endpoint table: `POST /api//vtexid/organization-units/{ouId}/users`
  (note the literal double slash)

Both are spec/transcription bugs in the published docs. **The path
that actually works is `POST /api/vtexid/organization-units/{ouId}/users`**
(single slash). Verified by direct probe returning the correct
`addedUserIds` payload. The toolkit uses the working form.

---

## References

- VTEX Organization Units API:
  https://developers.vtex.com/docs/api-reference/organization-units-api
- VTEX-Id API (storefront users):
  https://developers.vtex.com/docs/api-reference/vtex-id-api
- Master Data v1 API (CL, AD entities):
  https://developers.vtex.com/docs/api-reference/masterdata-api
