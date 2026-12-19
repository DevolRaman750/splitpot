# Splitpot API

All endpoints take and return JSON (`Content-Type: application/json`). Amounts are sent as decimal **strings** (`"12.50"`) to avoid floating-point surprises; numbers are accepted on input too.

## Errors

Every error has the same shape:

```json
{"error": {"code": "validation_error", "message": "amount must be greater than zero", "field": "amount"}}
```

| Status | `code` | When |
|---|---|---|
| 400 | `bad_request` | The body is not valid JSON |
| 404 | `not_found` | Unknown route, group, member, expense or settlement |
| 405 | `method_not_allowed` | The route exists but not for this HTTP method |
| 409 | `conflict` | Duplicate member name, or removing a member who has history |
| 413 | `payload_too_large` | Body over 1 MB |
| 422 | `validation_error` | A field is missing or invalid (`field` says which) |

## Meta

### `GET /api/health`

```json
{"status": "ok", "version": "0.1.0", "schema_version": 3, "expected_schema_version": 3}
```

### `GET /api/meta`

Supported currencies, categories and split methods, plus the default page size. The web page uses this to fill its drop-downs.

## Groups

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/groups` | All groups, sorted by name |
| `POST` | `/api/groups` | `{"name", "currency"?, "members"?: ["Ana", "Ben"]}` → 201 |
| `GET` | `/api/groups/{id}` | Group with members, expense count and total spent |
| `PATCH` | `/api/groups/{id}` | `{"name"}` renames the group |
| `DELETE` | `/api/groups/{id}` | Deletes the group and everything in it → 204 |
| `GET` | `/api/groups/{id}/activity` | The 20 most recent events, newest first |

## Members

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/groups/{id}/members` | |
| `POST` | `/api/groups/{id}/members` | `{"name", "email"?}` → 201. Names are unique per group, ignoring case |
| `DELETE` | `/api/groups/{id}/members/{member_id}` | 409 if the member paid, shares or settled anything |

## Expenses

### `POST /api/groups/{id}/expenses`

```json
{
  "description": "Groceries",
  "amount": "45.30",
  "paid_by": 1,
  "category": "groceries",
  "spent_at": "2026-03-10T18:30",
  "split": {"method": "equal", "members": [1, 2, 3]}
}
```

- `currency` defaults to the group's currency; other currencies are rejected for now.
- `category` is one of the values from `/api/meta` (default `general`).
- `spent_at` is a local date or date-time without a timezone (`2026-03-10` or `2026-03-10T18:30`). It defaults to today.
- `split` defaults to an equal split between every member of the group.

The four split methods:

```json
{"method": "equal",   "members": [1, 2, 3]}
{"method": "exact",   "amounts":  {"1": "30.00", "2": "15.30"}}
{"method": "percent", "percents": {"1": 50, "2": 25, "3": 25}}
{"method": "shares",  "shares":   {"1": 2, "2": 1, "3": 1}}
```

`exact` amounts must add up to the expense amount and `percent` values must add up to 100.

### `GET /api/groups/{id}/expenses`

Newest first. Query parameters:

| Parameter | Meaning |
|---|---|
| `page` | Page number, starting at 1 |
| `per_page` | Page size (default `SPLITPOT_PAGE_SIZE`, at most `SPLITPOT_MAX_PAGE_SIZE`) |
| `from`, `to` | Inclusive date range, `YYYY-MM-DD` |
| `category` | Only this category |
| `member` | Only expenses this member paid or has a share in |

```json
{
  "expenses": [{"id": 7, "description": "Groceries", "amount": "45.30", "amount_display": "$45.30", "...": "..."}],
  "pagination": {"page": 1, "per_page": 20, "total": 42, "pages": 3, "has_next": true, "has_prev": false}
}
```

### Others

| Method | Path |
|---|---|
| `GET` | `/api/groups/{id}/expenses/{expense_id}` |
| `DELETE` | `/api/groups/{id}/expenses/{expense_id}` |

## Settlements

A settlement records money one member paid another outside the app ("Ben sent Ana €20").

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/groups/{id}/settlements` | Newest first |
| `POST` | `/api/groups/{id}/settlements` | `{"from_member", "to_member", "amount", "settled_at"?, "note"?}` → 201 |
| `DELETE` | `/api/groups/{id}/settlements/{settlement_id}` | |

## Balances

### `GET /api/groups/{id}/balances`

```json
{
  "group_id": 1,
  "currency": "USD",
  "balances": [
    {"member_id": 1, "name": "Ana", "paid": "90.00", "share": "30.00", "settled_out": "0.00",
     "settled_in": "30.00", "net": "30.00", "net_display": "$30.00", "status": "owed"}
  ]
}
```

`net` is positive when the group owes the member money and negative when the member owes the group. Across a group the `net` values always add up to zero.

## Reports

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/groups/{id}/reports/monthly?month=2026-03` | Totals by category and by member for one calendar month |
| `GET` | `/api/groups/{id}/reports/categories` | All-time totals by category |
