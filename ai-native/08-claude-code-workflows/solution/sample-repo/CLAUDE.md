# Shop

A Python 3.13 library for a shopping cart. It uses only the standard library.

## Commands
- Run all tests: `make test`
- Run one test file: `python3 -m unittest tests.test_cart -v`
- Remove cache folders: `make clean`

## Code style
- Add type hints to every public function.
- Use `Decimal` for money. Never use `float`.
- Keep each function under 30 lines.
- Raise `ValueError` for invalid input. Do not return error codes.

## Testing
- Add a test in `tests/` for each change in `shop/`.
- Run `make test` before you commit. All tests must pass.

## Do not touch
- Do not edit `.claude/settings.json` or the files in `.claude/hooks/`.
- Do not read or write `.env` files.
- Do not add a dependency.
