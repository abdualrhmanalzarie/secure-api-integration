
import os
import time
import math
import secrets

from pathlib import Path
from collections import defaultdict, deque
from threading import Lock

from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

PARTNER_KEYS = {
    f"partner-{i}": os.getenv(f"PARTNER_{i}_API_KEY")
    for i in range(1, 6)
}

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)

RATE_LIMIT = 5
WINDOW_SECONDS = 60

request_history = defaultdict(deque)
rate_lock = Lock()


def require_partner(
    api_key: str | None = Depends(api_key_header)
):
    if (
        not all(PARTNER_KEYS.values())
        or len(set(PARTNER_KEYS.values())) != 5
    ):
        raise HTTPException(
            status_code=503,
            detail="Security configuration unavailable"
        )

    partner = None

    if api_key:
        for name, valid_key in PARTNER_KEYS.items():
            if secrets.compare_digest(
                api_key.encode(), valid_key.encode()
            ):
                partner = name
                break

    if partner is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key",
            headers={"WWW-Authenticate": "APIKey"}
        )

    with rate_lock:
        now = time.monotonic()
        history = request_history[partner]

        while history and now - history[0] >= WINDOW_SECONDS:
            history.popleft()

        if len(history) >= RATE_LIMIT:
            retry_after = max(
                1,
                math.ceil(WINDOW_SECONDS - (now - history[0]))
            )

            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(retry_after)}
            )

        history.append(now)

    return partner
