# Contributing

Thanks for helping out! A few things keep the project easy to work on.

## Setup

Python 3.10+ is all you need. There are no dependencies to install.

```bash
python3 -m unittest discover -s tests -t .     # or: make test
python3 -m splitpot seed --reset && python3 -m splitpot serve
```

## Ground rules

- **Standard library only.** Please don't add third-party packages; it's a goal of the project that it runs anywhere Python does.
- **Money is an integer of minor units.** Never store or add up floats. Parse with `money.parse_amount`, divide with `money.allocate`, and show with `money.format_amount` / `money.to_plain`.
- **Keep handlers thin.** Business rules go in `services/`, SQL goes in `repositories/`.
- **Every bug fix comes with a test** that fails without the fix.
- **Every new endpoint is documented** in `docs/api.md`.
- Errors raised to the API are `ValidationError` (422), `NotFound` (404) or `Conflict` (409) from `splitpot/errors.py`, with a message a user can act on.

## Tests

Tests live in `tests/` and use `unittest`. `tests/helpers.py` gives you:

- `make_app()`: a `Splitpot` on an in-memory database
- `SplitpotTestCase`: sets up `self.sp` and an API client `self.client`, plus `make_group()` and `add_expense()` helpers
- `ApiClient`: calls the API without opening a socket

`tests/test_server.py` is the only test that starts a real HTTP server.

The same tests run on every pull request, on Python 3.10 and 3.12, through the workflow in `.github/workflows/tests.yml`.

## Pull requests

- One topic per pull request, with a short description of the problem and the fix.
- Reference the issue it closes (`Fixes #12`).
- All checks in `.kc/checks.yaml` and the GitHub Actions workflow must pass.
