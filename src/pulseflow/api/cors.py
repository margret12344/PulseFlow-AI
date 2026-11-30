"""CORS configuration for browser-based frontends.

The API authenticates with a Bearer token in the ``Authorization`` header (no
cookies), so credentials are not allowed cross-origin and wildcard origins are
refused: only the origins listed in ``CORS_ALLOWED_ORIGINS`` may call the API
from a browser.

- ``CORS_ALLOWED_ORIGINS`` set: a comma-separated list such as
  ``https://helpdesk.hospital.example,http://localhost:5173``.
- Not set and ``APP_ENV`` is not ``production``: common local dev origins.
- Not set and ``APP_ENV=production``: CORS stays off (no origin allowed).
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DEV_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def get_allowed_origins() -> list[str]:
    raw = os.getenv("CORS_ALLOWED_ORIGINS")

    if raw is None:
        if os.getenv("APP_ENV", "development").strip().lower() == "production":
            return []

        return list(DEV_ORIGINS)

    origins: list[str] = []

    for item in raw.split(","):
        origin = item.strip().rstrip("/")

        if not origin:
            continue

        if origin == "*":
            raise ValueError(
                "CORS_ALLOWED_ORIGINS must list explicit origins; '*' is not allowed."
            )

        if not origin.startswith(("http://", "https://")):
            raise ValueError(
                f"Invalid CORS origin {origin!r}: include the scheme, "
                "for example https://helpdesk.example.com."
            )

        if origin not in origins:
            origins.append(origin)

    return origins


def configure_cors(app: FastAPI) -> None:
    origins = get_allowed_origins()

    if not origins:
        return

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        max_age=600,
    )