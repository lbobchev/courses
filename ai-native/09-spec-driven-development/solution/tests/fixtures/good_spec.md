# Spec: Add retry to the fetch helper

## Goal

Make `fetch_json` retry a failed request three times with a fixed delay.

## Files

- `src/fetch.py`: add the retry loop
- `tests/test_fetch.py`: add three tests for the retry loop

## Signatures

```python
def fetch_json(url: str, retries: int = 3, delay: float = 0.5) -> dict: ...
```

## Do not touch

- `src/auth.py`
- `vendor/`

## Verification

- `make test` -> `14 passed, 0 failed`
- `python3 -m py_compile src/fetch.py` -> `exit code 0`
