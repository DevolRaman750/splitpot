# Splitpot

Splitpot keeps track of shared expenses in a group (a flat, a trip, a club) and tells everyone who owes whom.

It's a small, self-hosted web app with a JSON API, a single-page web UI and a command-line tool. It's written in plain Python with **no third-party dependencies**: SQLite for storage and `http.server` for the web server.

## Features

- Groups with members, each group in one currency (USD, EUR, GBP, INR, CAD, AUD, JPY)
- Four ways to split an expense: **equal**, **exact** amounts, **percent** and **shares** (weights)
- Running balances for every member, including money paid back (settlements)
- Expense list with pagination and filters (date range, category, member)
- Monthly report and an all-time spending-by-category report
- Activity feed for each group
- CLI for setup, demo data, balances and reports

## Quick start

You need Python 3.10 or newer. Nothing to install.

```bash
git clone https://github.com/DevolRaman750/splitpot.git
cd splitpot
python3 -m splitpot seed      # creates splitpot.db with three demo groups
python3 -m splitpot serve     # http://127.0.0.1:8000
```

Other commands:

```bash
python3 -m splitpot groups                       # list groups
python3 -m splitpot balances 1                   # who owes whom in group 1
python3 -m splitpot report 1 --month 2026-03     # March spending for group 1
python3 -m splitpot --db /tmp/other.db init      # use another database file
```

### Configuration

| Variable | Default | Meaning |
|---|---|---|
| `SPLITPOT_DB` | `splitpot.db` | SQLite database file |
| `SPLITPOT_HOST` | `127.0.0.1` | Interface the server listens on |
| `SPLITPOT_PORT` | `8000` | Port the server listens on |
| `SPLITPOT_CURRENCY` | `USD` | Currency for new groups when none is given |
| `SPLITPOT_PAGE_SIZE` | `20` | Default page size for expense lists |
| `SPLITPOT_MAX_PAGE_SIZE` | `100` | Largest page size a client may ask for |

## API

Everything the web page does goes through the JSON API. A short example:

```bash
curl -X POST localhost:8000/api/groups \
  -H 'Content-Type: application/json' \
  -d '{"name": "Lisbon trip", "currency": "EUR", "members": ["Ana", "Ben", "Cleo"]}'

curl -X POST localhost:8000/api/groups/1/expenses \
  -H 'Content-Type: application/json' \
  -d '{"description": "Dinner", "amount": "84.00", "paid_by": 1, "category": "food"}'

curl localhost:8000/api/groups/1/balances
```

See [docs/api.md](docs/api.md) for every endpoint.

## Development

```bash
make test        # or: python3 -m unittest discover -s tests -t .
make run         # start the server
make seed        # reset the database to the demo data
```

The code is organised in layers: HTTP handlers → services (business rules) → repositories (SQL). See [docs/architecture.md](docs/architecture.md) for how money, dates and splitting work, and [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

```
splitpot/
├── api/             HTTP layer: request/response, router, one handler module per area
├── repositories/    SQL for groups, members, expenses, settlements, activity
├── services/        business rules used by the API, CLI and seed data
├── web/static/      the single-page web UI (plain HTML/CSS/JS)
├── money.py         minor-unit amounts, parsing, formatting, allocation
├── splitting.py     equal / exact / percent / shares splits
├── balances.py      net balance per member
├── pagination.py    page-number pagination
├── timeutil.py      dates, months and timestamps
├── db.py            SQLite connection and migrations
├── cli.py           command-line interface
└── server.py        http.server front end
```

## Roadmap

Ideas and known problems are tracked in [GitHub issues](https://github.com/DevolRaman750/splitpot/issues). Bigger items on the list:

- Exporting a group's expenses as CSV
- "Settle up" suggestions: the fewest payments that clear every balance
- Expenses in a currency other than the group's

## License

MIT, see [LICENSE](LICENSE).
