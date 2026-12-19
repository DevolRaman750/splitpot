# Architecture

```
  browser / curl / CLI
          │
  ┌───────▼────────┐   server.py: http.server, static files
  │  HTTP front end │
  └───────┬────────┘
  ┌───────▼────────┐   api/: Request/Response, Router, handlers/*.py
  │      API       │   (thin: parse the request, call a service, shape JSON)
  └───────┬────────┘
  ┌───────▼────────┐   services/: GroupService, ExpenseService,
  │    Services    │   SettlementService, ReportService (all business rules)
  └───────┬────────┘
  ┌───────▼────────┐   repositories/: one class per table family, plain SQL
  │  Repositories  │
  └───────┬────────┘
  ┌───────▼────────┐   db.py: one SQLite connection, a lock, migrations
  │     SQLite     │
  └────────────────┘
```

`services.Splitpot` wires everything together around one `Database`. The API, the CLI and the seed script all use it, so a rule lives in exactly one place.

## Money

- Amounts are **integers in the currency's minor unit**: cents for USD and EUR, paise for INR, whole yen for JPY. `money.CURRENCIES` lists how many decimals each currency has.
- User input goes through `money.parse_amount`, which uses `Decimal`, rejects negatives and rejects more decimal places than the currency allows.
- Output uses `money.to_plain` (`"12.50"`, for JSON and files) or `money.format_amount` (`"$12.50"`, for people).
- Whenever an amount is divided, the parts must add up to exactly the original amount. `money.allocate` does this with the largest-remainder method: round every part down, then hand the leftover units to the parts that lost the most.

## Splitting

`splitting.py` turns an expense amount into one `Share` per member:

| Method | Input | Rule |
|---|---|---|
| `equal` | list of member ids | everyone pays the same |
| `exact` | member → amount | amounts must add up to the total |
| `percent` | member → percentage | percentages must add up to 100 |
| `shares` | member → whole-number weight | proportional to the weights |

`build_shares` validates the `split` object from an API request and checks that every member belongs to the group.

## Balances

For each member: `net = paid - share + settled_out - settled_in`. Positive means the group owes them; negative means they owe the group. Because every expense's shares add up to its amount, and every settlement moves the same amount out of one member and into another, the nets of a group always add up to zero. Tests rely on that invariant.

## Dates

- `spent_at` and `settled_at` are **local, timezone-free** timestamps stored as text: `YYYY-MM-DDTHH:MM:SS`. A bare date means midnight.
- `created_at` fields are UTC and end in `Z`.
- Date filters (`from`, `to`) and monthly reports work on **calendar days, inclusive at both ends**: `from=2026-03-01&to=2026-03-31` means every expense in March.

## Pagination

`pagination.Page` holds the page number, page size and total row count, and works out the offset, the number of pages and whether there is a next or previous page. List endpoints return it as a `pagination` object next to the results.

## Database migrations

`db.MIGRATIONS` is an ordered list of `(version, sql)` pairs. `Database.migrate()` applies the ones newer than the version stored in `schema_version`. To change the schema, append a new pair; never edit one that has shipped.

## Adding an endpoint

1. Put the rule in a service method (and the SQL, if any, in a repository).
2. Add a handler function in the matching `api/handlers/*.py` module with `@router.route(...)`.
3. Add tests: a unit test for the service and an API test using `tests.helpers.ApiClient`.
4. Document it in `docs/api.md`.
