
import json
import time
import uuid
import logging

from datetime import datetime, timezone
from fastapi import Request

logger = logging.getLogger("uvicorn.error")


async def log_requests(request: Request, call_next):

    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)

        status_code = response.status_code

        response.headers["X-Request-ID"] = request_id

        return response

    finally:
        duration = round(
            (time.perf_counter() - start_time) * 1000, 2
        )

        route = request.scope.get("route")

        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
            "method": request.method,
            "endpoint": getattr(route, "path", "unmatched"),
            "status_code": status_code,
            "duration_ms": duration
        }

        logger.info(json.dumps(log_data))
