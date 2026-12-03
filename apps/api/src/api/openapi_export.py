"""``python -m api.openapi_export <out_path>``: write the OpenAPI schema without a server or DB."""

import json
import sys
from pathlib import Path

from api.main import create_app


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m api.openapi_export <out_path>", file=sys.stderr)
        return 2
    out = Path(argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(create_app().openapi(), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
