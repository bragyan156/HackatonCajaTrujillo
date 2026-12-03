# Notebooks

Exploration only. Notebooks here are never imported by apps or packages, and no application code depends on them.

## Using the uv environment

```bash
uv sync
uv run --with jupyterlab jupyter lab notebooks/
```

`uv run --with` adds JupyterLab temporarily without changing the lockfile. Import `core` in a notebook if you need its code (`from core ...`); move anything reusable into a `packages/core` module with tests.

Do not commit secrets, credentials, or large data files. Clear sensitive outputs before committing.
