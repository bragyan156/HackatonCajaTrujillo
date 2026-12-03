"""``python -m api.dev``: uvicorn with reload on API_HOST/API_PORT from the repository .env."""

import uvicorn

from core.config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run("api.main:app", host=settings.api_host, port=settings.api_port, reload=True)


if __name__ == "__main__":
    main()
