# Validate the API reference

From the repository root:

```sh
python -m pip install -r tests/requirements-api-reference.txt
python -m pytest -q tests/test_api_reference.py
```

Checks cover OpenAPI 3.1 validity, Mintlify navigation and operation references,
implemented route coverage, and successful handler responses against the schemas.
Handler checks use an isolated temporary SQLite database and process-local ledger.
They do not establish HTTP transport, authentication, production readiness, browser
rendering, restart recovery, or error-path correctness. The application remains
unchanged; see the introduction for its current limitations.
