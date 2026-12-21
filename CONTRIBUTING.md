# Contributing

Create an isolated environment, install the package in editable mode, and run the suite:

```bash
python -m venv .venv
python -m pip install -e .
python -m pytest -q
```

Activate the environment before installing. On POSIX use
`source .venv/bin/activate`; on Windows PowerShell use
`.venv\Scripts\Activate.ps1`.

New rules should include a passing and a failing regression test. Keep diagnostics
deterministic, avoid exposing secrets or executing extra user commands, and document
limitations. Changes to baseline behavior need explicit tests.
